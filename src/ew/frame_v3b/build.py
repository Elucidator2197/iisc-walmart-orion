"""Build the frame of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits): rows (stage `rows`), then the inputs of the train and validation blocks (stage `inputs`), the input rules and the saved, hashed files.

Layout of results/frame_v3b/frame/gap<g>/: rows_<block>.parquet, eligible_all.parquet, inputs_<block>_<scaling>_<group>.parquet (kept columns only, float32), inputs_table.csv (every input column
with its decision and reason), frame.json (kept columns per group, file hashes, frame hash per arm x scaling). The test block has rows and counts but no inputs.

Input rules (every column must pass): not constant; not over 90% empty in the training or the validation block; values in every week W16-W36 (the source column has at least one value in each of
those weeks, and the input has a value for some row of every Saturday week W22-W36); not an exact copy of another column.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.frame_v3b import features as FE
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC


def connect(tag: str = "") -> duckdb.DuckDBPyConnection:
    tmp = ST.result_dir() / "_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='14GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='8GB'; SET preserve_insertion_order=false")
    return con


def columns_path():
    return ST.frame_dir() / "columns.json"


def source_columns() -> Dict[str, List[str]]:
    """Numeric columns of every reading table (found once, saved)."""
    p = columns_path()
    if p.exists():
        return json.loads(p.read_text())
    out = {n: FE.numeric_columns(sp) for n, sp in FE.specs().items()}
    p.write_text(json.dumps(out, indent=1))
    return out


def caps_path():
    return ST.frame_dir() / "top_process_caps.json"


def top_process_caps(con) -> Dict[str, Any]:
    p = caps_path()
    if p.exists():
        return json.loads(p.read_text())
    sp = FE.specs()["topproc"]
    rec = FE.top_caps(con, sp, source_columns()["topproc"])
    p.write_text(json.dumps(rec, indent=1))
    return rec


# ------------------------------------------------------------------------------------------------ stage rows
def build_rows(gap: int, log=ST.log) -> None:
    """contest frame_v3b has the rows of frame_v3 (rows.copy_rows); the eligible/sample functions of rows.py are not used here (they would read the test labels)."""
    RW.copy_rows(gap, log=log)


# ------------------------------------------------------------------------------------------------ stage inputs
def group_of_column(name: str) -> str:
    if name.startswith("core__"):
        return "CORE"
    if name.startswith(("ev__", "se__")):
        return "EVENTS"
    if name.startswith("pf_"):
        return "PROFILE"
    if name.startswith("hx_"):
        return "HISTORY"
    if name.startswith("pr_"):
        return "PRESENCE"
    return "NEW"


def build_inputs(gap: int, log=ST.log) -> None:
    con = connect()
    cols = source_columns()
    caps = top_process_caps(con)["caps"]
    rows = pd.concat([RW.load_rows(gap, "train"), RW.load_rows(gap, "validation")], ignore_index=True)
    P = ST.load_population()
    forever = SC.open_forever(P)
    L = SC.long_tickets(P, forever)
    gdir = RW.gap_dir(gap)
    b = FE.Builder(con, cols, caps, ST.frame_dir(), gap)               # the fleet statistics per day are the same for both gaps: one file per table
    log(f"gap {gap}: building reading summaries for {len(rows):,} rows")
    out = b.build(rows, ("CORE", "EVENTS", "NEW"), variants=("raw", "week"), log=log)
    log("profile, history, presence, change counts")
    prof = SC.profile(con, rows, gap)
    hist = SC.history(rows, L)
    pres = SC.presence(rows, gap, con)
    chg = SC.change_counts(rows, gap, con)
    data: Dict[str, Dict[str, pd.DataFrame]] = {}
    for sc in ("raw", "week"):
        data[sc] = {"CORE": out[sc]["CORE"], "EVENTS": out[sc]["EVENTS"], "NEW": pd.concat([out[sc]["NEW"], chg], axis=1), "PRESENCE": pres, "PROFILE": prof, "HISTORY": hist}
    clipped = {c: len(v) for c, v in b.clipped.items()}
    (gdir / "clipped_pcdays.json").write_text(json.dumps({"distinct_pcdays_clipped_in_the_windows_used": clipped, "any_column": len(set().union(*b.clipped.values())) if b.clipped else 0}, indent=1))
    table = input_rules(rows, data, cols, con)
    save_inputs(gap, rows, data, table)
    log(f"gap {gap}: inputs saved; kept {int((table['decision'] == 'kept').sum())} of {len(table)} columns")


def input_rules(rows: pd.DataFrame, data: Dict[str, Dict[str, pd.DataFrame]], cols: Dict[str, List[str]], con) -> pd.DataFrame:
    """One line per input column with the decision. The rules are applied to the raw scaling (the week scaling has the same columns and the same missing pattern)."""
    f = ST.fv()
    w_lo, w_hi = f["input_rules"]["weeks_with_values"]
    max_empty = float(f["input_rules"]["max_share_empty"])
    specs = FE.specs()
    cov = {}
    for sname, sp in specs.items():
        cov[sname] = FE.weekly_coverage(con, sp, cols[sname])
    weeks_needed = [f"2026-W{w:02d}" for w in range(w_lo, w_hi + 1)]
    src_of: Dict[str, Tuple[str, str, str, str]] = {}                  # input -> (group, source table, source column, summary)
    for sname, sp in specs.items():
        for c in cols[sname]:
            for s in FE.SUMMARY_NAMES[sp.summaries]:
                src_of[FE.input_name(sp, c, s)] = (sp.group, sname, c, s)
    tr = (rows["block"] == "train").to_numpy()
    va = (rows["block"] == "validation").to_numpy()
    rec: List[Dict[str, Any]] = []
    hashes: Dict[str, str] = {}
    for g, df in data["raw"].items():
        for c in df.columns:
            x = df[c]
            xs = x.dropna()
            r: Dict[str, Any] = {"input": c, "group": g, "source_table": "", "source_column": "", "summary": ""}
            if c in src_of:
                _, sname, scol, s = src_of[c]
                r.update(source_table=specs[sname].label, source_column=scol, summary=s)
                miss = [w for w in weeks_needed if w not in cov[sname].index or int(cov[sname].at[w, scol]) == 0]
            else:
                r["source_table"] = {"PROFILE": "registry and D3 device table", "HISTORY": "population P tickets", "NEW": "driver and application change counts", "PRESENCE": "driver and application presence flags"}[g]
                r["source_column"] = c
                miss = []
            r["share_empty_train"] = float(x[tr].isna().mean())
            r["share_empty_validation"] = float(x[va].isna().mean())
            r["n_unique"] = int(xs.nunique())
            wk_empty = [w for w in range(22, 37) if (rows["wk"] == w).any() and x[(rows["wk"] == w).to_numpy()].notna().sum() == 0]
            reasons = []
            if r["n_unique"] <= 1:
                reasons.append("constant (or no value at all)")
            if max(r["share_empty_train"], r["share_empty_validation"]) > max_empty:
                reasons.append("over 90% empty in the training or the validation block")
            if miss:
                reasons.append(f"the source has no value in {len(miss)} week(s) of W16-W36 (first {miss[0][-3:]})")
            if wk_empty:
                reasons.append(f"no input value for any row of {len(wk_empty)} Saturday week(s) (first W{wk_empty[0]})")
            h = hashlib.md5(pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()).hexdigest()
            r["weeks_without_source_values"] = " ".join(m[-3:] for m in miss)
            r["_hash"] = h
            r["reason"] = "; ".join(reasons)
            rec.append(r)
    t = pd.DataFrame(rec)
    seen: Dict[str, str] = {}
    for i, r in t.iterrows():
        if r["reason"]:
            continue
        if r["_hash"] in seen:
            t.at[i, "reason"] = f"exact copy of {seen[r['_hash']]}"
        else:
            seen[r["_hash"]] = r["input"]
    t["decision"] = np.where(t["reason"] == "", "kept", "dropped")
    return t.drop(columns=["_hash"])


def save_inputs(gap: int, rows: pd.DataFrame, data: Dict[str, Dict[str, pd.DataFrame]], table: pd.DataFrame) -> Dict[str, Any]:
    d = RW.gap_dir(gap)
    kept = {g: table[(table["group"] == g) & (table["decision"] == "kept")]["input"].tolist() for g in ("CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY")}
    rec: Dict[str, Any] = {"kept": kept, "files": {}, "gap": gap}
    for sc in ("raw", "week"):
        for g, cols in kept.items():
            if sc == "week" and g in ST.STATIC_GROUPS:
                continue                                                  # the same file for both scalings
            for b in ("train", "validation"):
                m = (rows["block"] == b).to_numpy()
                x = data[sc][g][cols][m].reset_index(drop=True).astype(np.float32)
                x.insert(0, "row", np.arange(len(x)))
                p = d / f"inputs_{b}_{sc}_{g}.parquet"
                x.to_parquet(p, index=False, compression="zstd")
                rec["files"][p.name] = sha256_file(p)
    for b in ("train", "validation", "test"):
        rec["files"][f"rows_{b}.parquet"] = sha256_file(d / f"rows_{b}.parquet")
    table.to_csv(d / "inputs_table.csv", index=False)
    rec["base_hash"] = base_hash(gap)
    rec["frame_hash"] = {}
    for arm, spec in ST.fv()["arms"].items():
        for sc in spec["scalings"]:
            parts = {g: {b: rec["files"].get(f"inputs_{b}_{'raw' if g in ST.STATIC_GROUPS else sc}_{g}.parquet") for b in ("train", "validation")} for g in spec["groups"]}
            rec["frame_hash"][f"{arm}|{sc}"] = sha256_str(canonical_json({"base": rec["base_hash"], "gap": gap, "arm": arm, "scaling": sc, "columns": {g: kept[g] for g in spec["groups"]}, "inputs": parts,
                                                                        "rows": {b: rec["files"][f"rows_{b}.parquet"] for b in ("train", "validation")}}))
    (d / "frame.json").write_text(json.dumps(rec, indent=1))
    return rec


def base_hash(gap: int) -> str:
    code = sha256_str(canonical_json([sha256_file(paths.get_root() / "src" / "ew" / "frame_v3b" / n) for n in ("rows.py", "features.py", "static.py", "build.py")]))
    stores = [sha256_file(p) for p in (paths.get_fleet_store() / "_build.json", paths.get_ticket_store() / "_build.json") if p.is_file()]
    conf = ST.cfg()
    return sha256_str(canonical_json({"settings": conf["frame_variant"], "population": sha256_file(ST.population_path()), "stores": stores, "code": code, "gap": gap}))


def load_record(gap: int) -> Dict[str, Any]:
    return json.loads((RW.gap_dir(gap) / "frame.json").read_text())


def arm_columns(gap: int, arm: str) -> List[str]:
    rec = load_record(gap)
    return [c for g in ST.GROUPS[arm] for c in rec["kept"][g]]


def load_block(gap: int, block: str, arm: str, scaling: str) -> pd.DataFrame:
    """Rows and inputs of a block for an arm and scaling. The test block has no inputs and is refused."""
    if block == "test":
        raise PermissionError("the test block (W37-W41) has rows and counts only; no model reads it")
    d = RW.gap_dir(gap)
    rows = RW.load_rows(gap, block)
    rec = load_record(gap)
    parts = [rows]
    for g in ST.GROUPS[arm]:
        sc = "raw" if g in ST.STATIC_GROUPS else scaling
        if not rec["kept"][g]:
            continue
        parts.append(pd.read_parquet(d / f"inputs_{block}_{sc}_{g}.parquet").drop(columns=["row"]))
    return pd.concat(parts, axis=1)
