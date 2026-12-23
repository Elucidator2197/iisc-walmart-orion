"""The frame of Issue B: one row per PC per reference day (the Saturday of each week W22-W41), eight issue labels, matched healthy rows, window inputs.

Rules (brief, steps 2-4; settings in configs/contests/issue_b.yaml `frame_variant`):
- reference day = the Saturday of the week; the input window is the 43 days ending 3 days before it (the current frame's gap); the label window is the 14 days from
  the reference day (the current frame's horizon). A PC needs at least 7 days with readings in the window and the registry flag in_population.
- label_i = 1 if a ticket of target issue i in population P opens for the PC in the label window. A row with a ticket of an excluded hardware issue and no target
  label is dropped (neither case nor healthy); a row with only other tickets is healthy.
- healthy rows: per Saturday and per number of days with readings, as many healthy PCs as `healthy_per_case` x the cases with that number of days (training 20, validation
  and test 50), chosen by a salted hash; weight = healthy PCs of that stratum / healthy rows kept, cases weigh 1.
- blocks by the week of the reference day: train W22-W31, validation W32-W36, test W37-W41 (built and counted, never given to a model). Purge: a training row whose label
  window reaches the first Monday of the validation block is dropped from training (flag `purged`); the same count is given for validation and test rows reaching the next block.
- inputs: 13 KEEP telemetry readings x 9 summaries (core); plus the KEEP columns of the events and system-events tables x (mean, max, last) (core_events). Two scalings: raw, and
  every daily value standardised within its own ISO week (fleet mean and SD of that week). Columns that are constant, over 90% empty in a block, duplicates, or without values in
  some week W22-W41 are dropped, with the reason saved (ISSUE_B_INPUTS.csv).
"""

from __future__ import annotations

import hashlib
import json
import warnings
from datetime import date, timedelta
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.issue_b import population

SPAN = 43


_CFG: Dict[str, Any] = {}


def cfg() -> Dict[str, Any]:
    """The `frame_variant` section of the contest YAML (read once)."""
    if not _CFG:
        _CFG.update(config.load_contest_config("issue_b")["frame_variant"])
    return _CFG


def frame_dir():
    """results/issue_b/frame/."""
    p = paths.get_results_dir("issue_b") / "frame"
    p.mkdir(parents=True, exist_ok=True)
    return p


def ref_day(week: int) -> pd.Timestamp:
    """Saturday of ISO week `week` of 2026."""
    return pd.Timestamp(date.fromisocalendar(2026, week, 6))


def block_of(week: int) -> str:
    """train, validation or test, by the week of the reference day."""
    for name, (a, b) in cfg()["blocks"].items():
        if a <= week <= b:
            return name
    raise ValueError(f"week {week} is in no block")


def week_label(week: int) -> str:
    """'2026-W22'."""
    return f"2026-W{week:02d}"


def monday_after_block(block: str) -> pd.Timestamp:
    """First Monday after the last week of a block (the live check starts after the test block)."""
    last = cfg()["blocks"][block][1]
    return pd.Timestamp(date.fromisocalendar(2026, last + 1, 1))


def salted_u(pc: str, salt: str) -> float:
    """A number in [0, 1) that depends on the PC key and the salt only."""
    return int(hashlib.md5(f"{salt}|{pc}".encode("utf-8")).hexdigest()[:8], 16) / 2 ** 32


def keep_columns() -> Dict[str, List[str]]:
    """{table: KEEP columns} from docs/eda/orion/INPUT_COLUMNS.csv (the three tables of the input sets)."""
    d = pd.read_csv(paths.get_root() / cfg()["keep_file"])
    d = d[(d["verdict"] == "KEEP") & (d["part"] != "item 4 names")]     # the 10 named columns of item 4 repeat columns of the four tables
    names = {"telemetry": "telemetry", "events": "d3_events__events_daily", "system_events": "d3_system_events__system_events_daily"}
    return {k: list(dict.fromkeys(d[d["table"] == v]["column"].tolist())) for k, v in names.items()}


def _files(table: str) -> List[str]:
    base = paths.get_fleet_store()
    pat = {"telemetry": base / "telemetry", "events": base / "extra" / "d3_events__events_daily", "system_events": base / "extra" / "d3_system_events__system_events_daily"}[table]
    return sorted(str(p) for p in pat.glob("*.parquet"))


def _day_col(table: str) -> str:
    return "CAST(date AS DATE)" if table == "telemetry" else "CAST(day AS DATE)"


# ------------------------------------------------------------------------------------------------ rows
def build_rows(p: pd.DataFrame, con, log=print) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(rows, per-Saturday counts). `con` is a DuckDB connection."""
    c = cfg()
    targets, _ = population.issues()
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    p = p.copy()
    p["day"] = pd.to_datetime(p["opened"]).dt.normalize()
    tcols = [f"t{i}" for i in range(len(targets))]
    first_w, last_w = int(c["first_week"]), int(c["last_week"])
    start = ref_day(first_w) - timedelta(days=int(c["gap_days"]) + int(c["window_days"]) - int(c["gap_days"]))
    stop = ref_day(last_w) - timedelta(days=int(c["gap_days"]))
    files = _files("telemetry")
    con.execute(f"CREATE OR REPLACE TEMP TABLE tdays AS SELECT DISTINCT pc_key, {_day_col('telemetry')} AS day FROM read_parquet({files}) WHERE {_day_col('telemetry')} BETWEEN DATE '{start.date()}' AND DATE '{stop.date()}'")
    rows, stats = [], []
    for w in range(first_w, last_w + 1):
        ref = ref_day(w)
        end = ref - timedelta(days=int(c["gap_days"]))
        a = end - timedelta(days=int(c["window_days"]) - int(c["gap_days"]))
        cov = con.execute(f"SELECT pc_key, count(*) AS days FROM tdays WHERE day BETWEEN DATE '{a.date()}' AND DATE '{end.date()}' GROUP BY 1 HAVING count(*) >= {int(c['min_days'])}").df()
        cov = cov[cov["pc_key"].isin(pop)].reset_index(drop=True)
        label_end = ref + timedelta(days=int(c["horizon_days"]) - 1)
        m = (p["day"] >= ref) & (p["day"] <= label_end)
        g = p[m].groupby("pc")[tcols + ["any_excluded"]].max()
        d = cov.merge(g, left_on="pc_key", right_index=True, how="left")
        for col in tcols + ["any_excluded"]:
            d[col] = d[col].fillna(False).astype(bool)
        d["case"] = d[tcols].any(axis=1)
        excl_only = d["any_excluded"] & ~d["case"]
        healthy = d[~d["case"] & ~d["any_excluded"]]
        block = block_of(w)
        per_case = int(c["healthy_per_case"][block])
        salt = f"{c['sample_salt']}|{w}"
        keep_h, weights = [], []
        for days_n, grp in healthy.groupby("days"):
            n_c = int(((d["days"] == days_n) & d["case"]).sum())
            k = min(len(grp), per_case * n_c)
            if k <= 0:
                continue
            u = grp["pc_key"].map(lambda x: salted_u(x, salt)).to_numpy()
            pick = grp.iloc[np.argsort(u, kind="mergesort")[:k]]
            keep_h.append(pick)
            weights.append(np.full(k, len(grp) / k))
        cases = d[d["case"]].copy()
        cases["weight"], cases["part"] = 1.0, "case"
        if keep_h:
            h = pd.concat(keep_h)
            h = h.assign(weight=np.concatenate(weights), part="healthy")
        else:
            h = healthy.iloc[0:0].assign(weight=1.0, part="healthy")
        r = pd.concat([cases, h], ignore_index=True)
        r["ref_day"], r["wk"], r["week"], r["block"], r["label_end"] = ref, w, week_label(w), block, label_end
        rows.append(r[["pc_key", "ref_day", "wk", "week", "block", "days", "case"] + tcols + ["any_excluded", "weight", "part", "label_end"]])
        stats.append({"week": week_label(w), "block": block, "reference_day": str(ref.date()), "eligible_pcs": int(len(d)), "cases": int(d["case"].sum()),
                      "dropped_excluded_hardware_only": int(excl_only.sum()), "healthy_candidates": int(len(healthy)), "healthy_per_case": per_case,
                      "healthy_rows_kept": int(len(h)), "label_last_day": str(label_end.date()),
                      **{f"positives_{targets[i]}": int(d[tcols[i]].sum()) for i in range(len(targets))}})
        log(f"rows {week_label(w)}: eligible {len(d)}, cases {int(d['case'].sum())}, healthy kept {len(h)}, dropped excluded-only {int(excl_only.sum())}")
    f = pd.concat(rows, ignore_index=True)
    f = f.rename(columns={"case": "label"})
    f["label"] = f["label"].astype(int)
    for col in tcols:
        f[col] = f[col].astype(int)
    f["ref_day"] = pd.to_datetime(f["ref_day"])
    f["label_end"] = pd.to_datetime(f["label_end"])
    val_monday = monday_after_block("train")
    f["purged"] = (f["block"] == "train") & (f["label_end"] >= val_monday)
    nxt = {b: monday_after_block(b) for b in ("train", "validation", "test")}
    f["reaches_next_block"] = f["label_end"] >= f["block"].map(nxt)
    return f.sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True), pd.DataFrame(stats)


# ------------------------------------------------------------------------------------------------ inputs
def week_stats(con, table: str, cols: List[str], first: pd.Timestamp, last: pd.Timestamp) -> pd.DataFrame:
    """Fleet mean and SD per ISO week of each column (in-population PCs), for the within-week scaling."""
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    con.register("pop_df", reg[reg["in_population"]][["pc_key"]])
    sel = ", ".join(f"avg(CAST({c} AS DOUBLE)) AS m_{c}, stddev_samp(CAST({c} AS DOUBLE)) AS s_{c}" for c in cols)
    dc = _day_col(table)
    q = (f"SELECT strftime({dc}, '%G-W%V') AS wk, {sel} FROM read_parquet({_files(table)}) WHERE {dc} BETWEEN DATE '{first.date()}' AND DATE '{last.date()}' "
         f"AND pc_key IN (SELECT pc_key FROM pop_df) GROUP BY 1")
    return con.execute(q).df().set_index("wk")


def _array(df: pd.DataFrame, pcs: pd.Index, cols: List[str], a: pd.Timestamp, stats: pd.DataFrame = None) -> np.ndarray:
    """[PC, day offset 0..42, column] float32 array of the daily values (NaN where a day is missing); with `stats` each value is standardised within its ISO week."""
    A = np.full((len(pcs), SPAN, len(cols)), np.nan, dtype=np.float32)
    if len(df):
        idx = pcs.get_indexer(df["pc_key"])
        off = (pd.to_datetime(df["day"]) - a).dt.days.to_numpy()
        vals = df[cols].to_numpy(dtype=np.float64)
        if stats is not None:
            wk = pd.to_datetime(df["day"]).dt.strftime("%G-W%V").to_numpy()
            mu = stats.reindex(wk)[[f"m_{c}" for c in cols]].to_numpy()
            sd = stats.reindex(wk)[[f"s_{c}" for c in cols]].to_numpy()
            vals = np.where(sd > 0, (vals - mu) / np.where(sd > 0, sd, 1.0), 0.0)
        ok = (idx >= 0) & (off >= 0) & (off < SPAN)
        A[idx[ok], off[ok], :] = vals[ok].astype(np.float32)
    return A


def summaries9(A: np.ndarray, sign: np.ndarray) -> np.ndarray:
    """[PC, column, 9]: mean, min, max, std, first, last, delta, slope, cusum over the days of each PC (NaN where a column has no value)."""
    n, T, k = A.shape
    out = np.full((n, k, 9), np.nan, dtype=np.float32)
    valid = ~np.isnan(A)
    cnt = valid.sum(1)
    has = cnt > 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(A, 1)
        out[:, :, 0] = mean
        out[:, :, 1] = np.nanmin(A, 1)
        out[:, :, 2] = np.nanmax(A, 1)
        out[:, :, 3] = np.nanstd(A, 1)
        med = np.nanmedian(A, 1)
    ar = np.arange(n)[:, None]
    kk = np.arange(k)[None, :]
    first = A[ar, np.argmax(valid, 1), kk]
    last = A[ar, T - 1 - np.argmax(valid[:, ::-1, :], 1), kk]
    out[:, :, 4] = np.where(has, first, np.nan)
    out[:, :, 5] = np.where(has, last, np.nan)
    out[:, :, 6] = out[:, :, 5] - out[:, :, 4]
    x = np.arange(T, dtype=np.float64)[None, :, None] * valid
    xm = np.where(has, x.sum(1) / np.maximum(cnt, 1), 0.0)
    dx = np.where(valid, np.arange(T, dtype=np.float64)[None, :, None] - xm[:, None, :], 0.0)
    sxx = (dx ** 2).sum(1)
    vz = np.where(valid, A, 0.0).astype(np.float64)
    slope = np.where(sxx > 0, (dx * (vz - np.where(has, mean, 0.0)[:, None, :])).sum(1) / np.where(sxx > 0, sxx, 1.0), 0.0)
    out[:, :, 7] = np.where(has, slope, np.nan)
    dev = np.where(valid, sign[None, None, :] * (A - med[:, None, :]), 0.0)
    running = np.zeros((n, k))
    peak = np.zeros((n, k))
    for t in range(T):
        running = np.maximum(0.0, running + dev[:, t, :])
        peak = np.maximum(peak, running)
    out[:, :, 8] = np.where(has, peak, np.nan)
    return out


def summaries3(A: np.ndarray) -> np.ndarray:
    """[PC, column, 3]: mean, max, last."""
    n, T, k = A.shape
    valid = ~np.isnan(A)
    has = valid.any(1)
    out = np.full((n, k, 3), np.nan, dtype=np.float32)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        out[:, :, 0] = np.nanmean(A, 1)
        out[:, :, 1] = np.nanmax(A, 1)
    last = A[np.arange(n)[:, None], T - 1 - np.argmax(valid[:, ::-1, :], 1), np.arange(k)[None, :]]
    out[:, :, 2] = np.where(has, last, np.nan)
    return out


def input_names() -> Dict[str, List[Tuple[str, str, str, str]]]:
    """{set part: [(input name, source table, source column, summary)]} for the core readings and the event tables."""
    c = cfg()
    keep = keep_columns()
    core = [(f"{r}_{s}", "telemetry", r, s) for r in keep["telemetry"] for s in c["window_summaries"]["core"]]
    ev = [(f"ev__{col}_{s}", "events", col, s) for col in keep["events"] for s in c["window_summaries"]["events"]]
    se = [(f"se__{col}_{s}", "system_events", col, s) for col in keep["system_events"] for s in c["window_summaries"]["events"]]
    return {"core": core, "events": ev + se}


def build_inputs(rows: pd.DataFrame, con, log=print) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(raw inputs, week-standardised inputs, table coverage) aligned with `rows`; coverage = share of eligible-row PCs with any events / system-events rows in the window."""
    c = cfg()
    keep = keep_columns()
    names = input_names()
    all_names = [n[0] for n in names["core"] + names["events"]]
    raw = np.full((len(rows), len(all_names)), np.nan, dtype=np.float32)
    std = np.full((len(rows), len(all_names)), np.nan, dtype=np.float32)
    first_day = ref_day(int(c["first_week"])) - timedelta(days=int(c["gap_days"]) + SPAN - 1)
    last_day = ref_day(int(c["last_week"])) - timedelta(days=int(c["gap_days"]))
    wstats = {t: week_stats(con, t, keep[t], first_day, last_day) for t in ("telemetry", "events", "system_events")}
    sign = np.array([-1.0 if r in c["bad_low"] else 1.0 for r in keep["telemetry"]])
    pos = {n: i for i, n in enumerate(all_names)}
    cov = []
    for w in range(int(c["first_week"]), int(c["last_week"]) + 1):
        sel = np.flatnonzero((rows["wk"] == w).to_numpy())
        if not len(sel):
            continue
        sub = rows.iloc[sel]
        pcs = pd.Index(sub["pc_key"].to_numpy())
        end = ref_day(w) - timedelta(days=int(c["gap_days"]))
        a = end - timedelta(days=SPAN - 1)
        con.register("pcs_df", pd.DataFrame({"pc_key": pcs}))
        have = {}
        for table in ("telemetry", "events", "system_events"):
            cols = keep[table]
            dc = _day_col(table)
            df = con.execute(f"SELECT t.pc_key, {dc} AS day, {', '.join('t.' + x for x in cols)} FROM read_parquet({_files(table)}) t JOIN pcs_df USING (pc_key) WHERE {dc} BETWEEN DATE '{a.date()}' AND DATE '{end.date()}'").df()
            have[table] = set(df["pc_key"])
            for scaling, store in (("raw", raw), ("week", std)):
                A = _array(df, pcs, cols, a, wstats[table] if scaling == "week" else None)
                if table == "telemetry":
                    S = summaries9(A, sign)
                    for j, r_ in enumerate(cols):
                        for si, s_ in enumerate(c["window_summaries"]["core"]):
                            store[sel, pos[f"{r_}_{s_}"]] = S[:, j, si]
                else:
                    S = summaries3(A)
                    pre = "ev__" if table == "events" else "se__"
                    for j, col in enumerate(cols):
                        for si, s_ in enumerate(c["window_summaries"]["events"]):
                            store[sel, pos[f"{pre}{col}_{s_}"]] = S[:, j, si]
        for table in ("events", "system_events"):
            h = sub["pc_key"].isin(have[table]).to_numpy()
            wt = sub["weight"].to_numpy()
            lab = sub["label"].to_numpy() == 1
            cov.append({"week": week_label(w), "table": table, "rows": int(len(sub)), "share_rows_with_table_data": float(h.mean()),
                        "share_cases_with_data": float(h[lab].mean()) if lab.any() else np.nan,
                        "share_matched_healthy_with_data_weighted": float((h[~lab] * wt[~lab]).sum() / wt[~lab].sum()) if (~lab).any() else np.nan})
        log(f"inputs {week_label(w)}: {len(sub)} rows")
    return pd.DataFrame(raw, columns=all_names), pd.DataFrame(std, columns=all_names), pd.DataFrame(cov)


# ------------------------------------------------------------------------------------------------ input rules and saving
def input_table(rows: pd.DataFrame, raw: pd.DataFrame) -> pd.DataFrame:
    """One line per input column: source, share empty per block and the keep / drop decision with its reason."""
    c = cfg()
    names = input_names()
    meta = {n[0]: n for n in names["core"] + names["events"]}
    out = []
    h = {}
    for col in raw.columns:
        x = raw[col]
        s = x.dropna()
        h[col] = hashlib.md5(pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()).hexdigest()
        r = {"input": col, "source_table": {"telemetry": "fleet/telemetry", "events": "d3_events", "system_events": "d3_system_events"}[meta[col][1]], "source_column": meta[col][2], "summary": meta[col][3],
             "input_set": "core" if meta[col][1] == "telemetry" else "core_events"}
        for b in ("train", "validation", "test"):
            m = (rows["block"] == b).to_numpy()
            r[f"share_empty_{b}"] = float(x[m].isna().mean()) if m.any() else np.nan
        weeks_empty = [week_label(w) for w in range(int(c["first_week"]), int(c["last_week"]) + 1) if (rows["wk"] == w).any() and x[(rows["wk"] == w).to_numpy()].notna().sum() == 0]
        reasons = []
        if s.nunique() <= 1:
            reasons.append("constant (or no value at all)")
        if max(r["share_empty_train"], r["share_empty_validation"], r["share_empty_test"]) > 0.9:
            reasons.append("over 90% empty in a block")
        if weeks_empty:
            reasons.append(f"no values in {len(weeks_empty)} week(s) W22-W41 ({weeks_empty[0][-3:]}...)")
        r["_hash"] = h[col]
        r["reason"] = "; ".join(reasons)
        out.append(r)
    t = pd.DataFrame(out)
    seen: Dict[str, str] = {}
    for i, r in t.iterrows():
        if r["_hash"] in seen and not r["reason"]:
            t.at[i, "reason"] = f"duplicate of {seen[r['_hash']]}"
        elif r["_hash"] not in seen and not r["reason"]:
            seen[r["_hash"]] = r["input"]
    t["decision"] = np.where(t["reason"] == "", "kept", "dropped")
    return t.drop(columns=["_hash"])


def base_hash(p_path) -> str:
    """Hash of what defines the rows: settings, the population file, the store build records and the frame code."""
    code = sha256_str(canonical_json([sha256_file(paths.get_root() / "src" / "ew" / "issue_b" / n) for n in ("frame.py", "population.py")]))
    parts = [sha256_file(p) for p in (paths.get_fleet_store() / "_build.json", paths.get_ticket_store() / "_build.json") if p.is_file()]
    conf = config.load_contest_config("issue_b")
    return sha256_str(canonical_json({"settings": conf["frame_variant"], "tickets": conf["tickets"], "population": sha256_file(p_path), "stores": parts, "code": code}))


def save(rows: pd.DataFrame, raw: pd.DataFrame, std: pd.DataFrame, table: pd.DataFrame, stats: pd.DataFrame, cov: pd.DataFrame) -> Dict[str, Any]:
    """Write the frame (rows and inputs per block, kept columns only), the input table and the counts; returns the record with the frame hashes."""
    d = frame_dir()
    kept = table[table["decision"] == "kept"]["input"].tolist()
    core_cols = [n[0] for n in input_names()["core"] if n[0] in kept]
    full_cols = [n for n in kept]
    rec: Dict[str, Any] = {"base_hash": base_hash(population.population_path()), "input_columns": {"core": core_cols, "core_events": full_cols}, "files": {}}
    for block in ("train", "validation", "test"):
        m = (rows["block"] == block).to_numpy()
        r = rows[m].reset_index(drop=True)
        r.to_parquet(d / f"rows_{block}.parquet", index=False, compression="zstd")
        for scaling, X in (("raw", raw), ("week", std)):
            x = X[m][full_cols].reset_index(drop=True)
            x.insert(0, "row", np.arange(len(x)))
            x.to_parquet(d / f"inputs_{block}_{scaling}.parquet", index=False, compression="zstd")
            rec["files"][f"inputs_{block}_{scaling}"] = sha256_file(d / f"inputs_{block}_{scaling}.parquet")
        rec["files"][f"rows_{block}"] = sha256_file(d / f"rows_{block}.parquet")
    table.to_csv(d / "inputs_table.csv", index=False)
    stats.to_csv(d / "saturday_counts.csv", index=False)
    cov.to_csv(d / "table_coverage.csv", index=False)
    rec["frame_hash"] = {f"{s}|{sc}": sha256_str(canonical_json({"base": rec["base_hash"], "input_set": s, "scaling": sc, "columns": rec["input_columns"][s],
                                                                 "rows": {b: rec["files"][f"rows_{b}"] for b in ("train", "validation", "test")},
                                                                 "inputs": {b: rec["files"][f"inputs_{b}_{sc}"] for b in ("train", "validation", "test")}}))
                         for s in ("core", "core_events") for sc in ("raw", "week")}
    (d / "frame.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def load_record() -> Dict[str, Any]:
    """results/issue_b/frame/frame.json."""
    return json.loads((frame_dir() / "frame.json").read_text(encoding="utf-8"))


def load_block(block: str, input_set: str, scaling: str) -> pd.DataFrame:
    """Rows and inputs of one block for an input set and scaling. The test block is refused here: no model reads it in round 1."""
    if block == "test":
        raise PermissionError("the test block (W37-W41) is built but never read by a model in round 1")
    d = frame_dir()
    rec = load_record()
    r = pd.read_parquet(d / f"rows_{block}.parquet")
    x = pd.read_parquet(d / f"inputs_{block}_{scaling}.parquet", columns=["row"] + rec["input_columns"][input_set]).drop(columns=["row"])
    return pd.concat([r, x], axis=1)
