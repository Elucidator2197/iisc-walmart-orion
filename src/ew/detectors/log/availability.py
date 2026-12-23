"""Leak check on log availability (AG6 decision 2): does having log data depend on the label?

For every row of the frame, two flags: counts (the PC has a row of the whole-fleet event table in the 7 days up to the window end;
the source of the count-based log detectors) and text (the PC has raw message text, from the pulls not selected by tickets, dated on
or before the window end; the source of the sequence detectors). The share of rows with each flag is counted by week and label
and written to results/eda/log_availability_by_label.csv. If the share differs between label 1 and label 0 by more than
`detectors.availability_max_gap` (2 points) in any week, the table is marked and the no-log flag must not be used until the gap is
understood (docs/OPEN_QUESTIONS.md). Settings: the
`detectors` block of configs/contests/log_detectors.yaml.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.detectors.log import counts as CT
from ew.detectors.log import l0 as L0


def text_first_day(table: str = "system_events_daily_log") -> pd.Series:
    """First day with raw text per PC, over the pulls not selected by tickets (from the saved L0 scan; no name is read)."""
    cfg = config.load_contest_config("log_detectors")
    unsel = cfg["l0"]["unselected_text_pulls"]
    df = pd.read_parquet(paths.get_build_log_dir() / L0.CSV_DIR_NAME / f"l0_raw_{table}.parquet")
    df = df[df["pull"].isin(unsel) & (df["text_rows"] > 0)]
    return df.groupby("pc_key")["d0"].min().map(pd.Timestamp)


def row_flags(frame: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    """has_counts and has_text for every row of `frame` (needs pc_key, end_day)."""
    chunk = int(cfg["availability"]["chunk_rows"])
    has = np.zeros(len(frame), bool)
    for i in range(0, len(frame), chunk):
        _, h = CT.count_matrix(frame.iloc[i:i + chunk].reset_index(drop=True), cfg)
        has[i:i + chunk] = h
    first = frame["pc_key"].map(text_first_day())
    end = pd.to_datetime(frame["end_day"].astype(int), unit="D")
    return pd.DataFrame({"has_counts": has, "has_text": (first.notna() & (first <= end)).to_numpy()}, index=frame.index)


def by_label_and_week(frame: pd.DataFrame, flags: pd.DataFrame, max_gap: float) -> pd.DataFrame:
    """One row per week and label: rows, share with counts, share with text; the gap between the labels per week is on both rows."""
    d = pd.concat([frame[["week", "label"]].reset_index(drop=True), flags.reset_index(drop=True)], axis=1)
    g = d.groupby(["week", "label"]).agg(rows=("label", "size"), share_counts=("has_counts", "mean"), share_text=("has_text", "mean")).reset_index()
    wide = g.pivot(index="week", columns="label", values=["share_counts", "share_text"])
    gap = pd.DataFrame({"week": wide.index,
                        "gap_counts": (wide[("share_counts", 1)] - wide[("share_counts", 0)]).to_numpy(),
                        "gap_text": (wide[("share_text", 1)] - wide[("share_text", 0)]).to_numpy()})
    out = g.merge(gap, on="week", how="left")
    out["max_gap_allowed"] = max_gap
    out["exceeds"] = (out["gap_counts"].abs() > max_gap) | (out["gap_text"].abs() > max_gap)
    return out


def run(frame: pd.DataFrame = None, log=print) -> pd.DataFrame:
    """Compute and save the table for the full frame (or the frame given)."""
    cfg = config.load_contest_config("log_detectors")["detectors"]
    if frame is None:
        from ew.cases import frame as FR, provider as P
        frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "week", "label", "end_day"])
    flags = row_flags(frame, cfg)
    out = by_label_and_week(frame, flags, float(cfg["availability"]["max_gap"]))
    p = paths.get_log_availability_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(p)
    log(f"availability table: {len(out)} rows; weeks over the limit: {sorted(out.loc[out['exceeds'], 'week'].unique())}")
    return out


def pull_diagnosis(frame: pd.DataFrame, table: str = "system_events_daily_log") -> pd.DataFrame:
    """Per raw-text pull: PCs with text, how many are in the frame, and the share of those that are case PCs (a PC with a label-1 row).
    The share is compared with the share of case PCs among all frame PCs (row `frame`). Counts only; saved by the caller."""
    case_pcs, all_pcs = set(frame.loc[frame["label"] == 1, "pc_key"]), set(frame["pc_key"])
    raw = pd.read_parquet(paths.get_build_log_dir() / L0.CSV_DIR_NAME / f"l0_raw_{table}.parquet")
    raw = raw[raw["text_rows"] > 0]
    unsel = set(config.load_contest_config("log_detectors")["l0"]["unselected_text_pulls"])
    rows = [{"pull": "frame", "selected_by_tickets": "", "text_pcs": len(all_pcs), "text_pcs_in_frame": len(all_pcs),
             "case_pc_share": len(case_pcs) / max(1, len(all_pcs))}]
    for pull, g in raw.groupby("pull"):
        s = set(g["pc_key"]) & all_pcs
        rows.append({"pull": pull, "selected_by_tickets": pull not in unsel, "text_pcs": int(g["pc_key"].nunique()),
                     "text_pcs_in_frame": len(s), "case_pc_share": len(s & case_pcs) / max(1, len(s))})
    u = set(raw.loc[raw["pull"].isin(unsel), "pc_key"]) & all_pcs
    rows.append({"pull": "all unselected pulls", "selected_by_tickets": False, "text_pcs": int(raw.loc[raw["pull"].isin(unsel), "pc_key"].nunique()),
                 "text_pcs_in_frame": len(u), "case_pc_share": len(u & case_pcs) / max(1, len(u))})
    return pd.DataFrame(rows)


def matched_by_coverage(frame: pd.DataFrame, flags: pd.DataFrame, max_gap: float) -> pd.DataFrame:
    """Event-ID count availability by label and week, matched on telemetry coverage (AG6 decision 4).

    Within each week, rows are grouped by coverage (days with readings in the window). Case rows set the weights: the matched gap is the
    case-weighted mean over coverage groups that have both labels of (share of label-1 rows with counts - share of label-0 rows with
    counts). `rows_matched_cases` / `rows_cases` shows how many case rows had a comparable group. Weeks without any count data (before
    W13) give a gap of 0 on both labels.
    """
    d = pd.DataFrame({"week": frame["week"].to_numpy(), "label": frame["label"].to_numpy(), "coverage": frame["coverage"].to_numpy(),
                      "has": flags["has_counts"].to_numpy()})
    out = []
    for week, g in d.groupby("week"):
        s = g.groupby(["coverage", "label"])["has"].agg(["mean", "size"]).unstack("label")
        both = s.dropna(subset=[("mean", 0), ("mean", 1)]) if ("mean", 0) in s and ("mean", 1) in s else s.iloc[0:0]
        n1 = both[("size", 1)]
        gap = float(((both[("mean", 1)] - both[("mean", 0)]) * n1).sum() / n1.sum()) if len(both) and n1.sum() else float("nan")
        out.append({"week": week, "rows_cases": int((g["label"] == 1).sum()), "rows_matched_cases": int(n1.sum()) if len(both) else 0,
                    "share_counts_cases": float(g.loc[g["label"] == 1, "has"].mean()), "share_counts_healthy": float(g.loc[g["label"] == 0, "has"].mean()),
                    "gap_unmatched": float(g.loc[g["label"] == 1, "has"].mean() - g.loc[g["label"] == 0, "has"].mean()),
                    "gap_matched": gap, "max_gap_allowed": max_gap})
    t = pd.DataFrame(out)
    t["exceeds"] = t["gap_matched"].abs() > max_gap
    return t


def run_matched(frame: pd.DataFrame = None, log=print) -> pd.DataFrame:
    """Flags (cached), the matched table, saved to results/eda/log_counts_matched.csv."""
    cfg = config.load_contest_config("log_detectors")["detectors"]
    if frame is None:
        from ew.cases import frame as FR, provider as P
        frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "week", "label", "end_day", "coverage"])
    fp = paths.get_log_flags_path()
    if fp.is_file():
        flags = pd.read_parquet(fp)
    else:
        flags = row_flags(frame, cfg)
        fp.parent.mkdir(parents=True, exist_ok=True)
        flags.reset_index(drop=True).to_parquet(fp, index=False)
    out = matched_by_coverage(frame, flags.reset_index(drop=True), float(cfg["availability"]["max_gap"]))
    p = paths.get_log_counts_matched_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(p)
    log(f"matched table: {len(out)} weeks; over the limit: {sorted(out.loc[out['exceeds'], 'week'])}")
    return out


# ------------------------------------------------------------------------------------------------------------------------------ d3_events (STEP 3C, check 10d)
def events_flags(frame: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    """has_events (the PC has a row of the d3_events table in the 7 days up to the window end) and has_counts (a row of the event-ID table) for every row of `frame`
    (needs pc_key, end_day). The second column is the one the log detectors use to decide which rows are scored, so it is the same as in the AG6 table."""
    chunk = int(cfg["availability"]["chunk_rows"])
    extra = CT.extra_source_for(cfg)
    ev, ct = np.zeros(len(frame), bool), np.zeros(len(frame), bool)
    for i in range(0, len(frame), chunk):
        part = frame.iloc[i:i + chunk].reset_index(drop=True)
        _, ct[i:i + chunk] = CT._read_source(part, cfg, CT.source_for(cfg))
        _, ev[i:i + chunk] = CT._read_source(part, cfg, extra)
    return pd.DataFrame({"has_counts": ct, "has_events": ev}, index=frame.index)


def events_by_label_and_week(frame: pd.DataFrame, flags: pd.DataFrame, max_gap: float) -> pd.DataFrame:
    """One row per week and label: rows, share with d3_events rows, share with event-ID rows; the gap between the labels per week on both rows (as `by_label_and_week`)."""
    d = pd.concat([frame[["week", "label"]].reset_index(drop=True), flags.reset_index(drop=True)], axis=1)
    g = d.groupby(["week", "label"]).agg(rows=("label", "size"), share_events=("has_events", "mean"), share_counts=("has_counts", "mean")).reset_index()
    wide = g.pivot(index="week", columns="label", values=["share_events", "share_counts"])
    gap = pd.DataFrame({"week": wide.index, "gap_events": (wide[("share_events", 1)] - wide[("share_events", 0)]).to_numpy(),
                        "gap_counts": (wide[("share_counts", 1)] - wide[("share_counts", 0)]).to_numpy()})
    out = g.merge(gap, on="week", how="left")
    out["max_gap_allowed"] = max_gap
    out["exceeds"] = out["gap_events"].abs() > max_gap
    return out


def run_events(frame: pd.DataFrame = None, log=print) -> Dict[str, pd.DataFrame]:
    """Writes results/eda/d3_events_availability_by_label.csv and, matched on telemetry coverage (as AG6 decision 4), results/eda/d3_events_counts_matched.csv."""
    cfg = config.load_contest_config("log_detectors")["detectors"]
    if frame is None:
        from ew.cases import frame as FR, provider as P
        frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "week", "label", "end_day", "coverage"])
    flags = events_flags(frame, cfg)
    max_gap = float(cfg["availability"]["max_gap"])
    raw = events_by_label_and_week(frame, flags, max_gap)
    matched = matched_by_coverage(frame, flags.rename(columns={"has_counts": "_ids", "has_events": "has_counts"}).reset_index(drop=True), max_gap)
    eda = paths.get_log_availability_path().parent
    for name, t in (("d3_events_availability_by_label.csv", raw), ("d3_events_counts_matched.csv", matched)):
        p = eda / name
        tmp = p.with_name(p.name + ".tmp")
        t.to_csv(tmp, index=False)
        tmp.replace(p)
    log(f"d3_events: weeks over the limit unmatched {sorted(raw.loc[raw['exceeds'], 'week'].unique())}; matched {sorted(matched.loc[matched['exceeds'], 'week'])}")
    return {"by_label": raw, "matched": matched}
