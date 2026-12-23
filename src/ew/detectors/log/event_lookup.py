"""The event-ID lookup (STEP 3B item 3): what each event ID of the whole-fleet event table (d3_system_events) means, built once from the raw message files.

data/_build/event_id_lookup.csv has one row per `evid_<id>` column of d3_system_events (25 IDs): its source (the provider that writes it), level, a short meaning taken from the most
common message template, and the meaning group the ID belongs to (storage errors, unclean reboots, driver failures, update failures, hardware errors, ...). It is built by build()
from the raw files of data/raw/orion/system_events_daily_log and is never rebuilt over an existing file (build() refuses; move the file away first).

What is read: the pulls NOT selected by tickets (`event_lookup.primary_pulls`), days on or before the frame cut-off. An ID that has no message there takes its rows from the text pulls
selected by tickets (`fallback_pulls`; the file records this in `basis`); an ID with no message text anywhere takes its level from the aggregate pull (`aggregate_pulls`, which has no
source or text) and has no meaning. Rows are grouped by (event ID, source, level, template) inside the query and only those counts leave it: the first line of the message with GUIDs,
device paths, hex codes and numbers masked (the Drain masks of the log contest YAML) and the computer name of the row replaced by <host>; a template counts only if at least
`min_pcs` PCs wrote it. No PC name, user or per-PC text is written; the file holds the most common template of the fleet, nothing per PC.

Coverage: the raw pulls do not hold every event of an ID that the store column counts (a pull may leave out a level or a provider). `raw_over_store` is the ratio of the raw rows of the
ID to the store's count of the same ID on the same PC-days (W35 to W37, option_a for the unselected pulls; the pull the ID was taken from otherwise; a ratio above 1 is repeated rows in
a pull). A ratio well below 1 means the template names only part of what the column counts; such an ID is left out of every group (docs/build_log/EVENT_LOOKUP.md).

The groups are an input to the count-based log detectors: group_matrix() adds one column per group, the sum of the 7-day counts of the IDs in the group, computed from the
counts and this one lookup for every PC. It never reads message text of any PC (tests/unit/test_event_lookup.py). readable() prints a column name or an event ID as words
for alert reasons (ew.explain.reasons). Settings: the `l0.event_lookup` block of configs/contests/log_detectors.yaml.
"""

from __future__ import annotations

import glob
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.core import config, paths

EVID = re.compile(r"evid_(\d+)")
PLACEHOLDERS = {"<NUM>": "#", "<HEX>": "#", "<GUID>": "id", "<DEVPATH>": "path", "<host>": "PC"}
COLUMNS = ["event_id", "column", "source", "level", "meaning", "group", "group_note", "rows", "pcs", "share_source", "share_level", "n_sources", "template", "template_share", "raw_over_store", "basis"]
OTHER_GROUP = "other"


def lookup_path() -> Path:
    return paths.get_build_dir() / "event_id_lookup.csv"


def settings() -> Dict[str, Any]:
    return config.load_contest_config("log_detectors")["l0"]["event_lookup"]


def system_event_ids() -> List[int]:
    """The event IDs that have a column evid_<id> in d3_system_events (in file order)."""
    from ew.detectors.log import counts as CT
    cfg = config.load_contest_config("log_detectors")["detectors"]
    src = CT.source_for({**cfg, "group": "windows"})
    return [int(m.group(1)) for c in CT.columns_of(src) if (m := re.fullmatch(r"evid_(\d+)", c))]


# ----------------------------------------------------------------------------------------------------------------------------- the short meaning
def short_meaning(template: str, max_chars: int = 110) -> str:
    """One readable phrase from a masked template: its first sentence (and the next clause when the first is short), cut after a masked value that is followed by ': ',
    a trailing ': <one to three words>' dropped, placeholders written as words, at most max_chars."""
    s = re.sub(r"\s+", " ", str(template)).strip().lstrip(": ").strip()
    s = re.split(r"(?<=>): ", s)[0]
    parts = [p.strip() for p in re.split(r"(?<=[a-z\)>'])\.(?:\s+|$)", s) if p.strip()]
    s = parts[0] if parts else s
    if len(s) < 45 and len(parts) > 1:
        s = s + ". " + parts[1]
    for k, v in PLACEHOLDERS.items():
        s = s.replace(k, v)
    tail = re.match(r"^(.{25,}?):\s*(\S+(?:\s+\S+){0,2})$", s)
    if tail:
        s = tail.group(1)
    s = re.sub(r"\.\s+\w+$", "", s)                      # a last "sentence" that is one bare label ("... failed to load. Device")
    s = s.strip(" .:;,")
    if len(s) > max_chars:
        s = s[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."
    return s


# ----------------------------------------------------------------------------------------------------------------------------- building
def _mask_sql(masks: Sequence[Mapping[str, str]]) -> str:
    """SQL text of the template: first line of the message, the computer name replaced, then every mask of the Drain setting applied in order."""
    e = "split_part(replace(message, chr(13), ''), chr(10), 1)"
    host = "coalesce(nullif(trim(split_part(computer_name, '.', 1)), ''), '#no-host#')"
    e = f"regexp_replace({e}, '(?i)' || regexp_escape({host}), '<host>', 'g')"
    for m in masks:
        e = f"regexp_replace({e}, '{m['regex'].replace(chr(39), chr(39) * 2)}', '<{m['mask']}>', 'g')"
    return f"left({e}, 300)"


def _files(raw: Path, pulls: Sequence[str]) -> List[str]:
    return sorted(f for p in pulls for f in glob.glob(str(raw / "*" / f"{p}.jsonl.gz")))


def _read_templates(files: List[str], ids: Sequence[int], cutoff: str, masks, con) -> pd.DataFrame:
    """(event_id, source, level, template, rows, pcs) grouped inside the query; only these counts come back."""
    if not files:
        return pd.DataFrame(columns=["event_id", "source", "level", "template", "rows", "pcs"])
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in ("computer_name", "load_date", "level", "source", "event_id", "message"))
    return con.execute(f"""
        SELECT TRY_CAST(event_id AS INTEGER) AS event_id, source, level, {_mask_sql(masks)} AS template, count(*) AS rows,
               approx_count_distinct(lower(trim(computer_name))) AS pcs
        FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true)
        WHERE substr(load_date, 1, 10) <= '{cutoff}' AND TRY_CAST(event_id AS INTEGER) IN ({','.join(str(i) for i in ids)})
          AND message IS NOT NULL AND trim(message) != '' AND trim(message) != '[no results]'
        GROUP BY ALL""").df()


def _read_aggregate(files: List[str], ids: Sequence[int], con) -> pd.DataFrame:
    if not files:
        return pd.DataFrame(columns=["event_id", "level", "rows"])
    spec = ", ".join(f"'{c}': '{t}'" for c, t in (("level", "VARCHAR"), ("event_id", "VARCHAR"), ("n", "BIGINT")))
    return con.execute(f"""
        SELECT TRY_CAST(event_id AS INTEGER) AS event_id, level, sum(n) AS rows
        FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true)
        WHERE TRY_CAST(event_id AS INTEGER) IN ({','.join(str(i) for i in ids)}) GROUP BY ALL""").df()


def _one_id(eid: int, t: pd.DataFrame, min_pcs: int) -> Optional[Dict[str, Any]]:
    """The row of one event ID from its (source, level, template) counts: top source, top level, most common template written by at least min_pcs PCs."""
    if t.empty:
        return None
    total = float(t["rows"].sum())
    by_src = t.groupby("source")["rows"].sum().sort_values(ascending=False, kind="mergesort")
    by_lvl = t.groupby("level")["rows"].sum().sort_values(ascending=False, kind="mergesort")
    pool = t[t["pcs"] >= min_pcs]
    pool = pool if len(pool) else t
    best = pool.sort_values(["rows", "template"], ascending=[False, True], kind="mergesort").iloc[0]
    thin = "" if len(t[t["pcs"] >= min_pcs]) else f" (template written by fewer than {min_pcs} PCs)"
    return {"event_id": eid, "basis_note": thin, "source": by_src.index[0], "level": by_lvl.index[0], "rows": int(total), "pcs": int(best["pcs"]),
            "share_source": float(by_src.iloc[0] / total), "share_level": float(by_lvl.iloc[0] / total), "n_sources": int(len(by_src)),
            "template": str(best["template"]), "template_share": float(best["rows"] / total)}


def coverage(ids: Sequence[int], bases: Mapping[int, str], raw_dir: Optional[Path] = None, weeks: Sequence[str] = ("2026-W35", "2026-W36", "2026-W37"), con=None) -> Dict[int, float]:
    """raw rows / store count of each event ID on the PC-days that appear in the raw pull it was taken from (`bases`: id -> 'unselected text pulls' or another basis).
    Only two numbers per ID leave this function; the PC names are mapped to salted keys inside it and not kept."""
    from ew.data.build_store import connect
    from ew.detectors.log import l0
    cfg = config.load_contest_config("log_detectors")
    el = cfg["l0"]["event_lookup"]
    raw = (raw_dir or paths.get_raw_dir() / "orion") / "system_events_daily_log"
    own = con is None
    con = con or connect(None, memory="5GB")
    store = sorted(str(f) for w in weeks for f in (paths.get_fleet_store() / "extra" / "d3_system_events__system_events_daily").glob(f"{w}.parquet"))
    out: Dict[int, float] = {}
    reg = None
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in ("computer_name", "load_date", "event_id"))
    for tag, pulls in (("unselected", ["option_a"]), ("ticket-selected", list(el["fallback_pulls"]))):
        want = [i for i in ids if str(bases.get(i, "")).startswith(tag)]
        files = sorted(f for p in pulls for w in weeks for f in glob.glob(str(raw / w / f"{p}.jsonl.gz")))
        if not want or not files or not store:
            continue
        df = con.execute(f"""
            SELECT lower(trim(computer_name)) AS name, substr(load_date, 1, 10) AS d, TRY_CAST(event_id AS INTEGER) AS eid, count(*) AS n
            FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true)
            WHERE TRY_CAST(event_id AS INTEGER) IN ({','.join(str(i) for i in want)}) GROUP BY ALL""").df()
        if df.empty:
            continue
        reg = l0.registry_groups() if reg is None else reg
        keys = l0.names_to_pc_keys(df["name"].unique().tolist(), reg)
        df["pc_key"] = df["name"].map(keys)
        df = df[df["pc_key"].isin(set(reg["pc_key"]))]
        days = df[["pc_key", "d"]].drop_duplicates()
        con.register("PD", days)
        sums = ", ".join(f"sum(evid_{i}) AS e{i}" for i in want)
        st = con.execute(f"""SELECT {sums} FROM (SELECT pc_key, CAST(CAST(date AS DATE) AS VARCHAR) AS d, * EXCLUDE (pc_key, date) FROM read_parquet({store}, union_by_name=true)) s
                             JOIN PD USING (pc_key, d)""").df()
        for i in want:
            r = float(df.loc[df["eid"] == i, "n"].sum())
            sc = float(st[f"e{i}"].iloc[0]) if f"e{i}" in st else float("nan")
            out[i] = r / sc if sc and sc > 0 else float("nan")
    if own:
        con.close()
    return out


def assign_groups(df: pd.DataFrame, el: Mapping[str, Any]) -> Tuple[List[str], List[str]]:
    """(group, note) per row: the group of the YAML, but `other` for an ID whose raw rows account for less than `min_coverage` of the store count (its template names only part of what
    the column counts; the note says so)."""
    groups, notes = [], []
    floor = float(el.get("min_coverage", 0.0))
    for i, c in zip(df["event_id"], pd.to_numeric(df.get("raw_over_store", pd.Series([np.nan] * len(df))), errors="coerce")):
        g = group_of_id(i, el["groups"])
        if g != OTHER_GROUP and np.isfinite(c) and c < floor:
            groups.append(OTHER_GROUP)
            notes.append(f"left out of {g}: the raw rows are {c:.1%} of the store count of this ID on the same PC-days, so its template names only part of what the column counts")
        else:
            groups.append(g)
            notes.append("")
    return groups, notes


def group_of_id(eid: int, groups: Mapping[str, Sequence[int]]) -> str:
    hit = [g for g, ids in groups.items() if int(eid) in {int(i) for i in ids}]
    if len(hit) > 1:
        raise ValueError(f"event {eid} is in more than one group: {hit}")
    return hit[0] if hit else OTHER_GROUP


def build(log=print, con=None, raw_dir: Optional[Path] = None, out: Optional[Path] = None, ids: Optional[Sequence[int]] = None, cutoff: Optional[str] = None) -> Path:
    """Build data/_build/event_id_lookup.csv from the raw message files. Refuses to replace an existing file. Returns the path."""
    from ew.cases import folds as FO
    from ew.data.build_store import connect
    cfg = config.load_contest_config("log_detectors")
    l0 = cfg["l0"]
    el = l0["event_lookup"]
    out = out or lookup_path()
    if out.exists():
        raise FileExistsError(f"{out} exists: the lookup is built once; move the file away to build it again")
    ids = list(ids) if ids is not None else system_event_ids()
    cutoff = cutoff or l0["frame_cutoff_day"]
    FO.assert_day_readable(pd.Timestamp(cutoff))
    raw = (raw_dir or paths.get_raw_dir() / "orion") / "system_events_daily_log"
    masks = cfg["detectors"]["drain"]["masks"]
    own = con is None
    con = con or connect(None, memory="5GB")
    rows: Dict[int, Dict[str, Any]] = {}
    for basis, pulls in (("unselected text pulls", el["primary_pulls"]), ("ticket-selected text pulls (fallback: no message in the unselected pulls)", el["fallback_pulls"])):
        todo = [i for i in ids if i not in rows]
        if not todo:
            break
        t = _read_templates(_files(raw, pulls), todo, cutoff, masks, con)
        log(f"  {basis}: {len(t):,} (id, source, level, template) groups for {len(todo)} ids")
        for eid in todo:
            r = _one_id(eid, t[t["event_id"] == eid], int(el["min_pcs"]))
            if r:
                rows[eid] = {**r, "basis": basis + r.pop("basis_note")}
    todo = [i for i in ids if i not in rows]
    agg = _read_aggregate(_files(raw, el["aggregate_pulls"]), todo, con) if todo else pd.DataFrame(columns=["event_id", "level", "rows"])
    for eid in todo:
        a = agg[agg["event_id"] == eid].sort_values("rows", ascending=False)
        rows[eid] = {"event_id": eid, "source": "", "level": str(a["level"].iloc[0]) if len(a) else "", "rows": int(a["rows"].sum()) if len(a) else 0, "pcs": 0,
                     "share_source": np.nan, "share_level": float(a["rows"].iloc[0] / a["rows"].sum()) if len(a) else np.nan, "n_sources": 0, "template": "",
                     "template_share": np.nan, "basis": "aggregate counts only: no message text for this id in any raw file" if len(a) else "not found in any raw file"}
    df = pd.DataFrame([rows[i] for i in ids])
    cov = coverage(ids, dict(zip(df["event_id"], df["basis"])), raw_dir=raw_dir, con=con)
    df["raw_over_store"] = [cov.get(int(i), np.nan) for i in df["event_id"]]
    if own:
        con.close()
    df["column"] = [f"evid_{i}" for i in df["event_id"]]
    df["meaning"] = [short_meaning(t) if t else "no message text in the raw files" for t in df["template"]]
    df["group"], df["group_note"] = assign_groups(df, el)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    df[COLUMNS].to_csv(tmp, index=False)
    tmp.replace(out)
    log(f"wrote {out} ({len(df)} event IDs)")
    return out


def add_coverage(path: Optional[Path] = None, log=print, root: Optional[Path] = None, raw_dir: Optional[Path] = None) -> Path:
    """Add (or recompute) the `raw_over_store` column of an existing lookup (reads the raw files of W35 to W37 and the store counts; writes only the ratio per event ID). The file before is
    copied to _archive/STEP3B/ and logged in _archive/MOVES.csv first."""
    p = Path(path) if path else lookup_path()
    df = pd.read_csv(p, keep_default_na=False)
    cov = coverage([int(i) for i in df["event_id"]], dict(zip(df["event_id"], df["basis"])), raw_dir=raw_dir)
    df["raw_over_store"] = [cov.get(int(i), np.nan) for i in df["event_id"]]
    df.to_csv(p.with_name(p.name + ".new"), index=False)
    _archive_copy(p, "raw_over_store added", root, log)
    p.with_name(p.name + ".new").replace(p)
    _load.cache_clear()
    return refresh(p, log=log, root=root)


def _archive_copy(p: Path, why: str, root: Optional[Path], log) -> Path:
    """Copy the file to _archive/STEP3B/ before it is rewritten and log the copy in _archive/MOVES.csv (nothing is deleted)."""
    import csv
    import shutil
    from datetime import datetime
    root = Path(root) if root else Path(__file__).resolve().parents[4]
    dest = root / "_archive" / "STEP3B" / f"{p.stem}_before_{datetime.now():%Y%m%d_%H%M%S}{p.suffix}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dest)
    with (root / "_archive" / "MOVES.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([f"{p} (copy, then {why})", str(dest), dest.stat().st_size, datetime.now().isoformat(timespec="seconds")])
    log(f"the file before is {dest}")
    return dest


def refresh(path: Optional[Path] = None, log=print, root: Optional[Path] = None) -> Path:
    """Recompute the `meaning` and `group` columns from the stored `template` column and the groups of the YAML. Reads no raw file. The file before is copied to
    _archive/STEP3B/ first and the copy is logged in _archive/MOVES.csv (nothing is deleted)."""
    p = Path(path) if path else lookup_path()
    df = pd.read_csv(p, keep_default_na=False)
    el = settings()
    new = df.copy()
    new["meaning"] = [short_meaning(t) if str(t).strip() else "no message text in the raw files" for t in df["template"]]
    new["group"], new["group_note"] = assign_groups(df, el)
    if "group_note" in df and new[["meaning", "group", "group_note"]].equals(df[["meaning", "group", "group_note"]]):
        log("lookup unchanged")
        return p
    _archive_copy(p, "meaning and group recomputed", root, log)
    tmp = p.with_name(p.name + ".tmp")
    new[COLUMNS].to_csv(tmp, index=False)
    tmp.replace(p)
    _load.cache_clear()
    log(f"recomputed meaning and group in {p}")
    return p


# ----------------------------------------------------------------------------------------------------------------------------- reading
@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_csv(path, keep_default_na=False)


def load(path: Optional[Path] = None) -> pd.DataFrame:
    """The lookup table. A missing file is an error with the command that builds it, never an empty table."""
    p = Path(path) if path else lookup_path()
    if not p.is_file():
        raise FileNotFoundError(f"{p} is missing: build it once with `python -m ew event-lookup` (STEP 3B item 3)")
    return _load(str(p), p.stat().st_mtime).copy()


def group_columns(lookup: Optional[pd.DataFrame] = None) -> Dict[str, List[str]]:
    """Meaning group -> the count columns (evid_<id>) in it, in lookup order. The group 'other' (no meaning found) is not an input."""
    lk = load() if lookup is None else lookup
    out: Dict[str, List[str]] = {}
    for col, g in zip(lk["column"], lk["group"]):
        if g != OTHER_GROUP:
            out.setdefault(str(g), []).append(str(col))
    return out


def group_matrix(counts: pd.DataFrame, lookup: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """One column per meaning group (`grp_<name>`): the sum of the counts of the group's event IDs, from a count matrix (columns evid_<id>) and the lookup alone.
    A row whose counts are all NaN (no log data) stays NaN. A group none of whose columns is in `counts` is left out."""
    out = {}
    for g, cols in group_columns(lookup).items():
        have = [c for c in cols if c in counts.columns]
        if not have:
            continue
        sub = counts[have].to_numpy(dtype=float)
        s = np.nansum(sub, axis=1)
        s[np.isnan(sub).all(axis=1)] = np.nan
        out[f"grp_{g}"] = s
    return pd.DataFrame(out, index=counts.index)


def group_label(group: str) -> str:
    return group.replace("_", " ")


def readable(name: str, lookup: Optional[pd.DataFrame] = None) -> str:
    """Words for a count column or a player name that holds an event ID ('evid_507', 'd3_system_events__system_events_daily__evid_507__max'), a group column
    ('grp_storage_errors') or an event ID number; the name unchanged when it holds none."""
    s = str(name)
    if s.startswith("grp_"):
        return group_label(s[4:])
    m = EVID.search(s) or (re.fullmatch(r"\d+", s) and re.match(r"(\d+)", s))
    if not m:
        return s
    eid = int(m.group(1))
    lk = load() if lookup is None else lookup
    hit = lk[lk["event_id"] == eid]
    tail = s[m.end():].strip("_") if EVID.search(s) else ""
    suffix = f" ({tail})" if tail else ""
    if hit.empty:
        return f"event {eid}{suffix}"
    r = hit.iloc[0]
    where = ", ".join(x for x in (str(r["source"]).replace("Microsoft-Windows-", ""), str(r["level"])) if x)
    cov = pd.to_numeric(pd.Series([r.get("raw_over_store", np.nan)]), errors="coerce").iloc[0]
    partial = f" [unconfirmed: the raw files hold {cov:.1%} of what this column counts]" if np.isfinite(cov) and cov < float(settings().get("min_coverage", 0.0)) else ""
    return f"event {eid} ({where}): {r['meaning']}{partial}{suffix}"
