"""T28 - Issue-type head: for an alerted device, which kind of device-health problem is it likely to be?

5 classes (Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault), trained on the
device-health positives only. Selection protocol: candidates are compared on the cross-week folds (W35 -> W36,
W36 -> W35); the locked week is scored once. Baseline: always rank the classes by their training frequency.
Ground rule 2: the head is used only if its top-1 accuracy beats the baseline by >= 0.02 on EVERY selection week.
Run: python3 -m orion_ew.models.issue_type
"""

import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import TargetEncoder

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.evaluation.ablation import selection_folds
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("models.issue_type")["RESULTS"]
MIN_GAIN = _cfg("model", "issue_type")["MIN_GAIN"]
CANDIDATES = {f"{feat}, class_weight={cw}": (feat, cw)
              for feat in ("telemetry", "telemetry + profile") for cw in (None, "balanced")}


def build(feat, cw):
    clf = Pipeline([("impute", SimpleImputer(strategy="median")),
                    ("clf", ExtraTreesClassifier(n_estimators=400, min_samples_leaf=5, class_weight=cw, n_jobs=-1,
                                                 random_state=C.RANDOM_STATE))])
    if feat == "telemetry":
        return clf
    enc = ColumnTransformer([("te", TargetEncoder(target_type="multiclass", random_state=C.RANDOM_STATE),
                              slice(-len(C.PROFILE_COLS), None))], remainder="passthrough")
    return Pipeline([("profile", enc), ("model", clf)])


def matrix(df, feat):
    return df[C.FEATURE_COLS + (C.PROFILE_COLS if feat != "telemetry" else [])].to_numpy()


def score(model, x, y, y_train):
    proba = model.predict_proba(x)
    res, hits = EV.topk_accuracy(y, proba, model.classes_)
    base, bhits = EV.frequency_baseline_topk(y, y_train)
    pred = model.classes_[proba.argmax(1)]
    return {"top1": res["top1"], "top3": res["top3"], "base_top1": base["top1"], "base_top3": base["top3"],
            "macro_f1": f1_score(y, pred, average="macro"),
            "base_macro_f1": f1_score(y, np.full(len(y), pd.Series(y_train).value_counts().index[0]), average="macro"),
            "mcnemar_top1": EV.mcnemar_test(hits[1], bhits[1]), "mcnemar_top3": EV.mcnemar_test(hits[3], bhits[3]),
            "pred": pred, "proba": proba}


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    train = pd.read_parquet(C.TRAINING_SET)
    pos = train[(train["label_hw"] == 1) & (train["source"] != "feedback")].reset_index(drop=True)
    y = pos["issue_type"].astype(str).to_numpy()
    folds, test = selection_folds(pos)

    sel = {}
    for name, (feat, cw) in CANDIDATES.items():
        x = matrix(pos, feat)
        sel[name] = [score(build(feat, cw).fit(x[tr], y[tr]), x[te], y[te], y[tr]) for _, tr, te in folds[:-1]]
        log(f"  {name:<40} selection top-1 " + " / ".join(f"{r['top1']['value']:.3f}" for r in sel[name]) +
            f" (baseline " + " / ".join(f"{r['base_top1']['value']:.3f}" for r in sel[name]) + ")")
    best = max(sel, key=lambda n: np.mean([r["top1"]["value"] for r in sel[n]]))
    gains = [r["top1"]["value"] - r["base_top1"]["value"] for r in sel[best]]
    adopt = all(g >= MIN_GAIN for g in gains)

    feat, cw = CANDIDATES[best]
    x = matrix(pos, feat)
    _, tr, te = folds[-1]
    lock = score(build(feat, cw).fit(x[tr], y[tr]), x[te], y[te], y[tr])
    classes = sorted(set(y))
    cm = pd.DataFrame(confusion_matrix(y[te], lock["pred"], labels=classes), index=classes, columns=classes)
    per = pd.DataFrame({"issue_type": classes, "test_n": [int((y[te] == c).sum()) for c in classes],
                        "train_n": [int((y[tr] == c).sum()) for c in classes],
                        "recall": [float((lock["pred"][y[te] == c] == c).mean()) if (y[te] == c).any() else np.nan
                                   for c in classes]})

    rows = []
    for n, rs in sel.items():
        rows.append({"candidate": n, **{f"top1 {f}": r["top1"]["value"] for (f, _, _), r in zip(folds, rs)},
                     **{f"baseline {f}": r["base_top1"]["value"] for (f, _, _), r in zip(folds, rs)},
                     "mean top1": np.mean([r["top1"]["value"] for r in rs]),
                     "mean macro-F1": np.mean([r["macro_f1"] for r in rs]), "chosen": n == best})
    tab = pd.DataFrame(rows)
    tab.to_csv(RESULTS / "issue_type_selection.csv", index=False)
    cm.to_csv(RESULTS / "issue_type_confusion.csv")
    out = {"chosen": best, "adopted": adopt, "selection_gains_top1": gains, "test_week": test,
           **{k: v for k, v in lock.items() if k not in ("pred", "proba")}}
    (RESULTS / "issue_type.json").write_text(json.dumps(out, indent=2, default=float))
    write_md(tab, lock, per, cm, best, gains, adopt, folds, test, len(pos))
    log(f"  chosen {best}: locked-week top-1 {lock['top1']['value']:.3f} vs baseline "
        f"{lock['base_top1']['value']:.3f} | adopted: {adopt}")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/issue_type.md (+ CSVs, JSON)")
    return out


def write_md(tab, lock, per, cm, best, gains, adopt, folds, test, n_pos):
    ci = lambda r: f"{r['value']:.3f} ({r['ci_low']:.3f}-{r['ci_high']:.3f})"
    res = pd.DataFrame([
        {"metric": "top-1 accuracy", "model": ci(lock["top1"]), "baseline": ci(lock["base_top1"]),
         "McNemar p": lock["mcnemar_top1"]["p_value"],
         "model right / baseline wrong": lock["mcnemar_top1"]["a_right_b_wrong"],
         "baseline right / model wrong": lock["mcnemar_top1"]["b_right_a_wrong"]},
        {"metric": "top-3 accuracy", "model": ci(lock["top3"]), "baseline": ci(lock["base_top3"]),
         "McNemar p": lock["mcnemar_top3"]["p_value"],
         "model right / baseline wrong": lock["mcnemar_top3"]["a_right_b_wrong"],
         "baseline right / model wrong": lock["mcnemar_top3"]["b_right_a_wrong"]},
        {"metric": "macro-F1", "model": f"{lock['macro_f1']:.3f}", "baseline": f"{lock['base_macro_f1']:.3f}",
         "McNemar p": np.nan, "model right / baseline wrong": np.nan, "baseline right / model wrong": np.nan}])
    lines = [
        "# T28 - Issue-type head for alerts", "",
        f"*{n_pos} device-health positives, 5 issue types. Extra Trees (400 trees, min leaf 5) on the window "
        "features. Candidates chosen on the cross-week folds "
        f"({folds[0][0]}, {folds[1][0]}); the locked week {test} is scored once. Baseline = rank the classes by "
        "training frequency (always 'Hardware Fault' first). Wilson 95% CIs; exact McNemar test on paired "
        "right/wrong outcomes.*", "",
        "## Selection (cross-week folds)", "", EV._md(tab, index=False), "",
        f"Chosen: **{best}**. Top-1 gain over the baseline per selection week: "
        + " / ".join(f"{g:+.3f}" for g in gains) + f" (rule: >= +{MIN_GAIN:.2f} on every week) -> "
        + ("**adopted**." if adopt else "**not adopted**: alerts keep the knowledge-graph 'likely issue'."), "",
        f"## Locked week {test}", "", EV._md(res, index=False), "",
        "**Recall per issue type**", "", EV._md(per, index=False), "",
        "**Confusion matrix** (rows = true, columns = predicted)", "", EV._md(cm, index=True, floatfmt=".0f"), "",
    ]
    (RESULTS / "issue_type.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
