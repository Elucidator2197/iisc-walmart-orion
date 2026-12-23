"""T35 - Knowledge-graph evaluation: what is in the graph, how strong are the mined patterns, how many alerts they
explain, and whether the patterns replicate on a week they were not mined on.

Descriptive part: the production graph and patterns (mined on every labelled week, as deployed).
Replication part: patterns re-mined on the selection weeks only (symptom thresholds from those weeks' healthy
controls), then each pattern's device-health rate and lift recomputed on the locked week.
Run: python3 -m research.rq3_knowledge_graph.kg_eval
"""

from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.explain import graph as G
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_paths as _paths

RESULTS = _paths("research.kg_eval")["RESULTS"]
quiet = lambda *a, **k: None   # noqa: E731


def schema(g):
    nodes = Counter(d["type"] for _, d in g.nodes(data=True))
    edges = Counter((g.nodes[u]["type"], d["rel"], g.nodes[v]["type"]) for u, v, d in g.edges(data=True))
    return (pd.DataFrame(sorted(nodes.items(), key=lambda kv: -kv[1]), columns=["node type", "count"]),
            pd.DataFrame([{"from": a, "relation": r, "to": b, "count": n} for (a, r, b), n in edges.most_common()]))


def distribution(p):
    cols = {"support": "support (devices)", "rate_hw": "confidence (device-health rate)", "lift_hw": "lift",
            "issue_share": "likely-issue share", "fix_share": "likely-fix share"}
    q = p[list(cols)].quantile([0, 0.1, 0.25, 0.5, 0.75, 0.9, 1]).T
    q.columns = ["min", "p10", "p25", "median", "p75", "p90", "max"]
    return q.rename(index=cols).reset_index(names="measure")


def members(sym_sets, pattern_id):
    sids = set(pattern_id.split(" + "))
    return np.array([sids <= s for s in sym_sets])


def replication(train, log):
    dev, test, dev_weeks, test_week = week_split(train)
    d, t = train[dev].reset_index(drop=True), train[test].reset_index(drop=True)
    q = F.feature_quantiles(d[d["label_any"] == 0])
    sd = G.symptom_lists(G.symptoms_frame(d[C.FEATURE_COLS], q, C.SYMPTOM_PCT))
    st = [set(s) for s in G.symptom_lists(G.symptoms_frame(t[C.FEATURE_COLS], q, C.SYMPTOM_PCT))]
    pat, base_dev = G.mine_patterns(d, sd, quiet)
    y = t["label_hw"].to_numpy()
    base_t = y.mean()
    rows = []
    for r in pat.itertuples(index=False):
        m = members(st, r.pattern_id)
        n, k = int(m.sum()), int(y[m].sum())
        rows.append({"pattern": r.pattern, "dev_support": r.support, "dev_lift": r.lift_hw, "test_support": n,
                     "test_hw": k, "test_lift": (k / n / base_t) if n else np.nan})
    rep = pd.DataFrame(rows)
    ok = rep["test_support"] >= 30
    rho = spearmanr(rep.loc[ok, "dev_lift"], rep.loc[ok, "test_lift"]).statistic
    up = rep[ok & (rep["dev_lift"] > 1)]
    # Does matching any lift > 1 pattern raise a locked-week device's device-health rate?
    strong = [set(pid.split(" + ")) for pid, l in zip(pat["pattern_id"], pat["lift_hw"]) if l > 1]
    hit = np.array([any(p <= s for p in strong) for s in st])
    k1, n1, k0, n0 = int(y[hit].sum()), int(hit.sum()), int(y[~hit].sum()), int((~hit).sum())
    lo1, hi1 = EV.wilson_ci(k1, n1)
    lo0, hi0 = EV.wilson_ci(k0, n0)
    summary = {"dev_weeks": dev_weeks, "test_week": test_week, "patterns_mined": len(pat),
               "patterns_testable": int(ok.sum()), "spearman_lift": float(rho),
               "dev_lift_gt1": len(up), "still_gt1_on_test": int((up["test_lift"] > 1).sum()),
               "matched": (k1, n1, lo1, hi1), "unmatched": (k0, n0, lo0, hi0)}
    log(f"  replication: {summary['still_gt1_on_test']}/{len(up)} patterns with lift > 1 keep it on {test_week}; "
        f"Spearman(dev lift, test lift) = {rho:.2f}")
    return rep, summary


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    g = G.load_graph()
    nodes, edges = schema(g)
    pat = pd.read_parquet(C.PATTERNS)
    alerts = pd.read_parquet(C.ALERTS)
    flagged = alerts[alerts["tier"] != "Normal"]
    train = pd.read_parquet(C.TRAINING_SET)
    train = train[train["source"] != "feedback"].reset_index(drop=True)
    rep, s = replication(train, log)
    nodes.to_csv(RESULTS / "kg_nodes.csv", index=False)
    edges.to_csv(RESULTS / "kg_edges.csv", index=False)
    rep.to_csv(RESULTS / "kg_replication.csv", index=False)
    write_md(nodes, edges, pat, distribution(pat), flagged, alerts, rep, s)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/kg.md (+ CSVs)")


def write_md(nodes, edges, pat, dist, flagged, alerts, rep, s):
    cov_k, cov_n = int(flagged["pattern"].notna().sum()), len(flagged)
    lo, hi = EV.wilson_ci(cov_k, cov_n)
    k1, n1, lo1, hi1 = s["matched"]
    k0, n0, lo0, hi0 = s["unmatched"]
    bands = pd.DataFrame([{"lift band": b, "patterns": int(m.sum()), "single symptoms": int((m & (pat["size"] == 1)).sum()),
                           "symptom pairs": int((m & (pat["size"] == 2)).sum())}
                          for b, m in (("< 1 (below average risk)", pat["lift_hw"] < 1),
                                       ("1 - 1.5", pat["lift_hw"].between(1, 1.5, inclusive="left")),
                                       ("1.5 - 2", pat["lift_hw"].between(1.5, 2, inclusive="left")),
                                       (">= 2", pat["lift_hw"] >= 2))])
    rels = sorted(edges.itertuples(index=False), key=lambda r: -r.count)
    mermaid = ["```mermaid", "graph LR"] + [f"  {r[0]}([{r[0]}]) -- \"{r[1]} ({r[3]:,})\" --> {r[2]}([{r[2]}])"
                                            for r in rels] + ["```"]
    lines = [
        "# T35 - Knowledge-graph evaluation", "",
        f"*Production graph and patterns (mined on every labelled week, symptom threshold p{C.SYMPTOM_PCT}, minimum "
        f"support {C.MIN_PATTERN_SUPPORT} devices, explainer method '{C.KG_METHOD}'). Replication: patterns re-mined "
        f"on {', '.join(s['dev_weeks'])} only and re-measured on {s['test_week']}.*", "",
        "## Schema", "", *mermaid, "",
        EV._md(nodes, index=False), "", EV._md(edges, index=False), "",
        "## Pattern strength", "",
        f"{len(pat)} patterns ({int((pat['size'] == 1).sum())} single symptoms, {int((pat['size'] == 2).sum())} "
        "symptom pairs). Lift = the pattern's device-health rate / the overall rate in the training sample.", "",
        EV._md(bands, index=False), "", EV._md(dist, index=False), "",
        "## Coverage", "",
        f"- Alerted devices (Elevated or High) with a matching pattern (lift > 1): {cov_k} of {cov_n} = "
        f"{cov_k / cov_n:.0%} ({lo:.0%}-{hi:.0%}).",
        f"- All scored devices with a matching pattern: {alerts['pattern'].notna().mean():.0%}.",
        "- High coverage is expected: almost every device has some symptom, and any pattern with lift just above 1 "
        "counts as a match. Coverage says the explanation is always available, not that it is informative.", "",
        f"## Replication on {s['test_week']}", "",
        f"- {s['patterns_mined']} patterns mined on the selection weeks; {s['patterns_testable']} have >= 30 devices "
        f"on {s['test_week']}.",
        f"- Rank agreement of lift between the two periods (Spearman): {s['spearman_lift']:.2f}.",
        f"- Of {s['dev_lift_gt1']} patterns with lift > 1 on the selection weeks, {s['still_gt1_on_test']} still have "
        f"lift > 1 on {s['test_week']}.",
        f"- {s['test_week']} devices matching any lift > 1 pattern: device-health rate {k1 / n1:.1%} "
        f"({lo1:.1%}-{hi1:.1%}, {n1:,} devices) vs {k0 / max(n0, 1):.1%} ({lo0:.1%}-{hi0:.1%}, {n0:,} devices) "
        "for the rest.", "",
        "**Top 10 patterns by selection-week lift, re-measured**", "",
        EV._md(rep.sort_values("dev_lift", ascending=False).head(10), index=False), "",
        "## Reading", "",
        (f"- No pattern reaches 2x lift (max {pat['lift_hw'].max():.2f})." if pat["lift_hw"].max() < 2 else
         f"- {int((pat['lift_hw'] >= 2).sum())} pattern(s) reach 2x lift (max {pat['lift_hw'].max():.2f}).")
        + " Single telemetry symptoms and pairs are weak "
        "evidence on their own; the predictor's strength comes from combining many features"
        + (" and the device profile" if C.PROFILE else "") + " (T22, T23).",
        "- The graph's value is navigational (device -> past incidents -> fixes, symptom -> issue flows) more than "
        "predictive. Study 4 found the same: the case-based explainer did not beat the majority-issue baseline.", "",
    ]
    from research.rq3_knowledge_graph.kg_stats import summary_lines
    lines += summary_lines()
    (RESULTS / "kg.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
