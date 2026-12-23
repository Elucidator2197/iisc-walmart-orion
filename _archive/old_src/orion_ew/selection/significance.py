"""Study 11 - Significance and ties (THESIS_GAPS T16): is each study's winner really better than the runners-up?

For every selection study, the top options are re-scored on the SAME development rows the study used to choose,
and each is compared with the winner on the study's own selection metric:
  * two development folds  -> paired bootstrap (rows resampled within each fold, stratified when the target is
    binary; difference = mean over folds), 95% CI and two-sided p-value;
  * 25 fusion folds        -> corrected resampled t-test (Nadeau & Bengio 2003) on the fold differences.
An option is STATISTICALLY TIED with the winner when the 95% CI of its difference contains 0. Each study summary
gets a "Statistically tied with the winner" section; the full record is 11_significance_summary.txt.
"""

import time

import numpy as np
from scipy import stats
from sklearn.metrics import brier_score_loss, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit

from orion_ew.models import calibration as CAL
from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.features import features as F
from orion_ew.explain import graph as G
from orion_ew.labels import labels as L
from orion_ew.explain import memory as MEM
from orion_ew.selection import kg as KG
from orion_ew.selection import root_cause as RC
from orion_ew.selection import splits as SP
from orion_ew.selection.common import Report
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import load_json
from orion_ew.selection.common import model_matrix
from orion_ew.selection.common import params_str
from orion_ew.selection.common import quiet
from orion_ew.selection.common import save_json
from orion_ew.selection.common import use_profile
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_settings as _cfg

TOP = _cfg("selection", "significance")["TOP"]
B = _cfg("selection", "significance")["B"]


def paired(folds, options, winner, metric, higher=True, stratify=True):
    """folds: [{'y': y, 'pred': {option: array}}]. Paired bootstrap of every option vs the winner."""
    rng = np.random.default_rng(C.RANDOM_STATE)
    point = {o: float(np.mean([metric(f["y"], f["pred"][o]) for f in folds])) for o in options}
    boots = {o: np.zeros(B) for o in options}
    for b in range(B):
        vals = {o: [] for o in options}
        for f in folds:
            y = f["y"]
            if stratify:
                pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
                idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
            else:
                idx = rng.integers(0, len(y), len(y))
            for o in options:
                vals[o].append(metric(y[idx], f["pred"][o][idx]))
        for o in options:
            boots[o][b] = np.mean(vals[o])
    rows = []
    for o in options:
        d = boots[o] - boots[winner]
        lo, hi = (float(v) for v in np.percentile(d, [2.5, 97.5]))
        p = 1.0 if o == winner else float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean())))
        rows.append({"option": o, "value": point[o], "diff": point[o] - point[winner], "ci_low": lo, "ci_high": hi,
                     "p_value": p, "winner": o == winner, "tied": o != winner and lo <= 0 <= hi,
                     "better_metric": "higher" if higher else "lower"})
    return rows


def auc(y, s):
    return roc_auc_score(y, s)


def fold_week_splits(df):
    """v4: each development week predicted by the others (as before); v5: the 4 forward folds."""
    dev, _, dev_weeks, _ = week_split(df)
    wk = df["week"].to_numpy()
    if SP.v5():
        return [(tr, va) for _, tr, va in SP.fold_masks(wk)]
    return [(dev & (wk != w), dev & (wk == w)) for w in dev_weeks]


def _fold_masks_for(wk, w, d):
    """Train / validate masks of the fold that validates week w (v4: the old leave-one-week-out on d)."""
    if SP.v5():
        f = next(f for f in SP.P["folds"] if f["validate"] == w)
        return np.isin(wk, f["train"]), wk == w
    return (wk != w) & np.isin(wk, week_split(d)[2]), wk == w


# ------------------------------------------------------------------ studies
def s_windows(ctx):
    res = load_json("1_windows")
    rows = res["rows"][:TOP]
    name = {(r["lookback"], r["min_coverage"]): f"{r['lookback']}d lookback, >={r['min_coverage']}d data" for r in rows}
    frames = {k: hw_frame(ctx.training_set(*k)) for k in name}
    key = {k: (d["host"] + "|" + d["ref_date"].astype(str)).to_numpy() for k, d in frames.items()}
    common = set.intersection(*[set(v) for v in key.values()])
    win = (res["decision"]["lookback"], res["decision"]["min_coverage"])
    folds = []
    for w in week_split(frames[win])[2]:
        fold = {"pred": {}}
        for k, d in frames.items():
            wk = d["week"].to_numpy()
            tr, va = _fold_masks_for(wk, w, d)
            x, y = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy()
            s = E.build_predictor(profile=False).fit(x[tr], y[tr]).predict_proba(x[va])[:, 1]
            keep = np.isin(key[k][va], list(common))
            order = np.argsort(key[k][va][keep])
            fold["pred"][name[k]] = s[keep][order]
            if k == win:
                fold["y"] = y[va][keep][order]
        folds.append(fold)
    return {"study": "1_windows", "metric": "ROC-AUC (on the devices every window keeps)",
            "tie_break": "highest mean CV ROC-AUC", "n_rows": len(common),
            "rows": paired(folds, list(name.values()), name[win], auc)}


def s_predictor(ctx):
    res = load_json("2_predictor")
    combos = sorted(((f, c) for f, fam in res["families"].items() for c in fam["all_combos"]),
                    key=lambda fc: -np.nan_to_num(fc[1]["cv_auc"], nan=-1))[:TOP]
    df = hw_frame(ctx.training_set(*ctx.window()))
    x, y = df[C.FEATURE_COLS].to_numpy(), df["label_hw"].to_numpy()
    label = {i: f"{f}: {params_str(c['params'])}" for i, (f, c) in enumerate(combos)}
    folds = []
    for tr, va in fold_week_splits(df):
        folds.append({"y": y[va], "pred": {label[i]: E.build_predictor({"algorithm": f, "params": c["params"]}, profile=False)
                                           .fit(x[tr], y[tr]).predict_proba(x[va])[:, 1] for i, (f, c) in enumerate(combos)}})
    return {"study": "2_predictor", "metric": "ROC-AUC", "tie_break": "highest mean CV ROC-AUC",
            "rows": paired(folds, list(label.values()), label[0], auc)}


def s_text(ctx):
    from orion_ew.selection.text import selection_data
    res = load_json("3_text")
    combos = sorted(((f, c) for f, fam in res["families"].items() for c in fam["all_combos"]),
                    key=lambda fc: -np.nan_to_num(fc[1]["cv_auc"], nan=-1))[:TOP]
    x, y, _, _, _, tune, sel_folds = selection_data(ctx.inc)
    xs, ys = x[tune], y[tune]
    label = {i: f"{f}: {params_str(c['params'])}" for i, (f, c) in enumerate(combos)}
    folds = []
    for a, b in sel_folds:
        folds.append({"y": ys[b], "pred": {label[i]: E.build_text({"algorithm": f, "params": c["params"]})
                                           .fit(xs[a], ys[a]).predict_proba(xs[b])[:, 1] for i, (f, c) in enumerate(combos)}})
    return {"study": "3_text", "metric": "ROC-AUC on unseen ticket templates", "tie_break": "highest mean CV ROC-AUC",
            "rows": paired(folds, list(label.values()), label[0], auc)}


def kg_cases(ex, tst, syms):
    """Per device-health ticket: [issue named correctly, fix named correctly (NaN if the fix is unknown)]."""
    out = []
    for keep, s, it, res in zip(tst["label_hw"].to_numpy() == 1, syms, tst["issue_type"], tst["resolution"]):
        if keep:
            e = ex.explain(s)
            out.append([float(e["likely_issue"] == it),
                        np.nan if res in G.UNKNOWN else float(e["likely_fix"] == res)])
    return np.asarray(out)


def kg_metric(_y, p):
    return np.mean(p[:, 0]) / 2 + np.nanmean(p[:, 1]) / 2


def s_kg(ctx):
    res = load_json("4_kg")
    rows = res["rows"][:TOP]
    settings = [{k: r[k] for k in ("method", "symptom_pct", "min_support", "scoring", "k")} for r in rows]
    label = {KG.key(s): (f"{s['method']} p{s['symptom_pct']} " + (f"support {s['min_support']} {s['scoring']}"
                                                                    if s["method"] == "pattern" else f"k={s['k']}"))
             for s in settings}
    full = ctx.training_set(*ctx.window())
    dev, _, dev_weeks, _ = week_split(full)
    folds = []
    for w, trm, vam in SP.dev_folds(full["week"].to_numpy(), dev, dev_weeks):   # v4 as before; v5 forward folds
        train, tst = full[trm].reset_index(drop=True), full[vam].reset_index(drop=True)
        q = F.feature_quantiles(train[train["label_any"] == 0])
        fold = {"pred": {}}
        for s in settings:
            pct = s["symptom_pct"]
            tr_syms = G.symptom_lists(G.symptoms_frame(train[C.FEATURE_COLS], q, pct))
            te_syms = G.symptom_lists(G.symptoms_frame(tst[C.FEATURE_COLS], q, pct))
            cases = train.loc[train["source"] == "incident", ["host", "incident_number", "ref_date", "issue_type",
                                                              "resolution", "label_hw"]].copy()
            cases["symptoms"] = [list(x) for x, src in zip(tr_syms, train["source"]) if src == "incident"]
            cases["title"] = ""
            pats = G.mine_patterns(train, tr_syms, quiet, s["min_support"])[0]
            ex = (G.Explainer(pats, cases, s["scoring"], "pattern") if s["method"] == "pattern"
                  else G.Explainer(pats, cases, "lift_log_support", "cases", s["k"]))
            fold["pred"][label[KG.key(s)]] = kg_cases(ex, tst, te_syms)
        fold["y"] = np.zeros(len(next(iter(fold["pred"].values()))))
        folds.append(fold)
    return {"study": "4_kg", "metric": "combined useful accuracy (likely issue + usual fix)",
            "tie_break": "highest combined accuracy, then KG-only AUC",
            "rows": paired(folds, list(label.values()), label[KG.key(settings[0])], kg_metric, stratify=False)}


def s_fusion(ctx):
    from orion_ew.selection.fusion_study import FOLDS
    res = load_json("5_fusion")
    win = res["decision"]["method"]
    top = [r["method"] for r in sorted(res["leaderboard"], key=lambda r: -r["auc"])[:TOP]]
    opts = list(dict.fromkeys([win] + top))[:TOP]
    a = np.asarray(res["per_fold"][win]["auc"])
    ratio = 1 / (FOLDS - 1)   # n_test / n_train within each repeat
    rows = []
    for o in opts:
        b = np.asarray(res["per_fold"][o]["auc"])
        d = b - a
        k = len(d)
        se = np.sqrt((1 / k + ratio) * d.var(ddof=1)) if k > 1 and d.var(ddof=1) > 0 else 0.0
        t = stats.t.ppf(0.975, k - 1)
        p = 1.0 if o == win or se == 0 else float(2 * stats.t.sf(abs(d.mean() / se), k - 1))
        lo, hi = d.mean() - t * se, d.mean() + t * se
        rows.append({"option": o, "value": float(b.mean()), "diff": float(d.mean()), "ci_low": float(lo),
                     "ci_high": float(hi), "p_value": p, "winner": o == win, "tied": o != win and lo <= 0 <= hi,
                     "better_metric": "higher"})
    return {"study": "5_fusion", "metric": "ROC-AUC over 25 device-grouped folds (corrected resampled t-test)",
            "tie_break": "one-standard-error rule: simplest method within one SE of the best", "rows": rows}


def s_root_cause(ctx):
    res = load_json("7_root_cause")
    lb, mc = ctx.window()
    cases, x_b, x_c = MEM.build_cases(ctx.store, L.label_incidents(ctx.inc), lb, mc)
    dev, _, dev_weeks, _ = week_split(cases)
    scope = {"Cd": cases["root_cause"].isin(MEM.DEVICE_SCOPE).to_numpy(), "B": np.ones(len(cases), bool)}
    xs = {"Cd": x_c, "B": x_b}
    out = []
    for mode in ("B", "Cd"):
        board, ex = res["boards"][mode], res["extra"][mode]
        chosen = next(r for r in board if r["label"] == ex["rules"]["chosen"]["label"])
        base = next(r for r in board if r["label"] == RC.BASE_LABEL)
        level = ex["constraint_met"]
        ok = (lambda r: r["dev_acc1"] >= base["dev_acc1"] - 1e-9 and r["dev_acc3"] >= base["dev_acc3"] - 1e-9) \
            if str(level).startswith("top-1 and top-3") else \
            (lambda r: r["dev_acc3"] >= base["dev_acc3"] - 1e-9) if str(level).startswith("top-3") else (lambda r: True)
        rivals = [r for r in sorted(board, key=lambda r: -r["dev_macro_f1"])
                  if r is not chosen and r["label"] != RC.BASE_LABEL and ok(r)][:TOP - 1]
        opts = [chosen] + rivals
        classes = np.array(sorted(cases.loc[scope[mode], "root_cause"].unique()))
        folds = []
        for w, trm, vam in SP.dev_folds(cases["week"].to_numpy(), dev, dev_weeks):
            mem = trm & scope[mode]
            q = vam & scope[mode]
            fold = {"y": cases.loc[q, "root_cause"].to_numpy(), "pred": {}}
            for r in opts:
                sc = RC.method_scores(r["cfg"], mode, cases[mem], xs[mode][mem], cases[q], xs[mode][q], classes)
                fold["pred"][r["label"]] = classes[sc.argmax(1)]
            folds.append(fold)
        f1 = lambda y, p: f1_score(y, p, labels=classes, average="macro", zero_division=0)   # noqa: E731
        out.append({"study": "7_root_cause", "mode": mode, "metric": f"macro-F1 (mode {mode})",
                    "tie_break": f"top-3 floor ({level}), then highest macro-F1",
                    "rows": paired(folds, [r["label"] for r in opts], chosen["label"], f1, stratify=False)})
    return out


def s_calibration(ctx):
    res = load_json("8_calibration")
    keys = [r["key"] for r in sorted(res["calibration"], key=lambda r: r["dev_brier"])[:TOP]]
    win = res["decision"]["method"]
    keys = list(dict.fromkeys([win] + keys))[:TOP]
    prof = use_profile(ctx)
    pred = ctx.decisions.get("predictor", C.PREDICTOR)
    df = hw_frame(ctx.training_set(*ctx.window()))
    x, y = model_matrix(df, prof), df["label_hw"].to_numpy()
    fit = lambda a, b: E.build_predictor(pred, profile=prof).fit(a, b)   # noqa: E731
    folds = []
    for tr, va in fold_week_splits(df):
        base = fit(x[tr], y[tr])
        oof, fms = CAL.inner_oof(x[tr], y[tr], fit)
        folds.append({"y": y[va], "pred": {CAL.NAMES[k]: CAL.CalibratedModel(k, base, oof, y[tr], fms).score(x[va])
                                           for k in keys}})
    return {"study": "8_calibration", "metric": "Brier score (lower is better)",
            "tie_break": "lowest Brier; within 1% counts as tied and the simplest method wins",
            "rows": paired(folds, [CAL.NAMES[k] for k in keys], CAL.NAMES[win], brier_score_loss, higher=False)}


def s_two_sets(ctx, study, names, adopted):
    """Studies 9 and 10: base features vs base + extra columns."""
    pred = ctx.decisions.get("predictor", C.PREDICTOR)
    lb, mc = ctx.window()
    full = ctx.training_set(lb, mc)
    df = hw_frame(full)
    y = df["label_hw"].to_numpy()
    base = df[C.FEATURE_COLS].to_numpy()
    if study == "9_onset":
        ends = np.array([F.to_day(r) for r in df["ref_date"]]) - C.GAP
        sets = {names[0]: (base, False),
                names[1]: (np.hstack([base, F.onset_matrix(ctx.store, df["host"].tolist(), ends, lb - C.GAP)]), False)}
    else:
        sets = {names[0]: (base, False), names[1]: (np.hstack([base, df[C.PROFILE_COLS].to_numpy()]), True)}
    folds = []
    for tr, va in fold_week_splits(df):
        folds.append({"y": y[va], "pred": {n: E.build_predictor(pred, profile=p).fit(xx[tr], y[tr]).predict_proba(xx[va])[:, 1]
                                           for n, (xx, p) in sets.items()}})
    return {"study": study, "metric": "ROC-AUC",
            "tie_break": "adoption rule: " + (SP.addon_adopt([0.0] * len(folds))[3] if SP.v5()
                                             else "+0.02 mean AUC and better on both weeks"),
            "rows": paired(folds, names, names[1] if adopted else names[0], auc)}


# ------------------------------------------------------------------ run + reports
def run(ctx):
    ctx.log("[tune 11] significance + statistical ties for every selection study")
    t0 = time.time()
    feats = ctx.decisions.get("features", {})
    jobs = [("1_windows", s_windows), ("2_predictor", s_predictor), ("3_text", s_text), ("4_kg", s_kg),
            ("5_fusion", s_fusion), ("7_root_cause", s_root_cause), ("8_calibration", s_calibration),
            ("9_onset", lambda c: s_two_sets(c, "9_onset", ["Base telemetry (135)", "Base + onset (150)"],
                                             feats.get("onset", False))),
            ("10_profile", lambda c: s_two_sets(c, "10_profile", ["Telemetry (135)", "Telemetry + profile (139)"],
                                                feats.get("profile", False)))]
    results = []
    for name, fn in jobs:
        if load_json(name) is None:
            ctx.log(f"    {name}: no saved results - skipped")
            continue
        t = time.time()
        r = fn(ctx)
        for one in (r if isinstance(r, list) else [r]):
            results.append(one)
            tied = [x["option"] for x in one["rows"] if x["tied"]]
            ctx.log(f"    {one['study']}{' mode ' + one['mode'] if 'mode' in one else ''}: "
                    f"{len(tied)} of {len(one['rows']) - 1} runners-up tied with the winner ({time.time() - t:.0f}s)")
    for r in results:
        append_to_study(r)
    write_summary(results, time.time() - t0)
    save_json("11_significance", {"studies": results, "n_boot": B, "top": TOP})
    return results


def table(rep, r):
    rep.table(r["rows"], [("Option", "option", 60, None), ("value", "value", 9, "{:.4f}"),
                          ("diff vs winner", "diff", 15, "{:+.4f}"), ("95% CI low", "ci_low", 11, "{:+.4f}"),
                          ("high", "ci_high", 9, "{:+.4f}"), ("p", "p_value", 7, "{:.3f}"),
                          ("", "flag", 10, None)])


def tied_line(r):
    tied = [x["option"] for x in r["rows"] if x["tied"]]
    win = next(x["option"] for x in r["rows"] if x["winner"])
    return (f"Statistically tied with the winner ({win}): {', '.join(tied) if tied else 'none'}. "
            f"Tie-break used: {r['tie_break']}.")


def _flag(r):
    for x in r["rows"]:
        x["flag"] = "WINNER" if x["winner"] else ("tied" if x["tied"] else
                                                   ("worse" if (x["diff"] < 0) == (x["better_metric"] == "higher") else "better"))


def append_to_study(r):
    _flag(r)
    path = C.TUNING_OUT / f"{r['study']}_summary.txt"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    marker = "\nSTATISTICAL TIES WITH THE WINNER (T16)"
    head = text.split(marker)[0] if "mode" not in r or r["mode"] == "B" else text
    rep = Report("", "", "")
    rep.lines = []
    rep.add(marker.strip() + (f" - MODE {r['mode']}" if "mode" in r else ""))
    rep.add("-" * 60)
    rep.para(f"Top options re-scored on the selection rows; metric: {r['metric']}. Paired comparison with the winner, "
             f"95% CI of the difference; tied = CI contains 0.")
    table(rep, r)
    rep.para(tied_line(r))
    path.write_text(head.rstrip("\n") + "\n" + "\n".join(rep.lines) + "\n", encoding="utf-8")


def write_summary(results, secs):
    rep = Report("STUDY 11 - SIGNIFICANCE AND STATISTICAL TIES (ALL SELECTION STUDIES)",
                 "Is each study's winner significantly better than its closest alternatives?",
                 f"Top {TOP} options per study re-scored on the study's own selection data. Two-fold studies: paired "
                 f"bootstrap ({B} resamples, rows resampled within each fold). Fusion: corrected resampled t-test over "
                 "25 folds. Tied = 95% CI of the difference contains 0.")
    rep.h("OVERVIEW")
    rep.table([{"study": r["study"] + (f" ({r['mode']})" if "mode" in r else ""), "metric": r["metric"],
                "tied": sum(x["tied"] for x in r["rows"]), "n": len(r["rows"]) - 1,
                "win": next(x["option"] for x in r["rows"] if x["winner"])} for r in results],
              [("Study", "study", 22, None), ("Winner", "win", 52, None), ("tied", "tied", 6, "{}"),
               ("of", "n", 4, "{}"), ("Metric", "metric", 40, None)])
    for r in results:
        rep.h(r["study"] + (f" - mode {r['mode']}" if "mode" in r else ""))
        table(rep, r)
        rep.para(tied_line(r))
    rep.h("HOW TO READ THIS")
    rep.para("With two development weeks, many runners-up are statistically tied with the winner. That is expected: "
             "the data cannot separate close options. The tie-break rule of each study (stated per study) is what "
             "chose among them, and the thesis should present the winner as 'best under the pre-registered rule', not "
             "as 'significantly best', wherever a tie is listed.")
    rep.para(f"Runtime {secs / 60:.1f} min.")
    rep.write("11_significance")
