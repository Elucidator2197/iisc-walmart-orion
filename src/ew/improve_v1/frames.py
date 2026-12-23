"""Frames for improve_v1 experiments that need inputs BASE does not have: another input window (14, 28 days), more training weeks, more healthy rows, all PC-weeks, a 14-day label. The builders are the frame_v3b ones
(ew.frame_v3b.rows / features / static); only the window (ST.SPAN), the first week, the healthy-per-case ratio and the label horizon are patched for the duration of a build and restored afterwards.
Rows follow the frame rule: every case, and per (Saturday, days with readings) the matched healthy PCs first by the salted hash (so a larger ratio is a superset of a smaller one). Inputs are the BASE columns
(kept columns of frame_v3b, A4), so a variant differs from BASE only where it says so. Nothing dated after 6 Sep is read.
Files: results/improve_v1/frames/<name>/{rows.parquet, eligible.parquet, inputs.parquet (float32, BASE column order)}."""

from __future__ import annotations

import contextlib
import copy
import time
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.direct import data as DT
from ew.frame_v3b import build as BU
from ew.frame_v3b import features as FE
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.improve_v1 import settings as S

A4 = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]


def fdir(name: str):
    return S.sub("frames", name)


@contextlib.contextmanager
def patched(span: int = 43, **over):
    """Patch the frame_v3b window and `frame_variant` entries (first_week, last_week, healthy_per_case, horizon_days, blocks) for a build and restore them."""
    fv = ST.fv()
    saved = {k: copy.deepcopy(fv[k]) for k in over}
    old_span = ST.SPAN
    ST.SPAN = int(span)
    for k, v in over.items():
        fv[k] = v
    try:
        yield
    finally:
        ST.SPAN = old_span
        for k, v in saved.items():
            fv[k] = v


def build_rows(name: str, span: int, first_week: int, last_week: int, healthy_train: int = 20, horizon: int = 7, log=S.log) -> pd.DataFrame:
    """Eligible PC-Saturdays (at least 7 days with readings in the `span`-day window ending the day before) of W<first_week>..W<last_week>, labels over `horizon` days, and the sampled rows."""
    d = fdir(name)
    if (d / "rows.parquet").exists():
        return pd.read_parquet(d / "rows.parquet")
    S.check_disk(f"rows {name}")
    t0 = time.time()
    blocks = {"train": [first_week, 31], "validation": [32, 36], "test": [37, 41]}
    hp = {"train": healthy_train, "validation": ST.fv()["healthy_per_case"]["validation"], "test": ST.fv()["healthy_per_case"]["test"]}
    with patched(span, first_week=first_week, last_week=last_week, blocks=blocks, healthy_per_case=hp, horizon_days=horizon):
        con = BU.connect()
        el, stats = RW.eligible_all(1, con, log=lambda m: None)
        rows = RW.sample_rows(el, log=lambda m: None)
        con.close()
    el.to_parquet(d / "eligible.parquet", index=False, compression="zstd")
    rows.to_parquet(d / "rows.parquet", index=False, compression="zstd")
    stats.to_csv(d / "saturday_counts.csv", index=False)
    log(f"rows {name}: span {span}, W{first_week}-W{last_week}, healthy/case {healthy_train}, horizon {horizon}: {len(rows):,} rows ({int((rows['label'] == 1).sum()):,} cases), eligible {len(el):,}; {time.time() - t0:.0f} s")
    return rows


def build_inputs(name: str, rows: pd.DataFrame, span: int, log=S.log, all_columns: bool = False) -> pd.DataFrame:
    """The A4 inputs (BASE column order, float32) of `rows` with the reading summaries over a `span`-day window; all_columns: every column the builders make (before the input rules), file inputs_all.parquet."""
    d = fdir(name)
    p = d / ("inputs_all.parquet" if all_columns else "inputs.parquet")
    if p.exists():
        return pd.read_parquet(p)
    S.check_disk(f"inputs {name}")
    t0 = time.time()
    cols = DT.kept_columns(1, A4)
    rows = rows.reset_index(drop=True)
    if not (d / "rows.parquet").exists():
        rows.to_parquet(d / "rows.parquet", index=False, compression="zstd")
    with patched(span, first_week=int(rows["wk"].min())):
        con = BU.connect()
        scols = BU.source_columns()
        caps = BU.top_process_caps(con)["caps"]
        P = ST.load_population()
        L = SC.long_tickets(P, SC.open_forever(P))
        b = FE.Builder(con, scols, caps, ST.frame_dir(), 1)
        out = b.build(rows, ("CORE", "EVENTS", "NEW"), variants=("raw",), log=lambda m: None)["raw"]
        chg = SC.change_counts(rows, 1, con)
        parts = [out["CORE"], out["EVENTS"], pd.concat([out["NEW"], chg], axis=1), SC.presence(rows, 1, con), SC.profile(con, rows, 1), SC.history(rows, L)]
        con.close()
    X = pd.concat(parts, axis=1)
    X = (X if all_columns else X.reindex(columns=cols)).astype(np.float32)
    X.to_parquet(p, index=False, compression="zstd")
    log(f"inputs {name}: {len(X):,} rows x {X.shape[1]} columns in {time.time() - t0:.0f} s")
    return X


def frame(name: str) -> pd.DataFrame:
    """rows + inputs of a saved frame (one DataFrame, rows first)."""
    d = fdir(name)
    r = pd.read_parquet(d / "rows.parquet")
    X = pd.read_parquet(d / "inputs.parquet")
    return pd.concat([r.reset_index(drop=True), X.reset_index(drop=True)], axis=1)


def new_rows_only(name: str, rows: pd.DataFrame, have: pd.DataFrame) -> pd.DataFrame:
    """Rows of `rows` whose (pc_key, ref_day) are not in `have`."""
    k = set(zip(have["pc_key"], pd.to_datetime(have["ref_day"])))
    m = [(a, pd.Timestamp(b)) not in k for a, b in zip(rows["pc_key"], rows["ref_day"])]
    return rows[np.array(m)].reset_index(drop=True)
