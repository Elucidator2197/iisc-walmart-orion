"""After the report: headline measures into the registry rows of the four daily runs, the validation scores of the recommended setup, and the removal of the raw score store."""

from __future__ import annotations

import json
import shutil
from typing import Dict

import numpy as np
import pandas as pd

from ew.direct import registry as RG
from ew.direct_daily import alerts as AL
from ew.direct_daily import eligible as EL
from ew.direct_daily import report as RP
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as S


def update_registry(log=S.log) -> None:
    d = S.report_dir()
    t1 = pd.read_csv(d / "table1_tickets_caught.csv")
    t2 = pd.read_csv(d / "table2_days_of_warning.csv")
    nm = pd.read_csv(d / "naming_top3_top1.csv")
    for fam in RP.FAMILIES:
        exp = f"direct_daily_v1_daily_{fam}"
        r = RG.latest(exp)
        if r is None:
            continue
        f = {}
        n = nm[(nm["method"] == f"daily {fam}, 7-day window, scored on the Saturday") & (nm["issue"] == "TOTAL")].iloc[0]
        f.update(scorable_tickets=n["scorable"], top3_tickets=n["top3"], top1_tickets=n["top1"], top3_hours=n["top3_hours"], top1_hours=n["top1_hours"])
        for b, tag in (("1", "1pct"), ("5", "5pct")):
            x = t1[(t1["setup"] == RP.sname("daily", fam, "w7", b)) & (t1["issue"] == "TOTAL")].iloc[0]
            f[f"alerts_{tag}_tickets"], f[f"alerts_{tag}_hours"] = x["tickets_caught"], x["hours_caught"]
        w = t2[(t2["setup"] == RP.sname("daily", fam, "w7", "1")) & (t2["issue"] == "TOTAL")].iloc[0]
        f["median_days_warning_1pct"] = w["median_days_of_warning"]
        RG.update_index(r["run_id"], f)
        log(f"registry: {exp} headline measures written")


def save_recommended_scores(setup_name: str, log=S.log) -> None:
    """Calibrated validation scores (all scorable PC-days of 3 Aug - 6 Sep) of the recommended setup: PC key, day, and the score of each issue for the window(s) used."""
    cadence, source, selector, budget = setup_name.split("|")
    variant = RP.calibration_variant()
    cal = AL.Calibrators(variant)
    fam = source if cadence == "daily" else None
    store = AL.Store(RP.FAMILIES)
    u = EL.universe()
    frames = []
    for j, d in enumerate(SCR.VAL_DAYS):
        if cadence == "weekly" and d.weekday() != 5:
            continue
        if cadence == "daily":
            pc, C = store.day(j), cal.cal_family(source, store.day_raw(source, j))
            cols = {f"p{w}d_issue{i}": C[:, wi, i] for wi, w in enumerate(S.WINDOWS) for i in range(S.K)}
        else:
            pc, C = store.sat_pc(j), cal.cal_weekly(source, store.sat_raw(source, j))
            cols = {f"p7d_issue{i}": C[:, i] for i in range(S.K)}
        frames.append(pd.DataFrame({"pc_key": u[pc].to_numpy(), "day": d, **cols}))
    out = pd.concat(frames, ignore_index=True)
    dest = S.sub("recommended")
    out.to_parquet(dest / "validation_scores.parquet", index=False, compression="zstd")
    (dest / "setup.json").write_text(json.dumps({"setup": setup_name, "calibration": variant, "issues": S.ISSUES, "windows": list(S.WINDOWS), "rows": len(out)}, indent=1))
    log(f"recommended setup {setup_name}: {len(out):,} calibrated PC-days saved to results/direct_daily_v1/recommended/")


def remove_raw_scores(log=S.log) -> float:
    free0 = S.free_gb()
    shutil.rmtree(SCR.sdir(), ignore_errors=True)
    shutil.rmtree(S.sub("_tmp"), ignore_errors=True)
    freed = S.free_gb() - free0
    log(f"raw score store and temp files removed; freed {freed:.2f} GB; free disk {S.free_gb():.1f} GB")
    return freed
