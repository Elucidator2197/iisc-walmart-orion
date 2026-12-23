"""T33 - Root-cause significance on the locked week: is the chosen method really better than the baseline?

Rescores the methods chosen by study 7 against the class-prior baseline ("always list the most common causes")
on the untouched week, with the memory built from the selection weeks only, exactly as in the study:
  mode B  - new ticket (ticket text, all root causes)
  mode Cd - alert / predicted incident (telemetry only, device root causes) - what alerts show
Top-1 / top-3 with Wilson CIs and exact McNemar tests on the same tickets; macro-F1 with a bootstrap CI and a
paired bootstrap difference; per-cause precision / recall / F1; confusion matrices.
Run: python3 -m orion_ew.evaluation.root_cause_eval
"""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.labels import labels as L
from orion_ew.explain import memory as MEM
from orion_ew.selection import root_cause as RC
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.root_cause_eval")["RESULTS"]
N_BOOT = _cfg("evaluation", "root_cause_eval")["N_BOOT"]
MODES = _cfg("evaluation", "root_cause_eval")["MODES"]


def macro_f1(y, pred, classes):
    return f1_score(y, pred, labels=classes, average="macro", zero_division=0)


def boot_f1(y, p_model, p_base, classes, n_boot=N_BOOT):
    rng = np.random.default_rng(C.RANDOM_STATE)
    m, d = np.zeros(n_boot), np.zeros(n_boot)
    for b in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        m[b] = macro_f1(y[i], p_model[i], classes)
        d[b] = m[b] - macro_f1(y[i], p_base[i], classes)
    p = float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean())))
    return np.percentile(m, [2.5, 97.5]), np.percentile(d, [2.5, 97.5]), p


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    study = json.loads((C.TUNING_OUT / "7_root_cause_results.json").read_text())
    store = F.TelemetryStore()
    cases, x_b, x_c = MEM.build_cases(store, L.label_incidents(pd.read_parquet(C.INCIDENTS)), C.LOOKBACK,
                                      C.MIN_COVERAGE)
    dev, test, dev_weeks, test_week = week_split(cases)
    scope = {"B": np.ones(len(cases), bool), "Cd": cases["root_cause"].isin(MEM.DEVICE_SCOPE).to_numpy()}
    xs = {"B": x_b, "Cd": x_c}
    summary, per_cause, confusions, drifts = [], [], {}, {}
    for mode, title in MODES.items():
        chosen = next(r for r in study["boards"][mode] if r["label"] == study["extra"][mode]["chosen"])
        classes = np.array(sorted(cases.loc[scope[mode], "root_cause"].unique()))
        mem, q = dev & scope[mode], test & scope[mode]
        y = cases.loc[q, "root_cause"].to_numpy()
        sc = RC.method_scores(chosen["cfg"], mode, cases[mem], xs[mode][mem], cases[q], xs[mode][q], classes)
        prior = RC.class_prior(cases.loc[mem, "root_cause"].to_numpy(), classes)
        res, hits = EV.topk_accuracy(y, sc, classes)
        base, bhits = EV.topk_accuracy(y, np.tile(prior, (len(y), 1)), classes)
        pred, bpred = classes[sc.argmax(1)], classes[np.full(len(y), prior.argmax())]
        f1_ci, d_ci, d_p = boot_f1(y, pred, bpred, classes, n_boot)
        drift = abs(res["top1"]["value"] - chosen["test_acc1"]) + abs(res["top3"]["value"] - chosen["test_acc3"])
        # Exact on the data study 7 ran on; after new data (S0) the case library differs, so record the gap.
        drifts[title] = (chosen["test_acc1"], chosen["test_acc3"], drift)
        for k in (1, 3):
            mc = EV.mcnemar_test(hits[k], bhits[k])
            summary.append({"mode": title, "method": chosen["label"], "metric": f"top-{k} accuracy",
                            "n": len(y), "model": res[f"top{k}"]["value"], "model_ci": (res[f"top{k}"]["ci_low"],
                                                                                         res[f"top{k}"]["ci_high"]),
                            "baseline": base[f"top{k}"]["value"], "baseline_ci": (base[f"top{k}"]["ci_low"],
                                                                                  base[f"top{k}"]["ci_high"]),
                            "diff": res[f"top{k}"]["value"] - base[f"top{k}"]["value"],
                            "model_only": mc["a_right_b_wrong"], "baseline_only": mc["b_right_a_wrong"],
                            "p_value": mc["p_value"]})
        summary.append({"mode": title, "method": chosen["label"], "metric": "macro-F1", "n": len(y),
                        "model": macro_f1(y, pred, classes), "model_ci": tuple(f1_ci),
                        "baseline": macro_f1(y, bpred, classes), "baseline_ci": (np.nan, np.nan),
                        "diff": macro_f1(y, pred, classes) - macro_f1(y, bpred, classes),
                        "diff_ci": tuple(d_ci), "model_only": np.nan, "baseline_only": np.nan, "p_value": d_p})
        p, r, f, s = precision_recall_fscore_support(y, pred, labels=classes, zero_division=0)
        top3 = classes[np.argsort(-sc, axis=1)[:, :3]]
        for i, c in enumerate(classes):
            m = y == c
            per_cause.append({"mode": title, "root_cause": c, "support": int(s[i]), "precision": p[i], "recall": r[i],
                              "f1": f[i], "in_top3": float((top3[m] == c).any(1).mean()) if m.any() else np.nan,
                              "baseline_in_top3": float(c in classes[np.argsort(-prior)[:3]])})
        confusions[mode] = pd.DataFrame(confusion_matrix(y, pred, labels=classes), index=classes, columns=classes)
        confusions[mode].to_csv(RESULTS / f"root_cause_confusion_{mode}.csv")
        log(f"  {title}: top-1 {res['top1']['value']:.3f} vs {base['top1']['value']:.3f} | top-3 "
            f"{res['top3']['value']:.3f} vs {base['top3']['value']:.3f} (McNemar p {summary[-2]['p_value']:.3f})")
    sm, pc = pd.DataFrame(summary), pd.DataFrame(per_cause)
    sm.to_csv(RESULTS / "root_cause_significance.csv", index=False)
    pc.to_csv(RESULTS / "root_cause_per_cause.csv", index=False)
    write_md(sm, pc, confusions, dev_weeks, test_week, n_boot, drifts)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/root_cause.md (+ CSVs)")
    return sm


def write_md(sm, pc, confusions, dev_weeks, test_week, n_boot, drifts=None):
    ci = lambda v, c: f"{v:.3f}" + ("" if np.isnan(c[0]) else f" ({c[0]:.3f}-{c[1]:.3f})")
    pfmt = lambda p: f"< {1 / n_boot:.4f}" if p == 0 else f"{p:.3g}"
    t = pd.DataFrame({"mode": sm["mode"], "metric": sm["metric"], "n": sm["n"],
                      "model": [ci(v, c) for v, c in zip(sm["model"], sm["model_ci"])],
                      "baseline": [ci(v, c) for v, c in zip(sm["baseline"], sm["baseline_ci"])],
                      "diff": sm["diff"].map("{:+.3f}".format), "model right only": sm["model_only"],
                      "baseline right only": sm["baseline_only"], "p": sm["p_value"].map(pfmt),
                      "significant (p < 0.05)": sm["p_value"] < 0.05})
    verdict = []
    for mode in sm["mode"].unique():
        r = sm[sm["mode"] == mode].set_index("metric")
        verdict.append(f"- **{mode}:** top-1 {r.loc['top-1 accuracy', 'diff']:+.1%} "
                       f"(p = {pfmt(r.loc['top-1 accuracy', 'p_value'])}), top-3 {r.loc['top-3 accuracy', 'diff']:+.1%} "
                       f"(p = {pfmt(r.loc['top-3 accuracy', 'p_value'])}), macro-F1 {r.loc['macro-F1', 'diff']:+.3f} "
                       f"(p = {pfmt(r.loc['macro-F1', 'p_value'])}).")
    verdict.append("- Macro-F1 against a constant baseline is a weak test: the baseline always names one cause, so "
                   "any method that names other causes sometimes gains macro-F1. Top-1 and top-3 are the fair "
                   "comparisons for what an engineer sees.")
    lines = ["# T33 - Root-cause significance", "",
             f"*Locked week {test_week}; memory and models built from {', '.join(dev_weeks)} only. Methods = study 7 "
             "winners as deployed; baseline = list the causes in training-frequency order. Top-k: Wilson 95% CIs, "
             f"exact McNemar test on the same tickets. Macro-F1: bootstrap CI and paired bootstrap p ({n_boot}).*", "",
             EV._md(t, index=False), "", *verdict, ""]
    moved = {m: d for m, d in (drifts or {}).items() if d[2] > 1e-9}
    if moved:
        lines += ["**Data changed since study 7:** the method settings come from study 7, run on the pre-S0 data; "
                  "on the current case library they score differently from the study's table ("
                  + "; ".join(f"{m}: study top-1 {a:.3f} / top-3 {b:.3f}" for m, (a, b, _) in moved.items())
                  + "). The numbers above are on the current data; rerun study 7 to reselect settings.", ""]
    lines += ["## Per root cause", "", EV._md(pc, index=False), ""]
    for mode, cm in confusions.items():
        lines += [f"## Confusion matrix - {MODES[mode]} (rows = true, columns = predicted)", "",
                  EV._md(cm, index=True, floatfmt=".0f"), ""]
    (RESULTS / "root_cause.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
