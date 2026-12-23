"""F6 - Fleet-scale precision on the new weeks (W38-W41), from the M5 predictions.

Same weighting as the W37 reports (reports.fleet_rows): clean controls stand for the eligible no-ticket Orion fleet,
device-health and other-ticket devices count once each (all are in the cohort). Each device appears once over the
27-day period, so "N alerts a day" = N x 27 fleet alerts in total. Frozen model = clean test (F3); current model =
secondary, post-hoc. Assumption: the fleet size is the 27 Jul - 13 Sep count (config.FLEET_ORION_DEVICES); the
W38-W41 count was dry-run only (4.13 GB) and not run.
Run: python3 -m orion_ew.evaluation.fleet_new_weeks
"""

import json

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.fleet_new_weeks")["RESULTS"]
PRED = _paths("evaluation.fleet_new_weeks")["PRED"]
N_DAYS = _cfg("evaluation", "fleet_new_weeks")["N_DAYS"]                      # 14 Sep - 10 Oct
BUDGETS = [n for _, n in C.ALERT_CAPACITY]
N_BOOT = _cfg("evaluation", "fleet_new_weeks")["N_BOOT"]


def fleet_weights(d):
    """Per-row negative sampling fraction: controls = sampled share of the eligible no-ticket fleet, others = 1."""
    from orion_ew.features.features import virtual_hosts
    inc = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    dev = pd.read_parquet(C.DEVICES, columns=["host", "pool"])
    clean = set(dev.loc[dev["pool"] == "control_pull", "host"]) - inc
    n_ctrl = int((d["group"] == "control").sum())
    eligible_share = n_ctrl / len(clean)     # VMs and devices without 14 days of telemetry count as ineligible
    eligible_fleet = C.FLEET_NO_TICKET_DEVICES * eligible_share
    nf = n_ctrl / eligible_fleet
    info = {"clean_controls_pulled": len(clean), "controls_scored": n_ctrl, "eligible_share": eligible_share,
            "eligible_fleet": eligible_fleet, "neg_fraction": nf, "one_control_stands_for": 1 / nf,
            "virtual_excluded": len(clean & virtual_hosts()) if C.EXCLUDE_VIRTUAL else 0}
    return np.where(d["group"].to_numpy() == "control", nf, 1.0), info


def evaluate(d, nfw, n_boot=N_BOOT):
    y = d["y"].to_numpy()
    rows = []
    for col in [c for c in d.columns if c.startswith(("Frozen", "Current", "Hardware"))]:
        s = d[col].to_numpy()
        ap = EV.pr_auc_with_ci(y, s, n_boot, neg_fraction=nfw)
        cap = EV.precision_at_capacity(y, s, N_DAYS, BUDGETS, neg_fraction=nfw, n_boot=n_boot)
        role = ("primary (clean test)" if col.startswith("Frozen") else
                "secondary (post-hoc)" if col.startswith("Current") else "baseline")
        r = {"score": col, "role": role,
             "fleet PR-AUC": f"{ap['fleet_value']:.4f} ({ap['fleet_ci_low']:.4f}-{ap['fleet_ci_high']:.4f})",
             "fleet PR-AUC / base rate": f"{ap['fleet_value'] / ap['fleet_base_rate']:.1f}x"}
        for b, p, lo, hi, rec in zip(BUDGETS, cap["precision"], cap["ci_low"], cap["ci_high"], cap["recall"]):
            r[f"fleet precision @ {b}/day"] = f"{p:.3f} ({lo:.3f}-{hi:.3f})"
            r[f"fleet recall @ {b}/day"] = f"{rec:.3f}"
        r["_fleet_base"] = ap["fleet_base_rate"]
        rows.append(r)
    return pd.DataFrame(rows)


def w37_reference():
    """W37 fleet values already reported: current model (results/) and the frozen model at freeze (results_pre_s0/)."""
    out = []
    for name, folder, note in (("Current model", "results", "device health vs everyone (D11 target)"),
                               ("Frozen model (at freeze)", "results_pre_s0", "device health vs clean controls only")):
        p = C.THESIS_OUT / folder
        if not (p / "rq1_core.json").exists():
            continue
        r = json.loads((p / "rq1_core.json").read_text())
        cap = pd.read_csv(p / "capacity.csv")
        cap = cap[cap["scale"] == "fleet"].set_index("alerts_per_day")
        ap = r["pr_auc"]
        row = {"score": name, "W37 population": note,
               "fleet PR-AUC": f"{ap['fleet_value']:.4f} ({ap['fleet_ci_low']:.4f}-{ap['fleet_ci_high']:.4f})"}
        for b in BUDGETS:
            if b in cap.index:
                c = cap.loc[b]
                row[f"fleet precision @ {b}/day"] = f"{c['precision']:.3f} ({c['ci_low']:.3f}-{c['ci_high']:.3f})"
        out.append(row)
    return pd.DataFrame(out)


def fresh_section(n_boot):
    """D2 + D4: the same fleet numbers with the fresh controls (never pulled or trained on) standing for the no-ticket
    fleet, sized by the W38-W41 fleet count."""
    from orion_ew.evaluation import frozen_eval as FE
    if not (FE.FRESH_PRED.exists() and FE.FRESH_INFO.exists() and C.FLEET_COUNT_NEW_WEEKS.exists()):
        return None
    d = pd.read_parquet(FE.FRESH_PRED)
    info = json.loads(FE.FRESH_INFO.read_text())
    fleet = json.loads(C.FLEET_COUNT_NEW_WEEKS.read_text())["orion_devices"]
    tick = len(set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna()) &
               set(pd.read_parquet(C.DEVICES, columns=["host"])["host"]))
    eligible = (fleet - tick) * info["fresh_eligible_share"]
    nf = info["fresh_scored"] / eligible
    w = np.where(d["group"].to_numpy() == "fresh", nf, 1.0)
    un = d["unseen_by_both_models"].to_numpy()
    meta = {"fleet_w38_w41": fleet, "ticket_devices": tick, "eligible_no_ticket_fleet": eligible,
            "one_fresh_control_stands_for": 1 / nf, **info}
    return evaluate(d, w, n_boot).drop(columns="_fleet_base"), \
        evaluate(d[un].reset_index(drop=True), w[un], n_boot).drop(columns="_fleet_base"), meta


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(PRED)
    nfw, info = fleet_weights(d)
    t = evaluate(d, nfw, n_boot)
    base = t["_fleet_base"].iat[0]
    t = t.drop(columns="_fleet_base")
    t.to_csv(RESULTS / "fleet_new_weeks.csv", index=False)
    ref = w37_reference()
    n = d["group"].value_counts()
    lines = ["# F6 - Fleet numbers on the new weeks (W38-W41)", "",
             f"*M5 cohort, 14 Sep - 10 Oct ({N_DAYS} days; W41 partial): {n.get('y', 0):,} device-health, "
             f"{n.get('other', 0):,} other-ticket, {n.get('control', 0):,} clean controls, each device once. Fleet "
             "weighting as in the W37 reports: each clean control stands for "
             f"{info['one_control_stands_for']:,.0f} eligible no-ticket fleet devices; device-health and "
             "other-ticket devices count once (all are included). 'N alerts a day' = the top N x "
             f"{N_DAYS} fleet devices by score over the period. 95% CIs: stratified bootstrap ({n_boot}). "
             "Frozen model = primary, clean out-of-time test; current model = secondary, post-hoc (F3); "
             "hardware-model ticket rate = baseline (fitted on the current training set).*", "",
             "**Fleet-size assumption.** The fleet size is the existing count of distinct Orion devices for 27 Jul - "
             f"13 Sep ({C.FLEET_ORION_DEVICES:,}; `config.FLEET_ORION_DEVICES`), minus the {C.FLEET_TICKET_DEVICES:,} "
             f"ticket devices of that count = {C.FLEET_NO_TICKET_DEVICES:,} no-ticket devices; eligible share "
             f"{info['eligible_share']:.1%} of the {info['clean_controls_pulled']:,} clean controls (VMs and devices "
             f"with < {C.MIN_COVERAGE} days of telemetry are ineligible) -> {info['eligible_fleet']:,.0f} eligible "
             "fleet devices. A W38-W41 count (`scripts/fleet_count.sql` with 14 Sep - 10 Oct) was dry-run only: "
             "4.13 GB, about $0.026 at list price; not run pending approval. If the fleet grew or shrank, every "
             "fleet precision scales roughly with 1 / fleet size.", "",
             f"Fleet base rate (share of fleet devices with a new device-health ticket in the period): {base:.5f}.", "",
             "## W38-W41", "", EV._md(t, index=False), "",
             "## W37 values already reported (for comparison)", "",
             EV._md(ref, index=False) if len(ref) else "_not available_", "",
             "W37 numbers cover one week (7 days); W38-W41 numbers cover 27 days, so 'N a day' sums to a larger "
             "list over the period. The frozen model's W37 values come from the reports made at freeze time "
             "(`results_pre_s0/`), on the old target (vs clean controls only).", ""]
    fresh = fresh_section(n_boot)
    if fresh is not None:
        tf, tu, meta = fresh
        tf.to_csv(RESULTS / "fleet_new_weeks_fresh.csv", index=False)
        lines += ["## Device-disjoint fleet numbers: fresh controls + the W38-W41 fleet count (v4 Tier 3, D2 + D4)", "",
                  f"Fleet count 14 Sep - 10 Oct: **{meta['fleet_w38_w41']:,}** distinct Orion devices (D4, run 12 Oct; "
                  f"the 27 Jul - 13 Sep count above was {C.FLEET_ORION_DEVICES:,}). Minus {meta['ticket_devices']:,} "
                  f"ticket devices found in Orion, times the fresh controls' eligible share "
                  f"({meta['fresh_eligible_share']:.1%}) = {meta['eligible_no_ticket_fleet']:,.0f} eligible no-ticket "
                  f"devices; each of the {meta['fresh_scored']:,} fresh controls stands for "
                  f"{meta['one_fresh_control_stands_for']:,.0f} of them. Fresh controls were never pulled before and "
                  "never trained on; positives and other-ticket devices count once, as above.", "",
                  "### All positives and other-ticket devices", "", EV._md(tf, index=False), "",
                  f"### Only devices neither model trained on ({meta['positives_unseen']} positives, "
                  f"{meta['other_ticket_unseen']:,} other-ticket devices, every fresh control)", "",
                  EV._md(tu, index=False), ""]
        log(f"  fresh-control fleet table: {len(tf)} scores; fleet {meta['fleet_w38_w41']:,}")
    (RESULTS / "fleet_new_weeks.md").write_text("\n".join(lines), encoding="utf-8")
    (RESULTS / "fleet_new_weeks.json").write_text(json.dumps({"assumption": info, "n_days": N_DAYS}, indent=2,
                                                             default=float))
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/fleet_new_weeks.md")
    return t, info


if __name__ == "__main__":
    run()
