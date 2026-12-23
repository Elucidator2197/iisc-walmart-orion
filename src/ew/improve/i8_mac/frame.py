"""frame_mac_v1: the inputs of the Mac rows (results/mac_v1/frame/). Same builder, same summaries, same input rules as the Windows frame (frame_v3b), applied to the Mac rows.

Groups: CORE (13 readings x 9 summaries), EVENTS (D3 events; the Windows system events have no Mac rows and fall out by the rules), NEW (readings of the daily tables and the change counts; the Wi-Fi, DHCP, driver-error, GPU and
hygiene tables have no Mac rows and fall out by the rules), PROFILE recoded for Macs (Apple model identifier one-hot, days since first seen, RAM, battery flag; the macOS version and the CPU type are not held locally), HISTORY
(P tickets before S, the same function), and the Mac-only group MACX (the performance categories of the D3 table `d3_perf_category`, the memory-pressure columns of `d3_perf_extra`), kept only if they pass the same rules.
No PRESENCE group (Windows found it adds nothing; a Mac has 3 of the 100 names). The top-process clipping uses the Windows training caps (the same processing as the Windows rows; the clipped share of Mac PC-days is reported).

Input rules (every column): not constant; at most 90% empty in the Mac training or the Mac validation block; the SOURCE has a value for a Mac in every week W16-W36 and the input has a value for some Mac row of every Saturday week W22-W36
(the Windows rule, with the source coverage counted over Macs); not an exact copy of another column.
Layout: `inputs_<block>_raw_<group>.parquet` (kept columns, float32), `candidates_<block>_<group>.parquet` (every computed column: used by the pooled arm), `inputs_table.csv`, `frame.json`.
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.hashing import sha256_file
from ew.frame_v3b import build as BU
from ew.frame_v3b import features as FE
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.improve.i8_mac import rows as MR
from ew.improve.i8_mac import settings as S

GROUPS = ["CORE", "EVENTS", "NEW", "PROFILE", "HISTORY", "MACX"]
ARMS = {"A1": ["PROFILE"], "A2": ["HISTORY"], "B2": ["PROFILE", "HISTORY"], "A3r_mac": ["CORE", "EVENTS", "NEW", "PROFILE", "HISTORY"], "A4_mac": ["CORE", "EVENTS", "NEW", "PROFILE", "HISTORY", "MACX"]}
ARM_TITLE = {"A1": "A1 profile only", "A2": "A2 history only", "B2": "profile + history", "A3r_mac": "A3r_mac readings + profile + history", "A4_mac": "A4_mac = A3r_mac + the Mac-only inputs"}
EXTRA_SPECS = {"perfcat": ("data/store/fleet/extra/d3_perf_category__perf_category_daily/2026-W*.parquet", None, "D3 performance categories (Mac-only in practice)"),
               "perfextra": ("data/store/fleet/extra/d3_perf_extra__perf_extra_daily/2026-W*.parquet", ["memory_pressure_sample_count", "memory_pressure_min", "memory_pressure_max", "memory_pressure_lookback_hours"], "memory pressure (D3 extras)")}


def fdir():
    return MR.frame_dir()


def extra_specs() -> Dict[str, FE.Spec]:
    return {n: FE.Spec(n, "MACX", [g], "new5", columns=c, label=l) for n, (g, c, l) in EXTRA_SPECS.items()}


def load_mac_rows() -> pd.DataFrame:
    d = fdir()
    return pd.concat([pd.read_parquet(d / "rows_train.parquet"), pd.read_parquet(d / "rows_validation.parquet")], ignore_index=True)


# ------------------------------------------------------------------------------------------------ PROFILE for Macs
def profile_mac(con, rows: pd.DataFrame, gap: int) -> pd.DataFrame:
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "model"]).drop_duplicates("pc_key")
    reg = reg[reg["exclusion"].isin(["Mac", "Mac (retired)"])].set_index("pc_key")
    m = reg["model"].astype(str)
    top = m.value_counts().head(30).index
    m = m.where(m.isin(top), "other_model")
    out = pd.DataFrame(index=reg.index)
    for v in sorted(m.unique()):
        out[f"pf_macmodel__{v}"] = (m == v).astype(np.float32)
    base = out.reindex(rows["pc_key"].to_numpy()).reset_index(drop=True)
    dev = SC.device_extra_profile(con, rows.reset_index(drop=True), gap)
    bat = SC.has_battery_reading(con, rows.reset_index(drop=True), gap)
    return pd.concat([base.astype(np.float32), dev.astype(np.float32), bat], axis=1)


# ------------------------------------------------------------------------------------------------ source coverage over Macs
def coverage_mac(con, spec: FE.Spec, cols: List[str]) -> pd.DataFrame:
    """Per ISO week W16-W36: the number of non-missing source values over Mac PCs, per column."""
    lo, hi = pd.Timestamp("2026-04-13"), ST.LAST_READ_DAY
    parts = []
    c2 = duckdb.connect()
    for f in spec.files():
        names = {r[0]: r[1] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        dc = FE._datecol(names)
        have = [x for x in cols if x in names]
        sel = ", ".join(FE.num('t."' + x + '"', x) + f' AS "{x}"' if x in have else f'CAST(NULL AS DOUBLE) AS "{x}"' for x in cols)
        parts.append(f"SELECT CAST(t.{dc} AS DATE) AS day, {sel} FROM read_parquet('{f}') t JOIN macpcs USING (pc_key) WHERE CAST(t.{dc} AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'")
    c2.close()
    q = " UNION ALL BY NAME ".join(parts)
    agg = ", ".join(f'count("{x}") AS "{x}"' for x in cols)
    df = con.execute(f"SELECT strftime(day, '%G-W%V') AS wk, {agg} FROM ({q}) GROUP BY 1 ORDER BY 1").df()
    return df.set_index("wk")


def input_rules(rows: pd.DataFrame, data: Dict[str, pd.DataFrame], cols: Dict[str, List[str]], specs: Dict[str, FE.Spec], con) -> pd.DataFrame:
    f = ST.fv()
    w_lo, w_hi = f["input_rules"]["weeks_with_values"]
    max_empty = float(f["input_rules"]["max_share_empty"])
    weeks_needed = [f"2026-W{w:02d}" for w in range(w_lo, w_hi + 1)]
    src_of: Dict[str, Any] = {}
    cov: Dict[str, pd.DataFrame] = {}
    for sname, sp in specs.items():
        cov[sname] = coverage_mac(con, sp, cols[sname])
        for c in cols[sname]:
            for s in FE.SUMMARY_NAMES[sp.summaries]:
                src_of[FE.input_name(sp, c, s)] = (sname, c, s)
    tr = (rows["block"] == "train").to_numpy()
    va = (rows["block"] == "validation").to_numpy()
    rec = []
    for g, df in data.items():
        for c in df.columns:
            x = df[c]
            r: Dict[str, Any] = {"input": c, "group": g, "source_table": "", "source_column": "", "summary": ""}
            miss: List[str] = []
            if c in src_of:
                sname, scol, s = src_of[c]
                r.update(source_table=specs[sname].label, source_column=scol, summary=s)
                miss = [w for w in weeks_needed if w not in cov[sname].index or int(cov[sname].at[w, scol]) == 0]
            else:
                r["source_table"] = {"PROFILE": "registry and D3 device table", "HISTORY": "population P tickets", "NEW": "driver and application change counts"}.get(g, g)
                r["source_column"] = c
            r["share_empty_train"] = float(x[tr].isna().mean())
            r["share_empty_validation"] = float(x[va].isna().mean())
            r["n_unique"] = int(x.dropna().nunique())
            wk_empty = [w for w in range(22, 37) if (rows["wk"] == w).any() and x[(rows["wk"] == w).to_numpy()].notna().sum() == 0]
            reasons = []
            if r["n_unique"] <= 1:
                reasons.append("constant (or no value at all)")
            if max(r["share_empty_train"], r["share_empty_validation"]) > max_empty:
                reasons.append("over 90% empty in the training or the validation block")
            if miss:
                reasons.append(f"the source has no value for a Mac in {len(miss)} week(s) of W16-W36 (first {miss[0][-3:]})")
            if wk_empty:
                reasons.append(f"no input value for any row of {len(wk_empty)} Saturday week(s) (first W{wk_empty[0]})")
            r["_hash"] = hashlib.md5(pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()).hexdigest()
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


# ------------------------------------------------------------------------------------------------ build
def build(log=S.log) -> Dict[str, Any]:
    d = fdir()
    if (d / "frame.json").exists():
        return json.loads((d / "frame.json").read_text())
    t0 = time.time()
    S.check_disk("frame")
    rows = load_mac_rows()
    log(f"Mac frame: {len(rows):,} rows; building the reading summaries (about 2 min, 0.1 GB of disk); free disk {S.free_gb():.1f} GB")
    con = BU.connect()
    cols = dict(BU.source_columns())
    caps = BU.top_process_caps(con)["caps"]
    con.register("macpc_df", pd.DataFrame({"pc_key": sorted(MR.mac_set())}))
    con.execute("CREATE OR REPLACE TEMP TABLE macpcs AS SELECT * FROM macpc_df")
    ex = extra_specs()
    for n, sp in ex.items():
        cols[n] = FE.numeric_columns(sp)
    b = FE.Builder(con, cols, caps, ST.frame_dir(), MR.GAP)
    out = b.build(rows, ("CORE", "EVENTS", "NEW"), variants=("raw",), log=lambda m: None)["raw"]
    log("readings built; the Mac-only group")
    for n, sp in ex.items():
        b.specs[n] = sp
    mx = b.build(rows, ("MACX",), variants=("raw",), log=lambda m: None)["raw"]["MACX"]
    P = ST.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    log("profile, history, change counts")
    prof = profile_mac(con, rows, MR.GAP)
    hist = SC.history(rows, L)
    chg = SC.change_counts(rows, MR.GAP, con)
    data = {"CORE": out["CORE"], "EVENTS": out["EVENTS"], "NEW": pd.concat([out["NEW"], chg], axis=1), "PROFILE": prof, "HISTORY": hist, "MACX": mx}
    specs = dict(FE.specs())
    specs.update(ex)
    table = input_rules(rows, data, cols, specs, con)
    clipped = {c: len(v) for c, v in b.clipped.items()}
    kept = {g: table[(table["group"] == g) & (table["decision"] == "kept")]["input"].tolist() for g in GROUPS}
    rec: Dict[str, Any] = {"kept": kept, "files": {}, "clipped_pcdays_by_column": clipped}
    for g, df in data.items():
        for blk in ("train", "validation"):
            m = (rows["block"] == blk).to_numpy()
            for kind, c in (("inputs", kept[g]), ("candidates", list(df.columns))):
                x = df[c][m].reset_index(drop=True).astype(np.float32)
                x.insert(0, "row", np.arange(len(x)))
                p = d / f"{kind}_{blk}_raw_{g}.parquet"
                x.to_parquet(p, index=False, compression="zstd")
                rec["files"][p.name] = sha256_file(p)
    table.to_csv(d / "inputs_table.csv", index=False)
    rec["seconds"] = time.time() - t0
    (d / "frame.json").write_text(json.dumps(rec, indent=1))
    log(f"Mac frame built in {rec['seconds']:.0f} s; kept " + ", ".join(f"{g} {len(kept[g])}" for g in GROUPS))
    return rec


def record() -> Dict[str, Any]:
    return json.loads((fdir() / "frame.json").read_text())


def load_block(block: str, groups: List[str]) -> pd.DataFrame:
    """Mac rows and the kept inputs of the groups."""
    rows = pd.read_parquet(fdir() / f"rows_{block}.parquet")
    rec = record()
    parts = [rows]
    for g in groups:
        if rec["kept"][g]:
            parts.append(pd.read_parquet(fdir() / f"inputs_{block}_raw_{g}.parquet").drop(columns=["row"]))
    return pd.concat(parts, axis=1)


def kept_columns(groups: List[str]) -> List[str]:
    rec = record()
    return [c for g in groups for c in rec["kept"][g]]


def run(log=S.log):
    MR.run(log)
    return build(log)
