"""Study 4 - Knowledge Graph settings: are the 'likely issue' and 'usual fix' explanations right?

Patterns are mined from the development weeks only, then applied to device-health tickets in the
untouched week. For each setting we measure how often the KG names the right issue type and the
right fix, versus naive baselines (always answer the most common issue / fix). We also measure the
KG on its own as a risk ranker (AUC of the matched pattern's ticket rate).
"""

from collections import Counter

import numpy as np
from sklearn.metrics import roc_auc_score

from orion_ew.common import config as C
from orion_ew.features import features as F
from orion_ew.explain import graph as G
from orion_ew.selection import splits as SP
from orion_ew.selection.common import Report
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import quiet
from orion_ew.selection.common import save_json
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_settings as _cfg

PCTS = _cfg("selection", "kg")["PCTS"]
SUPPORTS = _cfg("selection", "kg")["SUPPORTS"]
SCORINGS = _cfg("selection", "kg")["SCORINGS"]
KS = _cfg("selection", "kg")["KS"]


def evaluate(ex, test, test_syms, rank_frame, rank_syms):
    hw = test["label_hw"].to_numpy() == 1
    issue_ok = fix_ok = issue_cov = fix_cov = fix_n = 0
    for keep, syms, it, res in zip(hw, test_syms, test["issue_type"], test["resolution"]):
        if not keep:
            continue
        e = ex.explain(syms)
        if e["likely_issue"] != "Unknown":
            issue_cov += 1
            issue_ok += e["likely_issue"] == it
        if res not in G.UNKNOWN:
            fix_n += 1
            if e["likely_fix"] != "Unknown":
                fix_cov += 1
                fix_ok += e["likely_fix"] == res
    n = int(hw.sum())
    score = []
    for syms in rank_syms:
        p = ex.best_pattern(syms)
        score.append(p["rate_hw"] if p else 0.0)
    y = rank_frame["label_hw"].to_numpy()
    return {"n_test_hw": n, "issue_coverage": issue_cov / n if n else 0, "issue_accuracy": issue_ok / issue_cov if issue_cov else 0,
            "issue_useful": issue_ok / n if n else 0, "fix_labeled": fix_n,
            "fix_coverage": fix_cov / fix_n if fix_n else 0, "fix_accuracy": fix_ok / fix_cov if fix_cov else 0,
            "fix_useful": fix_ok / fix_n if fix_n else 0, "kg_auc": float(roc_auc_score(y, score))}


def settings():
    for pct in PCTS:
        for sup in SUPPORTS:
            for sc in SCORINGS:
                yield {"method": "pattern", "symptom_pct": pct, "min_support": sup, "scoring": sc, "k": None}
        for k in KS:
            yield {"method": "cases", "symptom_pct": pct, "min_support": 30, "scoring": "-", "k": k}


def score_split(train, tst, combos):
    """Mine on `train`, evaluate every setting on `tst`. Returns {setting_key: metrics}."""
    q = F.feature_quantiles(train[train["label_any"] == 0])
    rank = hw_frame(tst)
    out = {}
    for pct in PCTS:
        tr_syms = G.symptom_lists(G.symptoms_frame(train[C.FEATURE_COLS], q, pct))
        te_syms = G.symptom_lists(G.symptoms_frame(tst[C.FEATURE_COLS], q, pct))
        rk_syms = G.symptom_lists(G.symptoms_frame(rank[C.FEATURE_COLS], q, pct))
        cases = train.loc[train["source"] == "incident", ["host", "incident_number", "ref_date", "issue_type",
                                                          "resolution", "label_hw"]].copy()
        cases["symptoms"] = [list(s) for s, src in zip(tr_syms, train["source"]) if src == "incident"]
        cases["title"] = ""
        mined = {}
        for s in [c for c in combos if c["symptom_pct"] == pct]:
            if s["min_support"] not in mined:
                mined[s["min_support"]] = G.mine_patterns(train, tr_syms, quiet, s["min_support"])[0]
            pats = mined[s["min_support"]]
            ex = (G.Explainer(pats, cases, s["scoring"], "pattern") if s["method"] == "pattern"
                  else G.Explainer(pats, cases, "lift_log_support", "cases", s["k"]))
            r = evaluate(ex, tst, te_syms, rank, rk_syms)
            r["patterns"] = len(pats)
            r["avg_symptoms"] = float(np.mean([len(x) for x in tr_syms]))
            r["combined"] = (r["issue_useful"] + r["fix_useful"]) / 2
            out[key(s)] = r
    return out


def key(s):
    return f"{s['method']}|{s['symptom_pct']}|{s['min_support']}|{s['scoring']}|{s['k']}"


def baselines(train, tst):
    hw_train = train[train["label_hw"] == 1]
    maj_issue = Counter(hw_train["issue_type"]).most_common(1)[0][0]
    maj_fix = Counter(hw_train[~hw_train["resolution"].isin(G.UNKNOWN)]["resolution"]).most_common(1)[0][0]
    t_hw = tst[tst["label_hw"] == 1]
    t_fix = t_hw[~t_hw["resolution"].isin(G.UNKNOWN)]
    return {"issue_useful": float((t_hw["issue_type"] == maj_issue).mean()),
            "fix_useful": float((t_fix["resolution"] == maj_fix).mean()) if len(t_fix) else 0.0,
            "majority_issue": maj_issue, "majority_fix": maj_fix, "n_hw": int(len(t_hw))}


def run(ctx):
    ctx.log("[tune 4/6] knowledge graph: symptom threshold x pattern support x scoring, plus case-based")
    lb, mc = ctx.window()
    full = ctx.training_set(lb, mc)
    dev, test, dev_weeks, test_week = week_split(full)
    d = full[dev].reset_index(drop=True)
    combos = list(settings())

    # Selection: blocked folds over the development weeks (mine on one week, judge on the other).
    fold_scores, fold_base = [], []
    wk_full = full["week"].to_numpy()
    for _, trm, vam in SP.dev_folds(wk_full, dev, dev_weeks):   # v4: as before; v5: 4 forward folds
        tr, va = full[trm].reset_index(drop=True), full[vam].reset_index(drop=True)
        fold_scores.append(score_split(tr, va, combos))
        fold_base.append(baselines(tr, va))
    # Report only: v4 mine on all development weeks, evaluate once on the untouched week; v5 the W39 fold.
    rep_label, rep_tr, rep_te = SP.report_split(wk_full, dev, test, test_week)
    d_rep, tst = full[rep_tr].reset_index(drop=True), full[rep_te].reset_index(drop=True)
    final_scores = score_split(d_rep, tst, combos)
    baseline = baselines(d_rep, tst)
    dev_base = {m: float(np.mean([b[m] for b in fold_base])) for m in ("issue_useful", "fix_useful")}

    rows = []
    for s in combos:
        k_ = key(s)
        dev_m = {m: float(np.mean([f[k_][m] for f in fold_scores]))
                 for m in ("issue_useful", "fix_useful", "issue_coverage", "combined", "kg_auc")}
        t = final_scores[k_]
        rows.append({**s, "patterns": t["patterns"], "avg_symptoms": t["avg_symptoms"],
                     "dev_issue": dev_m["issue_useful"], "dev_fix": dev_m["fix_useful"], "dev_combined": dev_m["combined"],
                     "dev_kg_auc": dev_m["kg_auc"], "issue_useful": t["issue_useful"], "issue_coverage": t["issue_coverage"],
                     "fix_useful": t["fix_useful"], "combined": t["combined"], "kg_auc": t["kg_auc"]})
    rows.sort(key=lambda r: (-r["dev_combined"], -r["dev_kg_auc"]))
    best = rows[0]
    ctx.decisions["kg"] = {"method": best["method"], "symptom_pct": best["symptom_pct"],
                           "min_support": best["min_support"],
                           "scoring": best["scoring"] if best["scoring"] != "-" else "lift_log_support",
                           "k": best["k"] or C.KG_K}
    prev = next(r for r in rows if r["method"] == "pattern" and r["symptom_pct"] == 90 and r["min_support"] == 30
                and r["scoring"] == "lift_log_support")

    rep = Report("STUDY 4 - KNOWLEDGE GRAPH SETTINGS",
                 "Which KG settings give the most accurate 'likely issue' and 'usual fix' for a flagged device?",
                 f"SELECTION: blocked folds over {', '.join(dev_weeks)} (mine patterns on one week, judge on the "
                 f"other). REPORT ONLY: mine on all development weeks, evaluate once on the {baseline['n_hw']} "
                 f"device-health tickets of untouched week {test_week}. 'Useful accuracy' = correct answers / all "
                 "tickets (abstaining counts as wrong), so a method cannot win by staying silent.")
    rep.h("WHAT WAS COMPARED")
    rep.para(f"Pattern method: symptom threshold {PCTS} (percentile of the healthy fleet) x minimum pattern "
             f"support {SUPPORTS} devices x pattern scoring {SCORINGS}. Case method: majority vote of the k most "
             f"similar past device-health cases, k in {KS}. {len(rows)} settings total.")
    rep.para("Scoring rules: 'lift' = raw lift; 'lift_log_support' = lift x log(support), rewards patterns seen "
             "often; 'wilson' = 95% lower confidence bound of the ticket rate, penalises small samples.")
    rep.h("BASELINES (no knowledge graph)")
    rep.para(f"Development folds: always the most common issue -> {dev_base['issue_useful']:.1%}; always the most "
             f"common fix -> {dev_base['fix_useful']:.1%}. Untouched week: always '{baseline['majority_issue']}' -> "
             f"{baseline['issue_useful']:.1%}; always '{baseline['majority_fix']}' -> {baseline['fix_useful']:.1%}.")
    rep.h("LEADERBOARD (ranked by development-fold score; untouched-week columns reported only)")
    rep.table(rows, [("Method", "method", 9, None), ("pct", "symptom_pct", 5, "p{}"), ("supp", "min_support", 6, "{}"),
                     ("scoring", "scoring", 18, None), ("k", "k", 5, "{}"),
                     ("Dev issue", "dev_issue", 11, "{:.1%}"), ("Dev fix", "dev_fix", 9, "{:.1%}"),
                     ("Dev comb", "dev_combined", 10, "{:.1%}"), ("Test issue", "issue_useful", 12, "{:.1%}"),
                     ("Test fix", "fix_useful", 10, "{:.1%}"), ("KG AUC", "kg_auc", 8, "{:.3f}")])
    rep.h("DECISION")
    rep.para(f"Chosen on development folds: {best['method']} method, symptom threshold p{best['symptom_pct']}"
             + (f", support {best['min_support']}, scoring '{best['scoring']}'" if best["method"] == "pattern"
                else f", k={best['k']}")
             + f" (dev combined {best['dev_combined']:.1%}). On the untouched week it names the right issue for "
             f"{best['issue_useful']:.1%} of device-health tickets (baseline {baseline['issue_useful']:.1%}) and the "
             f"right fix for {best['fix_useful']:.1%} (baseline {baseline['fix_useful']:.1%}). Previous product setting "
             f"(pattern, p90, support 30, lift_log_support): dev combined {prev['dev_combined']:.1%}, untouched "
             f"{prev['combined']:.1%}.")
    if best["issue_useful"] <= baseline["issue_useful"]:
        rep.para("HONEST NOTE: on issue type the KG does not beat 'always answer the most common issue'. Telemetry "
                 "symptoms alone cannot tell issue types apart well; the KG's value is the explanation (which "
                 "symptoms, how often they preceded tickets, what fixed look-alike devices), not classification.")
    rep.write("4_kg")
    save_json("4_kg", {"rows": rows, "baseline": baseline, "dev_baseline": dev_base, "decision": ctx.decisions["kg"]})
    return ctx.decisions["kg"]
