"""F7 - RQ3 evidence: the replicating knowledge-graph factors and three worked alert why-chains.

Part 1 rebuilds the S4 device-factor graph for the same population (production target, S0 log devices) and lists
the top replicating shared factors, ranked on W35+W36 only (Wilson lower bound of the device-health rate, as in S4)
and checked on W37 (report only). Factors installed on exactly the same devices (co-installed versions) are merged
into one row. Part 2 explains three current High-tier alerts: anomaly (driver vs healthy range) -> symptom ->
issue -> usual fix, with the evidence counts behind each link. Device IDs are salted hashes.
Run: python3 -m research.rq3_knowledge_graph.kg_examples
"""

import json

import numpy as np
import pandas as pd

from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.explain import graph as G
from research.rq3_knowledge_graph import kg_impact as KI
from orion_ew.models import model as M
from orion_ew.features.logs import log_hosts
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.kg_examples")["RESULTS"]
TOP = _cfg("research", "kg_examples")["TOP"]
FAMILY = _cfg("research", "kg_examples")["FAMILY"]


def wilson(k, n):
    lo, hi = EV.wilson_ci(int(k), int(n))
    return lo, hi


def population(log):
    t = pd.read_parquet(C.TRAINING_SET)
    t = t[(t["source"] != "feedback") & t["host"].isin(log_hosts())]
    rows = M.target_frame(t, "hw")[0]
    y = rows["label_hw"].to_numpy()
    weeks = sorted(rows["week"].unique())
    a, b = rows["week"].isin(weeks[:-1]).to_numpy(), (rows["week"] == weeks[-1]).to_numpy()
    return rows, y, a, b, weeks


def top_factors(e, y, a, b, log):
    sa, base_a = KI.factor_stats(e, y, a)
    sb, base_b = KI.factor_stats(e, y, b)
    imp = sa[(sa["devices"] >= KI.MIN_SUPPORT) & (sa["wilson_low"] > base_a)]
    imp = imp.merge(sb[["family", "factor", "devices", "health"]], on=["family", "factor"], how="left",
                    suffixes=("_A", "_B")).fillna({"devices_B": 0, "health_B": 0})
    imp["lift_A"] = imp["rate"] / base_a
    imp["lift_B"] = (imp["health_B"] / imp["devices_B"].replace(0, np.nan)) / base_b
    imp = imp[imp["lift_B"] > 1].copy()
    # Same device set on W35+W36 -> one co-installation cluster.
    ea = e[a[e["row"].to_numpy()]]
    keys = set(zip(imp["family"], imp["factor"]))
    sets = (ea[[k in keys for k in zip(ea["family"], ea["factor"])]]
            .groupby(["family", "factor"])["row"].apply(lambda r: hash(tuple(sorted(r)))))
    imp["cluster"] = [sets.get((f, x)) for f, x in zip(imp["family"], imp["factor"])]
    imp = imp.sort_values(["wilson_low", "devices_A"], ascending=False)
    first = imp.drop_duplicates("cluster")
    size = imp.groupby("cluster").size()
    out = []
    for _, r in first.head(TOP).iterrows():
        la, ha = wilson(r["health_A"], r["devices_A"])
        lb, hb = wilson(r["health_B"], r["devices_B"])
        n_same = int(size[r["cluster"]]) - 1
        out.append({"family": FAMILY.get(r["family"], r["family"]),
                    "factor": r["factor"] + (f" (+{n_same} co-installed on the same devices)" if n_same else ""),
                    "W35+W36 devices (health)": f"{int(r['devices_A'])} ({int(r['health_A'])})",
                    "W35+W36 lift (95% CI)": f"{r['lift_A']:.2f} ({la / base_a:.2f}-{ha / base_a:.2f})",
                    "W37 devices (health)": f"{int(r['devices_B'])} ({int(r['health_B'])})",
                    "W37 lift (95% CI)": f"{r['lift_B']:.2f} ({lb / base_b:.2f}-{hb / base_b:.2f})",
                    "replicates": "yes, CI above 1" if lb / base_b > 1 else "yes (lift > 1), CI includes 1"})
    stats = {"implicated": int(len(sa[(sa["devices"] >= KI.MIN_SUPPORT) & (sa["wilson_low"] > base_a)])),
             "replicating": int(len(imp)), "clusters": int(imp["cluster"].nunique()),
             "base_A": base_a, "base_B": base_b}
    return pd.DataFrame(out), imp, stats


def why_chain(r, ex, imp, versions, pat_rep, cases):
    """Evidence for one alert, link by link."""
    ids = list(r["symptom_ids"])
    drivers = json.loads(r["drivers"]) if isinstance(r["drivers"], str) else list(r["drivers"])
    p = ex.best_pattern(ids)
    nb = ex._neighbours(ids, ex.k)
    issues = pd.Series([cases.at[i, "issue_type"] for _, i in nb]).value_counts()
    fixes = pd.Series([cases.at[i, "resolution"] for _, i in nb]).value_counts()
    v = versions[versions["host"] == r["host"]]
    have = set(zip(v["kind"].astype(str), v["factor"].astype(str))) | {("model", str(r.get("model")))}
    shared = imp[[k in have for k in zip(imp["family"], imp["factor"])]].sort_values("lift_A", ascending=False)
    return {"drivers": drivers[:3], "symptoms": list(r["symptoms"]), "pattern": p, "neighbours": len(nb),
            "issues": issues, "fixes": fixes, "shared": shared,
            "pattern_rep": pat_rep.get(p["pattern"]) if p else None}


def example_md(i, r, w, asof):
    L = [f"### Example {i}: device `{A.key(r['host'])}` ({r['tier']} tier, risk {r['risk']:.3f}, as of {asof})", "",
         f"Ticket status: {r['status']}; telemetry days in window: {int(r['coverage_days'])}; hardware model: "
         f"{r.get('model', 'unknown')}.", "",
         "**1. Anomaly (telemetry vs the healthy fleet's 10th-90th percentile range):**", ""]
    for d in w["drivers"]:
        L.append(f"- {d['label']}: {d['value']:.1f}{' ' + d['unit'] if d.get('unit') else ''} "
                 f"(healthy range {d['normal_low']:.1f}-{d['normal_high']:.1f}; slope {d.get('slope', 0):+.2f}/day)")
    L += ["", f"**2. Symptoms (beyond the {C.SYMPTOM_PCT}th percentile of healthy devices):** "
              + "; ".join(w["symptoms"]), ""]
    p = w["pattern"]
    if p:
        lo, hi = EV.wilson_ci(int(p["tickets_hw"]), int(p["support"]))
        rep = w["pattern_rep"]
        L += [f"**3. Symptom -> issue (best replicating pattern `{p['pattern']}`):** {int(p['support']):,} devices "
              f"carry it, {int(p['tickets_hw']):,} filed a device-health ticket (rate {p['rate_hw']:.3f}, 95% CI "
              f"{lo:.3f}-{hi:.3f}; lift {p['lift_hw']:.2f} over the base rate). Most common issue among them: "
              f"{p['likely_issue']} ({p['issue_share']:.0%})."
              + (f" Replication: lift {rep['dev_lift']:.2f} on W35+W36 -> {rep['test_lift']:.2f} on W37 "
                 f"({int(rep['test_support'])} devices)." if rep else ""), ""]
    else:
        L += ["**3. Symptom -> issue:** no replicating pattern with lift > 1 matches.", ""]
    iss = ", ".join(f"{k} {v}" for k, v in w["issues"].head(3).items())
    fx = ", ".join(f"{k} {v}" for k, v in w["fixes"].head(3).items())
    L += [f"**Case vote (production KG method, {w['neighbours']} most similar past device-health cases by "
          f"symptoms):** issues: {iss or 'none'}.", "",
          f"**4. Issue -> usual fix:** pattern: {p['likely_fix'] if p else 'Unknown'}"
          + (f" ({p['fix_share']:.0%} of its device-health tickets)" if p else "")
          + f"; case vote fixes: {fx or 'none'}.", ""]
    sh = w["shared"]
    if len(sh):
        L += ["**Shared factors (S4) on this device that were implicated on W35+W36 and replicated on W37:**", ""]
        for _, s in sh.head(4).iterrows():
            L.append(f"- {FAMILY.get(s['family'], s['family'])} `{s['factor']}`: lift {s['lift_A']:.2f} "
                     f"(W35+W36, {int(s['devices_A'])} devices) / {s['lift_B']:.2f} (W37)")
        L.append("")
    else:
        L += ["**Shared factors (S4):** none of the replicating factors is present on this device.", ""]
    L += [f"**What the product shows:** likely issue \"{r['likely_issue']}\", action: {r['action']} "
          "(P3: the issue is named only for a nearly full disk; the chain above is context, not a diagnosis).", ""]
    return L


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[F7] knowledge-graph evidence")
    rows, y, a, b, weeks = population(log)
    e = KI.edges(rows, log)
    table, imp, stats = top_factors(e, y, a, b, log)
    table.to_csv(RESULTS / "s4_kg_top_factors.csv", index=False)

    alerts = pd.read_parquet(C.ALERTS)
    asof = pd.read_parquet(C.TELEMETRY, columns=["date"])["date"].max().date()
    ex = G.Explainer.load(replicated_only=True)
    cases = ex.cases
    rep = pd.read_csv(C.KG_REPLICATION).set_index("pattern").to_dict("index") if C.KG_REPLICATION.exists() else {}
    versions = KI.read_versions(log)
    versions = versions[(versions["last_day"] >= pd.Timestamp(asof) - pd.Timedelta(days=C.LOOKBACK))]
    high = alerts[alerts["tier"] == "High"].sort_values("risk", ascending=False)
    picks = list(high.drop_duplicates("pattern_issue").head(3).index)   # different pattern issues where possible
    picks += [i for i in high.index if i not in picks][:3 - len(picks)]
    ex_lines = []
    for i, idx in enumerate(picks, 1):
        r = high.loc[idx]
        ex_lines += example_md(i, r, why_chain(r, ex, imp, versions, rep, cases), asof)

    L = ["# S4 examples - RQ3 knowledge-graph evidence (F7)", "",
         f"*Population as in S4: {len(rows):,} S0 log devices (VMs excluded), device health vs everyone (D11). "
         f"Factors (hardware model, OS, driver and app versions, log templates) are linked to a device when present "
         f"in its prediction window. Implicated on {'+'.join(weeks[:-1])} = at least {KI.MIN_SUPPORT} devices and "
         f"a Wilson 95% lower bound of the device-health rate above the base rate ({stats['base_A']:.3f}); "
         f"replicates = lift > 1 on {weeks[-1]} (base rate {stats['base_B']:.3f}; report only, nothing chosen on "
         "it). Lift CIs are Wilson intervals of the rate divided by the base rate. Device IDs are salted hashes.*",
         "",
         f"{stats['implicated']:,} factors implicated, {stats['replicating']:,} replicate, forming "
         f"{stats['clusters']:,} distinct device sets (versions installed together on the same devices are one "
         "cluster).", "",
         f"## Top {TOP} replicating factors (ranked on W35+W36 by the Wilson lower bound; one row per device set)",
         "", EV._md(table, index=False), "",
         "Baseline: the device-type factor itself (hardware model) is in the same table; S4 shows that beyond "
         "device type these factors add little (within-model ROC-AUC 0.52-0.53).", "",
         "## Three worked alerts (why-chains)", "",
         f"Taken from the current alert list (High tier, as of {asof}), choosing different pattern issues where "
         "possible. Outcomes are not known yet (labels stop on 13 Sep). Pattern and case counts come from the "
         "production graph, mined on all labelled weeks (W35-W37); the replication line is the W35+W36 -> W37 "
         "check from `kg.md`. A device with an earlier ticket can be one of its own past cases, so its evidence "
         "counts include itself.", "", *ex_lines]
    (RESULTS / "s4_kg_examples.md").write_text("\n".join(L), encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/s4_kg_examples.md (+ s4_kg_top_factors.csv)")


if __name__ == "__main__":
    run()
