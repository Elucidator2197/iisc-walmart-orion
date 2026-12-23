"""Step 0(a) of direct_daily_v1: the Wi-Fi inputs as an exception to the 90%-empty rule, and the profile flag "has a wireless reading in the window", for the weekly rows of frame_v3b.

The 30 Wi-Fi inputs (6 readings of the table `wireless_rows_daily` x 5 summaries) are rebuilt for the train and validation rows with the frame builder (a PC with no wireless day in the 43 days has all of
them missing, also the number of days). The other input rules stay: a column that is constant, or an exact copy of an earlier column, is dropped; the 90%-empty rule is not applied to these columns.
The flag pf_has_wireless_reading is 1 when the window holds at least one wireless day, else 0 (known on the alert day). Files: results/direct_daily_v1/weekly_extra/inputs_<block>_raw_<WIFI|PROFILEW>.parquet,
kept.json. Nothing dated after 6 Sep 2026 is read.
    PYTHONPATH=src .venv/bin/python -m ew.direct_daily.weekly_extra
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from ew.direct import data as DT
from ew.frame_v3b import build as BD
from ew.frame_v3b import features as FE
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST


def build(gap: int = 1, log=ST.log) -> dict:
    con = BD.connect()
    cols = BD.source_columns()
    caps = BD.top_process_caps(con)["caps"]
    rows = pd.concat([RW.load_rows(gap, "train"), RW.load_rows(gap, "validation")], ignore_index=True)
    b = FE.Builder(con, cols, caps, ST.frame_dir(), gap)
    b.specs = {"wifi": b.specs["wifi"]}
    out = b.build(rows, ("NEW",), variants=("raw",), log=lambda *_: None)["raw"]["NEW"]
    names = list(out.columns)
    tr = (rows["block"] == "train").to_numpy()
    kept, drop = [], {}
    seen = {}
    for c in names:
        x = out[c]
        if x.dropna().nunique() <= 1:
            drop[c] = "constant (or no value at all)"
            continue
        h = hashlib.md5(pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()).hexdigest()
        if h in seen:
            drop[c] = f"exact copy of {seen[h]}"
            continue
        seen[h] = c
        kept.append(c)
    flag = out["nw_wifi__wl_rows_ndays"].notna().astype(np.float32).rename("pf_has_wireless_reading")
    d = DT.extra_dir()
    d.mkdir(parents=True, exist_ok=True)
    for b_, m in (("train", tr), ("validation", ~tr)):
        x = out.loc[m, kept].reset_index(drop=True).astype(np.float32)
        x.insert(0, "row", np.arange(len(x)))
        x.to_parquet(d / f"inputs_{b_}_raw_WIFI.parquet", index=False, compression="zstd")
        f = flag[m].reset_index(drop=True).to_frame()
        f.insert(0, "row", np.arange(len(f)))
        f.to_parquet(d / f"inputs_{b_}_raw_PROFILEW.parquet", index=False, compression="zstd")
    rec = {"WIFI": kept, "PROFILEW": ["pf_has_wireless_reading"]}
    (d / "kept.json").write_text(json.dumps(rec, indent=1))
    va = ~tr
    info = {"wifi_inputs_built": len(names), "kept": len(kept), "dropped": drop, "share_empty_train": float(out.loc[tr, "nw_wifi__wl_rows_mean"].isna().mean()),
            "share_empty_validation": float(out.loc[va, "nw_wifi__wl_rows_mean"].isna().mean()), "flag_share_train": float(flag[tr].mean()), "flag_share_validation": float(flag[va].mean()),
            "rows_train": int(tr.sum()), "rows_validation": int(va.sum())}
    (d / "info.json").write_text(json.dumps(info, indent=1))
    log(f"weekly extra: {info}")
    return info


if __name__ == "__main__":
    build()
