"""S4 - RQ3: a knowledge graph that links anomalies across devices and explains impact (blast radius).

Graph: Device -[IS_MODEL]-> HardwareModel, -[RUNS]-> OS, -[HAS_DRIVER]-> driver@version,
       -[HAS_APP]-> app@version, -[LOGGED]-> log template (S1), -[FILED]-> Ticket -[IS_TYPE]-> issue type.
A factor is any shared node (model, OS, driver version, app version, log template). Edges count only if the factor
was present in the device's prediction window (LOOKBACK days before the reference date, ending GAP days before).

  1. Implicated factors (period A = W35+W36 reference dates): device-health rate among the factor's devices has a
     Wilson 95% lower bound above the period base rate (>= MIN_SUPPORT devices).
  2. Replication: the implicated factors' lift on period B (W37).
  3. Blast radius: on period B, devices sharing >= 1 implicated factor vs the rest: device-health rate, risk ratio
     with 95% CI; and a graph score (max lift of the device's implicated factors) -> ROC-AUC, per factor family,
     against the hardware-model-only graph (= the device-type baseline).
  4. Why-chains: share of period-B device-health devices reached by >= 1 path device -> implicated factor ->
     period-A device-health devices, with examples.
Interim population: drivers, apps and logs exist only for ticket devices (old pulls), so the target is
device-health vs other-ticket devices (the M3 contrast). Rerun after S0 for the whole monitored set.
Run: python3 -m research.rq3_knowledge_graph.kg_impact
"""

import glob
import gzip
from sys import intern

import numpy as np
import orjson
import pandas as pd
from sklearn.metrics import roc_auc_score

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.evaluation.beyond_type import boot_within
from orion_ew.evaluation.beyond_type import within_auc
from orion_ew.explain.graph import wilson_lower
from orion_ew.data.ingest import short_host
from orion_ew.features.logs import EVENTS
from orion_ew.features.logs import log_hosts
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.kg_impact")["RESULTS"]
VERSIONS = _paths("research.kg_impact")["VERSIONS"]
MIN_SUPPORT = _cfg("research", "kg_impact")["MIN_SUPPORT"]
FAMILIES = _cfg("research", "kg_impact")["FAMILIES"]
FAMILY_NAMES = _cfg("research", "kg_impact")["FAMILY_NAMES"]


def read_versions(log=print):
    """(host, kind, name@version, first_day, last_day) from the driver and app tables (cached). Uses the S0 pull
    (every device; already first / last seen per week) when complete, else the older ticket-device pulls."""
    if VERSIONS.exists():
        return pd.read_parquet(VERSIONS)
    spec = {"device_drivers_daily_detail": ("driver", "driver_name", "driver_version"),
            "installed_application_daily_detail": ("app", "application_name", "application_version")}
    from orion_ew.data import store as ST
    s0 = all(ST.pull_complete("option_a", t) for t in spec)
    seen = {}
    for table, (kind, nk, vk) in spec.items():
        paths = [str(p) for p in ST.orion_files(table, "option_a" if s0 else "sep_incident_pull")]
        for path in paths:
            with (gzip.open(path, "rb") if path.endswith(".gz") else open(path, "rb")) as f:
                for line in f:
                    r = orjson.loads(line)
                    name = r.get(nk)
                    if not name:
                        continue
                    key = (intern(short_host(r.get("host") or r.get("computer_name"))), kind,
                           intern(f"{name}@{r.get(vk) or ''}"))
                    a = str(r.get("first_seen") or r.get("load_date") or "")[:10]
                    b = str(r.get("last_seen") or r.get("load_date") or "")[:10]
                    lo_hi = seen.get(key)
                    seen[key] = (min(lo_hi[0], a), max(lo_hi[1], b)) if lo_hi else (a, b)
            log(f"  {path.split('/data/')[-1]}: {len(seen):,} device-version pairs so far")
    v = pd.DataFrame([(h, k, f, a, b) for (h, k, f), (a, b) in seen.items()],
                     columns=["host", "kind", "factor", "first_day", "last_day"])
    v["first_day"], v["last_day"] = pd.to_datetime(v["first_day"]), pd.to_datetime(v["last_day"])
    for c in ("host", "kind", "factor"):
        v[c] = v[c].astype("category")
    v.to_parquet(VERSIONS, index=False)
    return v


def edges(rows, log=print):
    """Device-factor edges inside each row's prediction window: (row, family, factor)."""
    win = pd.DataFrame({"host": rows["host"], "row": np.arange(len(rows)),
                        "lo": rows["ref_date"] - pd.Timedelta(days=C.LOOKBACK),
                        "hi": rows["ref_date"] - pd.Timedelta(days=C.GAP)})
    dev = pd.read_parquet(C.DEVICES).drop_duplicates("host").set_index("host")
    parts = [pd.DataFrame({"row": win["row"], "family": "model",
                           "factor": rows["host"].map(dev["model"]).fillna("unknown").astype(str).to_numpy()}),
             pd.DataFrame({"row": win["row"], "family": "os",
                           "factor": rows["host"].map(dev["operating_system"]).fillna("unknown").astype(str).to_numpy()})]
    v = read_versions(log)
    v = v.assign(host=v["host"].astype(str)).merge(win, on="host")
    v = v[(v["first_day"] <= v["hi"]) & (v["last_day"] >= v["lo"])]
    parts.append(pd.DataFrame({"row": v["row"].to_numpy(), "family": v["kind"].astype(str).to_numpy(),
                               "factor": v["factor"].astype(str).to_numpy()}))
    ev = pd.read_parquet(EVENTS, columns=["host", "day", "template_id"])
    ev = ev.assign(host=ev["host"].astype(str), template_id=ev["template_id"].astype(str)) \
        .drop_duplicates(["host", "day", "template_id"]).merge(win, on="host")
    ev = ev[(ev["day"] >= ev["lo"]) & (ev["day"] <= ev["hi"])].drop_duplicates(["row", "template_id"])   # V5: both ends
    parts.append(pd.DataFrame({"row": ev["row"].to_numpy(), "family": "log", "factor": ev["template_id"].to_numpy()}))
    e = pd.concat(parts, ignore_index=True).drop_duplicates()
    log(f"  graph edges: {len(e):,} device-factor links over {e['factor'].nunique():,} factors "
        + ", ".join(f"{f}: {(e['family'] == f).sum():,}" for f in FAMILIES))
    return e


def factor_stats(e, y, mask):
    """Per factor on the rows in mask: devices, device-health devices, rate, Wilson lower bound, lift."""
    sub = e[mask[e["row"].to_numpy()]]
    yy = y[sub["row"].to_numpy()]
    g = pd.DataFrame({"family": sub["family"].to_numpy(), "factor": sub["factor"].to_numpy(), "y": yy}) \
        .groupby(["family", "factor"])["y"].agg(["size", "sum"]).reset_index()
    g.columns = ["family", "factor", "devices", "health"]
    base = y[mask].mean()
    g["rate"] = g["health"] / g["devices"]
    g["wilson_low"] = wilson_lower(g["health"].to_numpy(), g["devices"].to_numpy())
    g["lift"] = g["rate"] / base
    return g, base


def risk_ratio(y, inside):
    a, n1, b, n0 = y[inside].sum(), inside.sum(), y[~inside].sum(), (~inside).sum()
    if not (a and b and n1 and n0):
        return np.nan, np.nan, np.nan
    rr = (a / n1) / (b / n0)
    se = np.sqrt(1 / a - 1 / n1 + 1 / b - 1 / n0)
    return rr, rr * np.exp(-1.96 * se), rr * np.exp(1.96 * se)


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[S4] knowledge graph: linking, replication, blast radius (RQ3)")
    t = pd.read_parquet(C.TRAINING_SET)
    t = t[(t["source"] != "feedback") & t["host"].isin(log_hosts())]
    ctrl_with_versions = t.loc[t["label_any"] == 0, "host"].isin(set(read_versions(log)["host"].astype(str))).sum()
    if ctrl_with_versions >= 100 and C.OTHER_TICKETS_AS_NEGATIVES:
        rows = t.reset_index(drop=True)
        target = "device-health vs clean controls + other-ticket devices (production target, D11)"
    elif ctrl_with_versions >= 100:   # S0 pull: every device has drivers / apps / logs
        rows = t[(t["label_hw"] == 1) | (t["label_any"] == 0)].reset_index(drop=True)
        target = "device-health vs clean controls (production target)"
    else:
        rows = t[t["label_any"] == 1].reset_index(drop=True)
        target = "device-health vs other ticket (interim: only ticket devices have drivers / apps / logs)"
    y = rows["label_hw"].to_numpy()
    weeks = sorted(rows["week"].unique())
    A, B = rows["week"].isin(weeks[:-1]).to_numpy(), (rows["week"] == weeks[-1]).to_numpy()
    log(f"  target: {target}; {len(rows):,} devices")
    e = edges(rows, log)
    sa, base_a = factor_stats(e, y, A)
    imp = sa[(sa["devices"] >= MIN_SUPPORT) & (sa["wilson_low"] > base_a)].copy()
    sb, base_b = factor_stats(e, y, B)
    imp = imp.merge(sb[["family", "factor", "devices", "health", "lift"]], on=["family", "factor"], how="left",
                    suffixes=("_A", "_B"))
    imp["replicates"] = imp["lift_B"] > 1
    log(f"  implicated factors on {'+'.join(weeks[:-1])}: {len(imp)}; lift > 1 again on {weeks[-1]}: "
        f"{int(imp['replicates'].sum())} of {int(imp['lift_B'].notna().sum())} seen there")

    lift_of = {(f, x): l for f, x, l in zip(imp["family"], imp["factor"], imp["lift_A"])}
    eb = e[B[e["row"].to_numpy()]]
    eb = eb.assign(lift=[lift_of.get(k, np.nan) for k in zip(eb["family"], eb["factor"])])
    rows_b = np.flatnonzero(B)
    model_b = e[(e["family"] == "model")].set_index("row")["factor"].reindex(rows_b).fillna("unknown").to_numpy()
    blast = []
    for name, fams in [("Hardware model only (device-type baseline)", ["model"]),
                       *[(f"+ {FAMILY_NAMES[f]}", ["model", f]) for f in FAMILIES[1:]],
                       ("All factor families", FAMILIES), ("Log templates only", ["log"]),
                       ("Drivers + apps + logs (no device type)", ["driver", "app", "log"])]:
        sc = eb[eb["family"].isin(fams)].groupby("row")["lift"].max().reindex(rows_b).fillna(0).to_numpy()
        inside = sc > 0
        rr, lo, hi = risk_ratio(y[rows_b], inside)
        a = EV.auc_with_ci(y[rows_b], sc, 2000)
        w = within_auc(y[rows_b], sc, model_b)
        wl, wh = boot_within(y[rows_b], sc, model_b, 1000)
        blast.append({"graph": name, "devices in blast radius": int(inside.sum()),
                      "share": inside.mean(), "health rate inside": y[rows_b][inside].mean() if inside.any() else np.nan,
                      "health rate outside": y[rows_b][~inside].mean() if (~inside).any() else np.nan,
                      "risk ratio": f"{rr:.2f} ({lo:.2f}-{hi:.2f})" if np.isfinite(rr) else "-",
                      "ROC-AUC of max lift": f"{a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})",
                      "within-model ROC-AUC": f"{w:.3f} ({wl:.3f}-{wh:.3f})"})
    blast = pd.DataFrame(blast)
    for r in blast.itertuples():
        log(f"    {r.graph}: {r._2:,} devices inside, RR {r._6}, AUC {r._7}, within-model {r._8}")

    hb = rows_b[y[rows_b] == 1]
    reach = eb[eb["row"].isin(hb) & eb["lift"].notna()]
    covered = reach["row"].nunique() / max(len(hb), 1)
    by_fam = reach.groupby("family")["row"].nunique().reindex(FAMILIES, fill_value=0) / max(len(hb), 1)
    examples = chains(rows, reach, imp, 5)
    write_md(rows, weeks, e, imp, blast, covered, by_fam, examples, base_a, base_b, target)
    imp.to_csv(RESULTS / "s4_implicated_factors.csv", index=False)
    log(f"  why-chains reach {covered:.0%} of {weeks[-1]} device-health devices; wrote "
        f"{RESULTS.relative_to(C.ROOT)}/s4_kg_impact.md")


def chains(rows, reach, imp, n):
    rng = np.random.default_rng(C.RANDOM_STATE)
    info = imp.set_index(["family", "factor"])
    out = []
    for r in rng.choice(reach["row"].unique(), min(n, reach["row"].nunique()), replace=False):
        best = reach[reach["row"] == r].sort_values("lift", ascending=False).iloc[0]
        i = info.loc[(best["family"], best["factor"])]
        out.append(f"device `{rows.at[r, 'host'][:4]}...` ({rows.at[r, 'issue_type']}) -[{best['family']}]-> "
                   f"**{best['factor'][:70]}** <- shared by {int(i['devices_A'])} earlier ticket devices, "
                   f"{int(i['health_A'])} device-health ({i['lift_A']:.1f}x the base rate)")
    return out


def write_md(rows, weeks, e, imp, blast, covered, by_fam, examples, base_a, base_b, target):
    fam = e.groupby("family").agg(links=("row", "size"), factors=("factor", "nunique")).reindex(FAMILIES)
    fam.index = [FAMILY_NAMES[f] for f in fam.index]
    rep = imp.groupby("family").agg(implicated=("factor", "size"), seen_on_B=("lift_B", lambda s: int(s.notna().sum())),
                                    replicate=("replicates", "sum")).reindex(FAMILIES, fill_value=0)
    rep.index = [FAMILY_NAMES[f] for f in rep.index]
    top = imp.sort_values("lift_A", ascending=False).head(15)[["family", "factor", "devices_A", "lift_A", "devices_B",
                                                               "lift_B"]]
    top = top.assign(factor=top["factor"].str[:70])
    lines = ["# S4 - RQ3: knowledge graph linking, replication and blast radius", "",
             f"*Population: {len(rows):,} devices; target = {target}. Period A = "
             f"{'+'.join(weeks[:-1])} (base rate {base_a:.3f}), period B = {weeks[-1]} (base rate {base_b:.3f}). "
             f"Factors count only if present in the device's prediction window. Implicated = Wilson 95% lower bound "
             f"of the device-health rate above the period-A base rate, >= {MIN_SUPPORT} devices.*", "",
             "## Graph", "", EV._md(fam.reset_index().rename(columns={"index": "factor family"}), index=False), "",
             "## Implicated factors and replication on period B", "",
             EV._md(rep.reset_index().rename(columns={"index": "factor family"}), index=False), "",
             "**Top 15 implicated factors**", "", EV._md(top, index=False, floatfmt=".2f"), "",
             "## Blast radius on period B", "",
             "Devices sharing at least one implicated factor (from period A) vs the rest. ROC-AUC uses the largest "
             "period-A lift among the device's factors as a score. The first row is the device-type baseline. "
             "Within-model ROC-AUC compares only devices of the same hardware model (as in M1), so it shows what "
             "the factors add beyond device type; old app versions and store agents can still mark a device's role "
             "or disk image rather than a cause.", "",
             EV._md(blast, index=False, floatfmt=".3f"), "",
             "## Why-chains", "",
             f"{covered:.0%} of period-B device-health devices are reached by at least one path device -> "
             "implicated factor -> earlier device-health devices. By family: "
             + ", ".join(f"{k} {v:.0%}" for k, v in zip([FAMILY_NAMES[f] for f in by_fam.index], by_fam)) + ".", "",
             "Examples (random):", "", *[f"- {x}" for x in examples], ""]
    from research.rq3_knowledge_graph.kg_stats import summary_lines
    lines += summary_lines()
    (RESULTS / "s4_kg_impact.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
