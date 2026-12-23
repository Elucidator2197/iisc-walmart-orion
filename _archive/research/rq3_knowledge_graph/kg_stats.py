"""B4 - RQ3 statistics for the knowledge graph: multiple testing, bundles, device-type adjustment, linked anomalies,
why-chain accuracy.

  1. Screen with false-discovery control: every shared factor (hardware model, OS, driver / app version, log template)
     with >= MIN_SUPPORT devices on W35+W36 gets a one-sided binomial p-value (device-health rate above the base
     rate); Benjamini-Hochberg at 5%. Survivors are checked once on W37 (lift, Wilson CI, BH-adjusted replication).
  2. Bundles: survivors whose W35+W36 device sets overlap with Jaccard >= 0.9 are one bundle (co-installed versions).
  3. Device-type adjustment: Mantel-Haenszel odds ratio stratified by hardware model (with the Robins-Breslow-
     Greenland CI and a one-sided CMH test), BH at 5% over the same factors.
  4. Linked anomalies (the RQ3 "link anomalies" claim): device-days with a log anomaly AND a telemetry anomaly within
     the last 3 days vs log-only / metric-only / neither. Log = S2 PCA score, metric = B1 Isolation Forest, each
     flagged at its top-5% threshold from the selection days. Outcome: Critical event 1-3 days ahead and device-
     health ticket 3-9 days ahead (S2 labels). Rates with Wilson CIs, risk ratios with 95% CIs.
  5. Why-chain accuracy: the production KG setting, mined on W35+W36, names the issue type / usual fix of W37
     device-health tickets; compared with the majority answer on the same tickets (exact McNemar test).
Run: python3 -m research.rq3_knowledge_graph.kg_stats
"""

import json

import numpy as np
import pandas as pd
from scipy import sparse, stats
from scipy.sparse.csgraph import connected_components

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.explain import graph as G
from research.rq3_knowledge_graph import kg_impact as KI
from research.rq3_knowledge_graph.kg_examples import FAMILY
from research.rq3_knowledge_graph.kg_examples import population
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.kg_stats")["RESULTS"]
FDR, JACCARD, LINK_DAYS, TOP_SHARE = _cfg("research", "kg_stats")["FDR"], _cfg("research", "kg_stats")["JACCARD"], _cfg("research", "kg_stats")["LINK_DAYS"], _cfg("research", "kg_stats")["TOP_SHARE"]


# ------------------------------------------------------------------ statistics helpers
def bh(p):
    """Benjamini-Hochberg adjusted p-values (q-values)."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    q = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out


def binom_p(k, n, p0):
    """One-sided P(X >= k) for X ~ Binomial(n, p0)."""
    return stats.binom.sf(np.asarray(k) - 1, np.asarray(n), p0)


def mantel_haenszel(tab):
    """tab: rows (factor, stratum) with a, b, c, d (exposed+case, exposed+control, unexposed+case, unexposed+control).
    Returns per factor: MH OR, RBG 95% CI, one-sided CMH p (continuity-corrected)."""
    t = tab.copy()
    n = t[["a", "b", "c", "d"]].sum(1).astype(float)
    t = t[n > 1].copy()
    n = n[n > 1]
    t["R"], t["S"] = t["a"] * t["d"] / n, t["b"] * t["c"] / n
    t["P"], t["Q"] = (t["a"] + t["d"]) / n, (t["b"] + t["c"]) / n
    t["E"] = (t["a"] + t["b"]) * (t["a"] + t["c"]) / n
    t["V"] = (t["a"] + t["b"]) * (t["c"] + t["d"]) * (t["a"] + t["c"]) * (t["b"] + t["d"]) / (n * n * (n - 1))
    t["PR"], t["PS_QR"], t["QS"] = t["P"] * t["R"], t["P"] * t["S"] + t["Q"] * t["R"], t["Q"] * t["S"]
    g = t.groupby("key")[["a", "E", "V", "R", "S", "PR", "PS_QR", "QS"]].sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        orr = g["R"] / g["S"]
        var = g["PR"] / (2 * g["R"] ** 2) + g["PS_QR"] / (2 * g["R"] * g["S"]) + g["QS"] / (2 * g["S"] ** 2)
        se = np.sqrt(var)
        z = (g["a"] - g["E"] - 0.5) / np.sqrt(g["V"])
    return pd.DataFrame({"mh_or": orr, "mh_lo": orr * np.exp(-1.96 * se), "mh_hi": orr * np.exp(1.96 * se),
                         "mh_p": np.where(g["V"] > 0, stats.norm.sf(z), 1.0)}, index=g.index)


def ci_str(v, lo, hi, f=".2f"):
    return f"{v:{f}} ({lo:{f}}-{hi:{f}})" if np.isfinite(v) else "-"


# ------------------------------------------------------------------ 1-3: factor screen
def screen(log):
    rows, y, a, b, weeks = population(log)
    e = KI.edges(rows, log)
    e["key"] = e["family"] + "|" + e["factor"]
    sa, base_a = KI.factor_stats(e, y, a)
    sb, base_b = KI.factor_stats(e, y, b)
    sa["key"], sb["key"] = sa["family"] + "|" + sa["factor"], sb["family"] + "|" + sb["factor"]
    n_all = len(sa)
    tested = sa[sa["devices"] >= KI.MIN_SUPPORT].copy()
    tested["p"] = binom_p(tested["health"], tested["devices"], base_a)
    tested["q"] = bh(tested["p"])
    q_all = bh(np.r_[tested["p"], binom_p(sa.loc[sa["devices"] < KI.MIN_SUPPORT, "health"],
                                          sa.loc[sa["devices"] < KI.MIN_SUPPORT, "devices"], base_a)])[:len(tested)]
    tested["q_all_factors"] = q_all
    tested = tested.merge(sb[["key", "devices", "health"]].rename(columns={"devices": "devices_B", "health": "health_B"}),
                          on="key", how="left").fillna({"devices_B": 0, "health_B": 0})
    tested["lift_B"] = (tested["health_B"] / tested["devices_B"].replace(0, np.nan)) / base_b
    tested["wilson_low_B"] = G.wilson_lower(tested["health_B"].to_numpy(), tested["devices_B"].to_numpy())
    old = tested["wilson_low"] > base_a                       # S4 rule (no multiple-testing control)
    surv = tested["q"] <= FDR
    log(f"  factors: {n_all:,} in the graph, {len(tested):,} with >= {KI.MIN_SUPPORT} devices tested; S4 rule "
        f"{int(old.sum()):,}; BH 5% survivors {int(surv.sum()):,}")

    # replication of survivors on W37, BH over the survivors seen there
    s = tested[surv].copy()
    seen = s["devices_B"] > 0
    s.loc[seen, "p_B"] = binom_p(s.loc[seen, "health_B"], s.loc[seen, "devices_B"], base_b)
    s.loc[seen, "q_B"] = bh(s.loc[seen, "p_B"].to_numpy())

    # bundles among survivors (W35+W36 device sets)
    ea = e[a[e["row"].to_numpy()] & e["key"].isin(set(s["key"]))]
    ids = {k: i for i, k in enumerate(s["key"])}
    X = sparse.csr_matrix((np.ones(len(ea)), ([ids[k] for k in ea["key"]], ea["row"].to_numpy())),
                          shape=(len(s), len(rows)))
    X.data[:] = 1
    inter = (X @ X.T).tocoo()
    size = np.asarray(X.sum(1)).ravel()
    jac = inter.data / (size[inter.row] + size[inter.col] - inter.data)
    keep = jac >= JACCARD
    adj = sparse.coo_matrix((np.ones(keep.sum()), (inter.row[keep], inter.col[keep])), shape=(len(s), len(s)))
    n_b, lab = connected_components(adj, directed=False)
    s["bundle"] = lab

    # Mantel-Haenszel by hardware model, for every tested factor
    model = e[e["family"] == "model"].drop_duplicates("row").set_index("row")["factor"]
    ra = np.flatnonzero(a)
    strata = pd.DataFrame({"row": ra, "model": model.reindex(ra).fillna("unknown").to_numpy(), "y": y[ra]})
    st_tot = strata.groupby("model")["y"].agg(["size", "sum"])
    et = e[a[e["row"].to_numpy()] & e["key"].isin(set(tested["key"]))][["key", "row"]].drop_duplicates()
    et = et.merge(strata, on="row")
    cnt = et.groupby(["key", "model"])["y"].agg(["size", "sum"]).reset_index()
    cnt = cnt.join(st_tot, on="model", rsuffix="_tot")
    tab = pd.DataFrame({"key": cnt["key"], "a": cnt["sum"], "b": cnt["size"] - cnt["sum"],
                        "c": cnt["sum_tot"] - cnt["sum"],
                        "d": (cnt["size_tot"] - cnt["sum_tot"]) - (cnt["size"] - cnt["sum"])})
    mh = mantel_haenszel(tab)
    tested = tested.join(mh, on="key")
    tested["mh_q"] = bh(tested["mh_p"].fillna(1).to_numpy())
    s = s.join(mh, on="key")
    s["mh_q"] = tested.set_index("key").loc[s["key"], "mh_q"].to_numpy()
    return dict(rows=rows, weeks=weeks, base_a=base_a, base_b=base_b, n_all=n_all, tested=tested, old=old,
                surv=s, n_bundles=n_b)


def bundle_table(s, base_a, base_b):
    out = []
    for bid, g in s.groupby("bundle"):
        r = g.sort_values(["q", "devices"], ascending=[True, False]).iloc[0]
        la, ha = EV.wilson_ci(int(r["health"]), int(r["devices"]))
        lb, hb = EV.wilson_ci(int(r["health_B"]), int(r["devices_B"])) if r["devices_B"] else (np.nan, np.nan)
        out.append({"family": FAMILY.get(r["family"], r["family"]),
                    "factor": str(r["factor"])[:60] + (f" (+{len(g) - 1} in bundle)" if len(g) > 1 else ""),
                    "W35+W36 devices": int(r["devices"]), "q (BH)": r["q"],
                    "W35+W36 lift": ci_str(r["lift"], la / base_a, ha / base_a),
                    "OR adjusted for hardware model": ci_str(r["mh_or"], r["mh_lo"], r["mh_hi"]),
                    "MH q": r["mh_q"], "W37 devices": int(r["devices_B"]),
                    "W37 lift": ci_str(r["lift_B"], lb / base_b, hb / base_b) if r["devices_B"] else "-",
                    "_q": r["q"]})
    return pd.DataFrame(out).sort_values("_q").drop(columns="_q")


# ------------------------------------------------------------------ 4: linked anomalies
def linked(log):
    s2 = pd.read_parquet(C.ARTIFACTS / "log_anomaly_scores.parquet",
                         columns=["host", "d", "pca", "split", "test", "y_critical", "y_ticket", "known"])
    s2 = s2[s2["split"] == "critical"].drop(columns="split")
    b1 = pd.read_parquet(C.EVAL / "b1_metric_anomaly_devicedays.parquet", columns=["host", "d", "iforest", "period"])
    b1 = b1[b1["period"] != "W38-W41"]
    m = s2.merge(b1[["host", "d", "iforest"]], on=["host", "d"], how="inner").sort_values(["host", "d"])
    sel = m["d"] <= pd.Timestamp("2026-08-31")
    thr_log = np.percentile(m.loc[sel, "pca"], 100 * (1 - TOP_SHARE))
    thr_met = np.percentile(m.loc[sel, "iforest"], 100 * (1 - TOP_SHARE))
    m["log_flag"], m["met_flag"] = (m["pca"] >= thr_log).astype(int), (m["iforest"] >= thr_met).astype(int)
    # flagged at least once in the last LINK_DAYS days (calendar days, per device)
    for c in ("log_flag", "met_flag"):
        m[c + "_3d"] = (m.set_index("d").groupby("host")[c].rolling(f"{LINK_DAYS}D").max()
                        .reset_index(level=0, drop=True).to_numpy())
    m["group"] = np.select([(m["log_flag_3d"] == 1) & (m["met_flag_3d"] == 1), m["log_flag_3d"] == 1,
                            m["met_flag_3d"] == 1], ["both (linked)", "log only", "metric only"], "neither")
    out = {}
    for label, part in {"Critical event 1-3 days ahead (test days 1-10 Sep)": m[m["test"]],
                        "Device-health ticket 3-9 days ahead (1-4 Sep, known problems removed)":
                            m[m["test"] & ~m["known"] & (m["d"] <= pd.Timestamp("2026-09-04"))]}.items():
        ycol = "y_critical" if label.startswith("Critical") else "y_ticket"
        yy = part[ycol].to_numpy()
        ref = part["group"] == "neither"
        rows = []
        for grp in ["both (linked)", "log only", "metric only", "neither"]:
            g = (part["group"] == grp).to_numpy()
            k, n = int(yy[g].sum()), int(g.sum())
            lo, hi = EV.wilson_ci(k, n)
            rr = KI.risk_ratio(yy[g | ref.to_numpy()], g[g | ref.to_numpy()]) if grp != "neither" else (1, 1, 1)
            rows.append({"group": grp, "device-days": n, "positives": k,
                         "rate (95% CI)": ci_str(k / max(n, 1), lo, hi, ".3f"),
                         "risk ratio vs neither": ci_str(*rr) if grp != "neither" else "1 (reference)"})
        both = (part["group"] == "both (linked)").to_numpy()
        single = part["group"].isin(["log only", "metric only"]).to_numpy()
        rr_bs = KI.risk_ratio(yy[both | single], both[both | single])
        lonly = (part["group"] == "log only").to_numpy()
        rr_bl = KI.risk_ratio(yy[both | lonly], both[both | lonly])
        out[label] = (pd.DataFrame(rows), rr_bs, float(yy.mean()), rr_bl)
        log(f"  linked {label[:20]}: " + "; ".join(f"{r['group']} {r['rate (95% CI)']}" for r in rows))
    return out, thr_log, thr_met


# ------------------------------------------------------------------ 5: why-chain accuracy
def why_chain_accuracy(log):
    from orion_ew.selection.common import week_split
    t = pd.read_parquet(C.TRAINING_SET)
    t = t[t["source"] != "feedback"].reset_index(drop=True)
    dev, test, dev_weeks, test_week = week_split(t)
    tr, te = t[dev].reset_index(drop=True), t[test].reset_index(drop=True)
    q = F.feature_quantiles(tr[tr["label_any"] == 0])
    tr_syms = G.symptom_lists(G.symptoms_frame(tr[C.FEATURE_COLS], q, C.SYMPTOM_PCT))
    te_syms = G.symptom_lists(G.symptoms_frame(te[C.FEATURE_COLS], q, C.SYMPTOM_PCT))
    cases = tr.loc[tr["source"] == "incident", ["host", "incident_number", "ref_date", "issue_type", "resolution",
                                                "label_hw"]].copy()
    cases["symptoms"] = [list(s) for s, src in zip(tr_syms, tr["source"]) if src == "incident"]
    cases["title"] = ""
    pats = G.mine_patterns(tr, tr_syms, lambda *a: None, C.MIN_PATTERN_SUPPORT)[0]
    ex = G.Explainer(pats, cases, C.PATTERN_SCORING, C.KG_METHOD, C.KG_K)
    hw_tr = tr[tr["label_hw"] == 1]
    maj_issue = hw_tr["issue_type"].value_counts().idxmax()
    maj_fix = hw_tr.loc[~hw_tr["resolution"].isin(G.UNKNOWN), "resolution"].value_counts().idxmax()
    idx = np.flatnonzero(te["label_hw"].to_numpy() == 1)
    expl = [ex.explain(te_syms[i]) for i in idx]
    issue = te.loc[idx, "issue_type"].to_numpy()
    res = te.loc[idx, "resolution"].to_numpy()
    kg_issue = np.array([x["likely_issue"] for x in expl]) == issue
    kg_fix = np.array([x["likely_fix"] for x in expl]) == res
    fx = ~pd.Series(res).isin(G.UNKNOWN).to_numpy()
    out = []
    for name, kg, base, mask, maj in (("Likely issue type", kg_issue, issue == maj_issue, np.ones(len(idx), bool),
                                       maj_issue),
                                      ("Usual fix", kg_fix, res == maj_fix, fx, maj_fix)):
        mc = EV.mcnemar_test(kg[mask], base[mask])
        n = int(mask.sum())
        lo, hi = EV.wilson_ci(int(kg[mask].sum()), n)
        blo, bhi = EV.wilson_ci(int(base[mask].sum()), n)
        out.append({"what": name, "tickets": n, "KG accuracy": ci_str(mc["accuracy_a"], lo, hi, ".3f"),
                    "majority answer accuracy": ci_str(mc["accuracy_b"], blo, bhi, ".3f"),
                    "majority answer": maj, "KG right, majority wrong": mc["a_right_b_wrong"],
                    "majority right, KG wrong": mc["b_right_a_wrong"], "McNemar p (exact)": mc["p_value"]})
    log(f"  why-chain accuracy ({test_week}, {len(idx)} device-health tickets): "
        + "; ".join(f"{r['what']} KG {r['KG accuracy']} vs majority {r['majority answer accuracy']}, "
                    f"p={r['McNemar p (exact)']:.3g}" for r in out))
    return pd.DataFrame(out), dev_weeks, test_week


def _verdict(r):
    if r["McNemar p (exact)"] >= 0.05:
        return "the KG ties the majority answer"
    return ("the KG beats the majority answer" if r["KG right, majority wrong"] > r["majority right, KG wrong"]
            else "the KG is worse than the majority answer")


# ------------------------------------------------------------------ report
def write(sc, bt, lk, thr_log, thr_met, wc, dev_weeks, test_week):
    t, s = sc["tested"], sc["surv"]
    seen = s["devices_B"] > 0
    fam = pd.DataFrame({
        "tested (>= 20 devices)": t.groupby("family").size(),
        "S4 rule (Wilson bound > base rate)": t[sc["old"]].groupby("family").size(),
        "BH 5% survivors": s.groupby("family").size(),
        "survivors seen on W37": s[seen].groupby("family").size(),
        "lift > 1 on W37": s[s["lift_B"] > 1].groupby("family").size(),
        "replicate at BH 5% on W37": s[s["q_B"] <= FDR].groupby("family").size(),
        "significant after hardware-model adjustment (MH, BH 5%)": t[t["mh_q"] <= FDR].groupby("family").size(),
    }).fillna(0).astype(int).reindex(KI.FAMILIES, fill_value=0)
    fam.loc["Total"] = fam.sum()
    fam.index = [FAMILY.get(i, i) for i in fam.index]
    both = s[(s["mh_q"] <= FDR) & (s["q_B"] <= FDR)]
    L = ["# B4 - Knowledge-graph statistics (RQ3): multiple testing, bundles, device-type adjustment, linked "
         "anomalies, why-chain accuracy", "",
         f"*Population as in S4 / F7: {len(sc['rows']):,} S0 log devices (VMs excluded), device health vs everyone "
         f"(D11). Screening on {'+'.join(sc['weeks'][:-1])} (base rate {sc['base_a']:.3f}); {sc['weeks'][-1]} is "
         f"used once to check replication (base rate {sc['base_b']:.3f}). Benjamini-Hochberg (BH) false-discovery "
         "control at 5%. Many factors share devices (positively dependent tests), where BH still controls the "
         "false-discovery rate.*", "",
         "## 1. Factor screen with false-discovery control", "",
         f"{sc['n_all']:,} factors seen on W35+W36 devices; {len(t):,} have >= {KI.MIN_SUPPORT} devices and are tested "
         "(one-sided binomial test: device-health rate above the base rate). The S4 rule (Wilson lower bound above "
         "the base rate, no correction) is shown for comparison. If every factor in the graph is counted as a test, "
         f"{int((t['q_all_factors'] <= FDR).sum()):,} factors survive BH.", "",
         EV._md(fam.reset_index().rename(columns={"index": "factor family"}), index=False), "",
         f"{len(s):,} survivors form **{sc['n_bundles']:,} bundles** (device sets overlapping with Jaccard >= "
         f"{JACCARD}: versions installed together count once). {int(seen.sum()):,} survivors appear on W37; "
         f"{int((s['lift_B'] > 1).sum()):,} have lift > 1 there and {int((s['q_B'] <= FDR).sum()):,} replicate "
         f"at BH 5%. {len(both):,} survivors stay significant after the hardware-model adjustment AND replicate.",
         "", "## 2. Bundles (one row each; top 25 by q)", "",
         "OR adjusted for hardware model = Mantel-Haenszel odds ratio across hardware-model strata (95% CI, "
         "Robins-Breslow-Greenland). An OR near 1 means the factor marks a device type, not an extra risk. A "
         "hardware-model factor cannot be adjusted for itself ('-').", "",
         EV._md(bt.head(25), index=False, floatfmt=".2g"), "",
         "## 3. Linked anomalies: does a log anomaly plus a telemetry anomaly mean more than either alone?", "",
         f"Each device-day is flagged by the S2 PCA log score and the B1 Isolation Forest telemetry score at their "
         f"top-{TOP_SHARE:.0%} thresholds from the selection days 24-31 Aug (log {thr_log:.2f}, telemetry "
         f"{thr_met:.3f}). Linked = both flagged at least once in the last {LINK_DAYS} days. Risk ratios vs "
         "'neither' with 95% CIs (log method).", ""]
    for label, (tab, rr_bs, base, rr_bl) in lk.items():
        L += [f"### {label}", "", f"Base rate {base:.3f}.", "", EV._md(tab, index=False), "",
              f"Linked vs a single anomaly (log only or metric only): risk ratio {ci_str(*rr_bs)}. Linked vs log "
              f"only (the stronger single signal): risk ratio {ci_str(*rr_bl)}.", ""]
    L += [f"## 4. Why-chain accuracy vs the majority answer ({test_week} device-health tickets)", "",
          f"Production KG setting ({C.KG_METHOD}, symptom p{C.SYMPTOM_PCT}, support {C.MIN_PATTERN_SUPPORT}, "
          f"k = {C.KG_K}) mined on {'+'.join(dev_weeks)} only; the majority answer is the most common issue / fix "
          "among the same weeks' device-health tickets. 'Unknown' counts as wrong. Issue types are keyword-derived "
          "from ticket text; fixes come from resolution notes.", "",
          EV._md(wc, index=False, floatfmt=".3g"), "",
          "## Reading", ""]
    crit_lab = next(k for k in lk if k.startswith("Critical"))
    tick_lab = next(k for k in lk if k.startswith("Device"))
    ct, crr, _, cbl = lk[crit_lab]
    tt, trr, _, _ = lk[tick_lab]
    r_of = lambda tab, g: tab.set_index("group").at[g, "rate (95% CI)"]   # noqa: E731
    wi = wc.set_index("what")
    L += [f"- Multiple testing: BH keeps {len(s):,} of the {int(sc['old'].sum()):,} factors the S4 rule implicated; "
          f"they collapse to {sc['n_bundles']:,} bundles, and {int((s['q_B'] <= FDR).sum()):,} replicate on W37 at BH "
          "5%. Shared factors are real and stable markers of risk.",
          f"- Device type: only {int((t['mh_q'] <= FDR).sum()):,} of {len(t):,} tested factors stay significant once "
          "hardware model is held fixed. Most implicated drivers and apps mark which device type a PC is, not an "
          "extra cause - consistent with S4's within-model ROC-AUC near 0.52.",
          f"- Linked anomalies, Critical event: linked device-days {r_of(ct, 'both (linked)')} vs log only "
          f"{r_of(ct, 'log only')}, metric only {r_of(ct, 'metric only')}, neither {r_of(ct, 'neither')}; linked vs "
          f"log only RR {ci_str(*cbl)}. Linking a telemetry anomaly to a log anomaly raises the Critical-"
          "event rate, although a telemetry anomaly alone does not.",
          f"- Linked anomalies, device-health ticket: linked {r_of(tt, 'both (linked)')} vs neither "
          f"{r_of(tt, 'neither')} (RR vs single {ci_str(*trr)}). No anomaly group predicts tickets; this is why "
          "the ticket predictor is supervised.",
          f"- Why-chains: likely issue {wi.at['Likely issue type', 'KG accuracy']} vs always answering "
          f"'{wi.at['Likely issue type', 'majority answer']}' {wi.at['Likely issue type', 'majority answer accuracy']}"
          f" (McNemar p = {wi.at['Likely issue type', 'McNemar p (exact)']:.2g}): "
          f"{_verdict(wi.loc['Likely issue type'])} for the issue. Usual fix {wi.at['Usual fix', 'KG accuracy']} vs "
          f"{wi.at['Usual fix', 'majority answer accuracy']} (p = {wi.at['Usual fix', 'McNemar p (exact)']:.2g}): "
          f"{_verdict(wi.loc['Usual fix'])} for the fix.", ""]
    (RESULTS / "b4_kg_stats.md").write_text("\n".join(L), encoding="utf-8")
    t.drop(columns=["q_all_factors"]).to_csv(RESULTS / "b4_factor_tests.csv", index=False)


def summary_lines():
    """Short B4 section for s4_kg_impact.md and kg.md (empty until B4 has run)."""
    p = C.EVAL / "b4_summary.json"
    if not p.exists():
        return []
    s = json.loads(p.read_text())
    return [B4_HEAD, "",
            f"With Benjamini-Hochberg control at 5%, {s['bh_survivors']:,} of {s['tested']:,} tested factors survive "
            f"(the uncorrected S4 rule implicated {s['s4_rule']:,}); they form {s['bundles']:,} bundles of "
            f"co-installed versions and {s['replicate_bh']:,} replicate on W37 at BH 5%. Only {s['mh_significant']:,} "
            "stay significant after a Mantel-Haenszel adjustment for hardware model. Linked log + telemetry "
            "anomalies and why-chain accuracy against the majority answer: `b4_kg_stats.md`.", ""]


B4_HEAD = _cfg("research", "kg_stats")["B4_HEAD"]


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[B4] knowledge-graph statistics")
    sc = screen(log)
    bt = bundle_table(sc["surv"], sc["base_a"], sc["base_b"])
    lk, thr_log, thr_met = linked(log)
    wc, dev_weeks, test_week = why_chain_accuracy(log)
    write(sc, bt, lk, thr_log, thr_met, wc, dev_weeks, test_week)
    s, t = sc["surv"], sc["tested"]
    summary = {"tested": len(t), "s4_rule": int(sc["old"].sum()), "bh_survivors": len(s),
               "bundles": int(sc["n_bundles"]), "replicate_bh": int((s["q_B"] <= FDR).sum()),
               "mh_significant": int((t["mh_q"] <= FDR).sum())}
    (C.EVAL / "b4_summary.json").write_text(json.dumps(summary, indent=2))
    for name in ("s4_kg_impact.md", "kg.md"):     # same section their generators add on the next full run
        f = RESULTS / name
        if f.exists():
            txt = f.read_text(encoding="utf-8")
            cut = txt.find(B4_HEAD)
            txt = (txt[:cut] if cut >= 0 else txt.rstrip("\n") + "\n\n") + "\n".join(summary_lines())
            f.write_text(txt, encoding="utf-8")
    log(f"  {summary}; wrote {RESULTS.relative_to(C.ROOT)}/b4_kg_stats.md")


if __name__ == "__main__":
    run()
