"""The rows of the Mac frame (frame_mac_v1): one row per Mac (active or retired) with 7 or more days of readings in the 43-day window ending the day before the Saturday S, S = W22..W36, with the same label, the same healthy
sampling (20 per case in training, 50 in validation, matched on the number of days with readings) and the same weights as the Windows frame (the sampling function of frame_v3b is used as it is).

The eligibility and labelling loop is the one of `ew.frame_v3b.rows.eligible_all` with two differences: the PC set (registry Macs, exclusion 'Mac' or 'Mac (retired)') and the last week (W36: the test labels W37-W41 are never read).
`check_windows()` runs the same loop on the Windows population and compares it with the stored frame_v3b rows (the loop must reproduce them exactly).
"""

from __future__ import annotations

import json
import time
from datetime import timedelta
from typing import Dict, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.improve.i8_mac import settings as S

GAP = 1
LAST_WEEK = 36


def registry() -> pd.DataFrame:
    return pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "in_population", "model", "manufacturer", "chassis_type", "operating_system"]).drop_duplicates("pc_key")


def mac_set() -> set:
    r = registry()
    return set(r.loc[r["exclusion"].isin(["Mac", "Mac (retired)"]), "pc_key"])


def eligible(pop: set, log=S.log) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(eligible PC-Saturdays with labels, per-Saturday counts) for the Saturdays W22..W36 of the PC set `pop` (the loop of RW.eligible_all)."""
    f = ST.fv()
    tg = ST.targets()
    tcols = [f"t{i}" for i in range(len(tg))]
    p = RW.tickets_for_labels()
    p = p[pd.to_datetime(p["opened"]) < S.TICKET_CUTOFF]
    first_w = int(f["first_week"])
    start = ST.window(ST.ref_day(first_w), GAP)[0]
    stop = ST.window(ST.ref_day(LAST_WEEK), GAP)[1]
    con = duckdb.connect()
    files = RW.telemetry_files()
    con.register("pop_df", pd.DataFrame({"pc_key": sorted(pop)}))
    con.execute("CREATE TEMP TABLE popt AS SELECT * FROM pop_df")
    con.execute(f"CREATE TEMP TABLE tdays AS SELECT DISTINCT t.pc_key, CAST(t.date AS DATE) AS day FROM read_parquet({files}) t JOIN popt USING (pc_key) "
                f"WHERE CAST(t.date AS DATE) BETWEEN DATE '{start.date()}' AND DATE '{stop.date()}'")
    horizon = int(f["horizon_days"])
    out, stats = [], []
    for w in range(first_w, LAST_WEEK + 1):
        Sd = ST.ref_day(w)
        a, b = ST.window(Sd, GAP)
        cov = con.execute(f"SELECT pc_key, count(*) AS days FROM tdays WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1 HAVING count(*) >= {int(f['min_days'])}").df()
        cov = cov.sort_values("pc_key", kind="mergesort").reset_index(drop=True)
        label_end = Sd + timedelta(days=horizon - 1)
        m = (p["day"] >= Sd) & (p["day"] <= label_end)
        g = p[m].groupby("pc")[tcols + ["any_excluded"]].max()
        d = cov.merge(g, left_on="pc_key", right_index=True, how="left")
        for c in tcols + ["any_excluded"]:
            d[c] = d[c].fillna(False).astype(bool)
        d["case"] = d[tcols].any(axis=1)
        d["wk"], d["ref_day"] = w, Sd
        out.append(d)
        stats.append({"week": ST.week_label(w), "block": ST.block_of(w), "reference_day": str(Sd.date()), "window": f"{a.date()}..{b.date()}", "eligible_pcs": int(len(d)), "cases": int(d["case"].sum()),
                      "dropped_excluded_only": int((d["any_excluded"] & ~d["case"]).sum()), **{f"positives_{tg[i]}": int(d[tcols[i]].sum()) for i in range(len(tg))}})
    return pd.concat(out, ignore_index=True), pd.DataFrame(stats)


def frame_dir():
    return S.sub("frame")


def build(log=S.log) -> Dict[str, int]:
    d = frame_dir()
    if (d / "rows_validation.parquet").exists():
        return json.loads((d / "rows_summary.json").read_text())
    t0 = time.time()
    el, stats = eligible(mac_set(), log)
    rows = RW.sample_rows(el, log=lambda m: None)
    el.to_parquet(d / "eligible_all.parquet", index=False, compression="zstd")
    stats.to_csv(d / "saturday_counts.csv", index=False)
    for b in ("train", "validation"):
        rows[rows["block"] == b].reset_index(drop=True).to_parquet(d / f"rows_{b}.parquet", index=False, compression="zstd")
    res = {"train_rows": int((rows["block"] == "train").sum()), "validation_rows": int((rows["block"] == "validation").sum()),
           "train_cases": int(rows[rows["block"] == "train"]["label"].sum()), "validation_cases": int(rows[rows["block"] == "validation"]["label"].sum()),
           "eligible_pc_saturdays": int(len(el)), "seconds": time.time() - t0}
    (d / "rows_summary.json").write_text(json.dumps(res, indent=1))
    log(f"Mac rows: train {res['train_rows']:,} ({res['train_cases']} cases), validation {res['validation_rows']:,} ({res['validation_cases']} cases); {res['seconds']:.0f} s")
    return res


def check_windows(log=S.log) -> Dict[str, object]:
    """The loop on the Windows population against the stored frame_v3b rows (must be identical)."""
    p = S.report_dir() / "rows_check_windows.json"
    if p.exists():
        return json.loads(p.read_text())
    t0 = time.time()
    el, stats = eligible(RW.registry_population(), log)
    rows = RW.sample_rows(el, log=lambda m: None)
    res: Dict[str, object] = {}
    cols = ["pc_key", "ref_day", "wk", "days", "label", "any_excluded", "weight", "part"] + [f"t{i}" for i in range(8)]
    for b in ("train", "validation"):
        mine = rows[rows["block"] == b].reset_index(drop=True)[cols]
        ref = RW.load_rows(GAP, b)[cols]
        same = len(mine) == len(ref) and all((mine[c].to_numpy() == ref[c].to_numpy()).all() if c != "weight" else np.allclose(mine[c].to_numpy(float), ref[c].to_numpy(float), rtol=0, atol=0) for c in cols)
        res[b] = {"rows_here": int(len(mine)), "rows_stored": int(len(ref)), "identical": bool(same)}
    sc = pd.read_csv(RW.gap_dir(GAP) / "saturday_counts.csv")
    sc = sc[sc["block"] != "test"].reset_index(drop=True)
    res["saturday_counts_identical"] = bool(all((stats[c].to_numpy() == sc[c].to_numpy()).all() for c in ("eligible_pcs", "cases", "dropped_excluded_only")))
    res["seconds"] = time.time() - t0
    p.write_text(json.dumps(res, indent=1))
    log(f"Windows rows reproduced: {res}")
    return res


def run(log=S.log):
    S.check_disk("rows")
    c = check_windows(log)
    assert c["train"]["identical"] and c["validation"]["identical"], c
    return build(log)
