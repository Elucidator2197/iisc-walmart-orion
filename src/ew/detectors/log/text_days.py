"""Raw-text days per PC (AG6 decision 3): on which days does a PC have message text in the three pulls not selected by tickets?

Scans the raw system_events_daily_log files of option_a, backfill_extra and oct_extend once (rows with a real message, dated on or
before the frame cut-off), turns computer names into salted PC keys at once and saves (pc_key, day, rows) to
data/features/log_events/text_days.parquet. restricted_checks() then counts, for every row of the frame, the days of its 43-day window
with text, and writes results/eda/log_text_restricted_checks.csv: inside the restricted population (PCs with text from those pulls),
the mean share of the window days with text by label and week. If the label difference is over `detectors.availability.max_gap`
in any week, the same minimum number of text days is required for both labels (values tried: `min_text_days_tries`) and the check is
repeated; if none passes, passed is False and the caller stops. Settings: the `detectors` and `l0` blocks of log_detectors.yaml.
"""

from __future__ import annotations

import glob
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.detectors.log import l0 as L0


def build_text_days(force: bool = False, log=print) -> pd.DataFrame:
    """(pc_key, day [days since 1970], rows) for the unselected pulls; cached."""
    p = paths.get_log_text_days_path()
    if p.is_file() and not force:
        return pd.read_parquet(p)
    from ew.data.build_store import connect
    cfg = config.load_contest_config("log_detectors")
    l0 = cfg["l0"]
    pulls = l0["unselected_text_pulls"]
    cutoff = l0["frame_cutoff_day"]
    tcfg = l0["raw_tables"]["system_events_daily_log"]["columns"]
    raw = paths.get_raw_dir() / "orion" / "system_events_daily_log"
    files = sorted(f for pull in pulls for f in glob.glob(str(raw / "*" / f"{pull}.jsonl.gz")))
    spec = f"'{tcfg['name']}': 'VARCHAR', '{tcfg['day']}': 'VARCHAR', '{tcfg['message']}': 'VARCHAR'"
    con = connect(None, memory="6GB")
    df = con.execute(f"""
        SELECT lower(trim({tcfg['name']})) AS n, substr({tcfg['day']}, 1, 10) AS d, count(*) AS rows
        FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true)
        WHERE {tcfg['name']} IS NOT NULL AND trim({tcfg['name']}) != '' AND {tcfg['message']} IS NOT NULL
          AND trim({tcfg['message']}) != '' AND trim({tcfg['message']}) != '[no results]' AND substr({tcfg['day']}, 1, 10) <= '{cutoff}'
        GROUP BY 1, 2""").df()
    con.close()
    reg = L0.registry_groups()
    m = L0.names_to_pc_keys(df["n"].unique().tolist(), reg)
    df["pc_key"] = df["n"].map(m)
    out = df.drop(columns="n").groupby(["pc_key", "d"], as_index=False)["rows"].sum()
    out["day"] = (pd.to_datetime(out.pop("d")) - pd.Timestamp("1970-01-01")).dt.days.astype(int)
    out = out[["pc_key", "day", "rows"]]
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    out.to_parquet(tmp, index=False)
    tmp.replace(p)
    log(f"text days: {out['pc_key'].nunique()} PCs, {len(out)} PC-days")
    return out


def window_text_days(frame: pd.DataFrame, text: pd.DataFrame, span: int) -> np.ndarray:
    """Number of days with text in [end_day - span, end_day] for every row of `frame` (0 for a PC with no text)."""
    days = {pc: np.sort(g["day"].to_numpy()) for pc, g in text.groupby("pc_key")}
    out = np.zeros(len(frame), dtype=int)
    end = frame["end_day"].to_numpy(int)
    for i, pc in enumerate(frame["pc_key"].to_numpy()):
        d = days.get(pc)
        if d is not None:
            out[i] = int(np.searchsorted(d, end[i], side="right") - np.searchsorted(d, end[i] - span, side="left"))
    return out


def restricted_checks(frame: pd.DataFrame, text: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    """The check table; one block of rows per minimum number of text days tried (0 first). Column `passed` is per block."""
    win = int(cfg["text_window_days"])
    max_gap = float(cfg["availability"]["max_gap"])
    n_text = window_text_days(frame, text, win - 1)
    in_pop = frame["pc_key"].isin(set(text["pc_key"])).to_numpy()
    blocks: List[pd.DataFrame] = []
    for m in [0] + [int(x) for x in cfg["min_text_days_tries"]]:
        sel = in_pop & (n_text >= m)
        d = pd.DataFrame({"week": frame["week"].to_numpy()[sel], "label": frame["label"].to_numpy()[sel], "share": n_text[sel] / win})
        g = d.groupby(["week", "label"]).agg(rows=("share", "size"), mean_share_of_window_days_with_text=("share", "mean")).reset_index()
        w = g.pivot(index="week", columns="label", values="mean_share_of_window_days_with_text")
        gap = (w.get(1) - w.get(0)) if 1 in w and 0 in w else pd.Series(dtype=float)
        g["gap_1_minus_0"] = g["week"].map(gap)
        g["min_text_days"] = m
        g["max_gap_allowed"] = max_gap
        g["exceeds"] = g["gap_1_minus_0"].abs() > max_gap
        g["passed"] = not bool(g["exceeds"].any())
        blocks.append(g)
        if g["passed"].iloc[0]:
            break
    return pd.concat(blocks, ignore_index=True)


def run(frame: Optional[pd.DataFrame] = None, log=print) -> pd.DataFrame:
    cfg = config.load_contest_config("log_detectors")["detectors"]
    if frame is None:
        from ew.cases import frame as FR, provider as P
        frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "week", "label", "end_day"])
    text = build_text_days(log=log)
    out = restricted_checks(frame, text, cfg)
    p = paths.get_log_text_restricted_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(p)
    last = out[out["min_text_days"] == out["min_text_days"].max()]
    log(f"restricted check: tried min_text_days {sorted(out['min_text_days'].unique())}; passed={bool(last['passed'].iloc[0])}")
    return out
