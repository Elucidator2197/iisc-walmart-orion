"""allpc_compare_v1: the ALL-PC frame (rows, labels, open issues, inputs) for a variant of the window, gap, label window and first week.

One input builder for Windows, Mac and VM PCs (the code of src/ew/frame_v3b with the module settings changed at run time: window length, last reading day 18 Sep, 11 issues; an input a PC type does not
report is missing; the PC type is an input). Rows: one per PC per Saturday S of the variant's weeks up to W37 with 7+ days with readings in the input window [S-gap-span+1, S-gap]; label = a ticket of one of the
11 issues opened in [S, S+horizon); a PC whose only tickets in the window are of the 4 left-out device issues is dropped (neither case nor healthy); healthy rows: per Saturday and per number of reading days,
up to RMAX x the cases of the stratum, chosen by a salted hash (nested: ratio r keeps the first r x cases of the same order); weight = healthy PCs of the stratum / rows kept (cases 1).
No reading after Fri 18 Sep is read; the weekly rows read days up to Fri 11 Sep. Output: results/allpc_compare_v1/frame/<variant>/{rows,X_raw,tickets,elig}.parquet / open.npy.

Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/s2_frame.py <variant> [<variant> ...]      variants: base span14 span28 span14x span28x gap3 h14
"""
import hashlib
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import duckdb
import numpy as np
import pandas as pd
import yaml

from ew.frame_v3b import build as BU
from ew.frame_v3b import features as FE
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.improve.i8_mac import allpc_frame as AF

import common2 as K

ISS = yaml.safe_load((ROOT / "configs" / "issues_allpc.yaml").read_text())
ISSUES = list(ISS["issues"])
LEFT = list(ISS["left_out_device_issues"])
LAST_WEEK = 37
RMAX = 50
MIN_DAYS = 7
SALT = "allpc-compare-v1"
VARIANTS = {"base": dict(span=43, gap=1, horizon=7, first=22), "span14": dict(span=14, gap=1, horizon=7, first=22), "span28": dict(span=28, gap=1, horizon=7, first=22),
            "span14x": dict(span=14, gap=1, horizon=7, first=18), "span28x": dict(span=28, gap=1, horizon=7, first=20), "gap3": dict(span=43, gap=3, horizon=7, first=22), "h14": dict(span=43, gap=1, horizon=14, first=22)}


def vdir(name: str) -> Path:
    p = K.RES / "frame" / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def patch_settings(span: int, first: int, k: int):
    ST.SPAN = span
    ST.LAST_READ_DAY = K.LAST_READING_DAY
    FE.LAST_WEEK_FILE = 38
    ST.targets = lambda: ISSUES
    ST.fv()["first_week"] = first                # the lower bound of the change-count and fleet-statistics windows


def kept_columns() -> dict:
    t = pd.read_csv(ROOT / "results" / "frame_v3b" / "frame" / "gap1" / "inputs_table.csv")
    t = t[t["decision"] == "kept"]
    return {g: list(t.loc[t["group"] == g, "input"]) for g in ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE"]}


def history_names() -> list:
    k = len(ISSUES)
    names = []
    for w in (7, 28, 90):
        names += [f"hx_n{w}d__{i}" for i in range(k)]
    return names + [f"hx_days_since__{i}" for i in range(k)] + ["hx_days_since__any"] + [f"hx_open__{i}" for i in range(k)] + [f"hx_last_issue__{i}" for i in range(k)]


def column_groups() -> dict:
    kc = kept_columns()
    kc["HISTORY"] = history_names()
    kc["PLATFORM"] = ["pf_platform__mac", "pf_platform__vm"]
    return kc


def long_tickets(t: pd.DataFrame) -> pd.DataFrame:
    """One line per (ticket, issue it fits): pc, issue, opened, resolved, forever (the work is still open by the state)."""
    parts = []
    for i in range(len(ISSUES)):
        x = t[t[f"t{i}"]]
        parts.append(pd.DataFrame({"pc": x["pc"].to_numpy(), "issue": i, "opened": x["opened"].to_numpy(), "resolved": x["resolved"].to_numpy(), "forever": x["open_forever"].to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def eligible_rows(con, t: pd.DataFrame, spec: dict, log) -> pd.DataFrame:
    span, gap, horizon, first = spec["span"], spec["gap"], spec["horizon"], spec["first"]
    reg = con.execute(f"SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM' ELSE NULL END AS ptype FROM read_parquet('{K.REG}')").df()
    reg = reg.dropna()
    con.register("reg_df", reg)
    con.execute("CREATE OR REPLACE TEMP TABLE regw AS SELECT * FROM reg_df")
    lo = ST.window(ST.ref_day(first), gap)[0]
    hi = ST.window(ST.ref_day(LAST_WEEK), gap)[1]
    files = sorted(str(p) for p in (ROOT / "data" / "store" / "fleet" / "telemetry").glob("2026-W*.parquet") if int(p.stem[6:8]) <= 38)
    con.execute(f"CREATE OR REPLACE TEMP TABLE tdays AS SELECT DISTINCT t.pc_key, CAST(t.date AS DATE) AS day FROM read_parquet({files}) t JOIN regw r ON r.pc = t.pc_key "
                f"WHERE CAST(t.date AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'")
    tk = t[["pc", "opened"]].copy()
    tk["day"] = pd.to_datetime(tk["opened"]).dt.normalize()
    T = np.column_stack([t[f"t{i}"].to_numpy() for i in range(len(ISSUES))])
    X = np.column_stack([t[f"x{i}"].to_numpy() for i in range(len(LEFT))])
    tcols = [f"t{i}" for i in range(len(ISSUES))]
    tt = pd.DataFrame(T, columns=tcols)
    tt["any_left"] = X.any(1)
    tt["pc"] = t["pc"].to_numpy()
    tt["day"] = tk["day"].to_numpy()
    out = []
    for w in range(first, LAST_WEEK + 1):
        S = ST.ref_day(w)
        a, b = ST.window(S, gap)
        cov = con.execute(f"SELECT pc_key AS pc, count(*) AS days FROM tdays WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1 HAVING count(*) >= {MIN_DAYS}").df()
        cov = cov.merge(reg, on="pc").sort_values("pc", kind="mergesort").reset_index(drop=True)
        end = S + timedelta(days=horizon - 1)
        m = (tt["day"] >= S) & (tt["day"] <= end)
        g = tt[m].groupby("pc")[tcols + ["any_left"]].max()
        d = cov.merge(g, left_on="pc", right_index=True, how="left")
        for c in tcols + ["any_left"]:
            d[c] = d[c].fillna(False).astype(bool)
        d["case"] = d[tcols].any(axis=1)
        d["wk"], d["ref_day"] = w, S
        out.append(d)
        log(f"eligible {spec} W{w}: {len(d):,} PCs, cases {int(d['case'].sum()):,}")
    return pd.concat(out, ignore_index=True)


def sample_rows(el: pd.DataFrame) -> pd.DataFrame:
    """Cases and nested healthy rows; keeps rank / stratum sizes so that any ratio up to RMAX can be cut later."""
    rows = []
    for w, d in el.groupby("wk", sort=True):
        salt = f"{SALT}|{int(w)}"
        healthy = d[~d["case"] & ~d["any_left"]]
        keep = []
        n_case = d[d["case"]].groupby("days").size()
        for days_n, grp in healthy.groupby("days"):
            nc = int(n_case.get(days_n, 0))
            k = min(len(grp), RMAX * nc)
            if k <= 0:
                continue
            u = grp["pc"].map(lambda x: ST.salted_u(x, salt)).to_numpy()
            order = np.argsort(u, kind="mergesort")[:k]
            sel = grp.iloc[order].copy()
            sel["rank"] = np.arange(k)
            sel["n_heal_st"] = len(grp)
            sel["n_case_st"] = nc
            keep.append(sel)
        cases = d[d["case"]].copy()
        cases["rank"] = -1
        cases["n_heal_st"] = [int((healthy["days"] == x).sum()) for x in cases["days"]]
        cases["n_case_st"] = cases["days"].map(n_case)
        rows.append(pd.concat([cases] + keep, ignore_index=True))
    r = pd.concat(rows, ignore_index=True)
    r["label"] = r["case"].astype(int)
    for i in range(len(ISSUES)):
        r[f"t{i}"] = r[f"t{i}"].astype(int)
    r = r.rename(columns={"pc": "pc_key"})
    return r.sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True)


def build(name: str, log=K.log) -> None:
    spec = VARIANTS[name]
    d = vdir(name)
    if (d / "X_raw.parquet").exists():
        log(f"{name}: already built")
        return
    K.guard(f"frame {name}")
    t0 = time.time()
    patch_settings(spec["span"], spec["first"], len(ISSUES))
    t = pd.read_parquet(K.DATA / "tickets_p.parquet")
    t = t[~t["bulk_closed"]].reset_index(drop=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='14GB'; SET threads=8; SET temp_directory='{K.TMP}'; SET max_temp_directory_size='8GB'; SET preserve_insertion_order=false")
    if not (d / "rows.parquet").exists():
        el = eligible_rows(con, t, spec, log)
        stats = el.groupby("wk").agg(eligible=("pc", "size"), cases=("case", "sum")).reset_index()
        stats.to_csv(d / "saturday_counts.csv", index=False)
        rows = sample_rows(el)
        rows.drop(columns=["case", "any_left"]).to_parquet(d / "rows.parquet", index=False, compression="zstd")
        log(f"{name}: {len(rows):,} rows ({int(rows['label'].sum()):,} cases, up to {RMAX} healthy per case); {time.time() - t0:.0f} s")
    rows = pd.read_parquet(d / "rows.parquet")
    # tickets for scoring (a ticket of the 11 issues on the Saturday(s) whose label window holds it)
    T = np.column_stack([t[f"t{i}"].to_numpy() for i in range(len(ISSUES))])
    tm = t[T.any(1)].reset_index(drop=True)
    key = pd.Series(np.arange(len(rows)), index=pd.MultiIndex.from_arrays([rows["pc_key"], pd.to_datetime(rows["ref_day"])]))
    key = key[~key.index.duplicated()]
    day = pd.to_datetime(tm["opened"]).dt.normalize()
    parts = []
    for back in range(0, spec["horizon"], 7):
        Sd = day - pd.to_timedelta((day.dt.dayofweek + 2) % 7, unit="D") - pd.Timedelta(days=back)
        idx = pd.MultiIndex.from_arrays([tm["pc"], Sd])
        r = key.reindex(idx).to_numpy()
        part = pd.DataFrame({"pc": tm["pc"].to_numpy(), "S": Sd.to_numpy(), "row": np.where(np.isnan(r), -1, r).astype(int), "hours": tm["h"].to_numpy(dtype=float), "ptype": tm["ptype"].to_numpy()})
        for i in range(len(ISSUES)):
            part[f"t{i}"] = tm[f"t{i}"].to_numpy()
        parts.append(part)
    tick = pd.concat(parts, ignore_index=True)
    tick["wk"] = pd.to_datetime(tick["S"]).dt.isocalendar().week.astype(int)
    tick = tick[(tick["wk"] >= spec["first"]) & (tick["wk"] <= LAST_WEEK)].reset_index(drop=True)
    tick.to_parquet(d / "tickets.parquet", index=False)
    # open issues at S
    L = long_tickets(t)
    open_m = SC.open_matrix(rows.rename(columns={}), L.assign(forever=L["forever"]))
    np.save(d / "open.npy", open_m)
    # inputs
    cols = BU.source_columns()
    caps = BU.top_process_caps(duckdb.connect())["caps"] if False else __import__("json").loads((ST.frame_dir() / "top_process_caps.json").read_text())["caps"]
    b = FE.Builder(con, cols, caps, K.RES / "frame" / "daystats", spec["gap"])
    (K.RES / "frame" / "daystats").mkdir(parents=True, exist_ok=True)
    groups = column_groups()
    log(f"{name}: building reading summaries for {len(rows):,} rows")
    out = b.build(rows, ("CORE", "EVENTS", "NEW"), variants=("raw",), log=lambda m: None)["raw"]
    log(f"{name}: static inputs ({time.time() - t0:.0f} s)")
    chg = SC.change_counts(rows, spec["gap"], con)
    pres = SC.presence(rows, spec["gap"], con)
    hist = SC.history(rows, L)
    r0 = rows.reset_index(drop=True)
    pcols = [c for c in groups["PROFILE"]]
    prof = pd.concat([AF.style_profile(r0, pcols), SC.device_extra_profile(con, r0, spec["gap"]).reset_index(drop=True), SC.has_battery_reading(con, r0, spec["gap"]).reset_index(drop=True)], axis=1)
    data = pd.concat([out["CORE"], out["EVENTS"], out["NEW"], chg, pres, prof, hist], axis=1)
    want = groups["CORE"] + groups["EVENTS"] + groups["NEW"] + groups["PRESENCE"] + groups["PROFILE"] + groups["HISTORY"]
    Xd = pd.DataFrame({c: (data[c].to_numpy(np.float32) if c in data.columns else np.full(len(r0), np.nan, np.float32)) for c in want})
    ptype = pd.read_parquet(K.REG, columns=["pc_key", "exclusion"]).drop_duplicates("pc_key").set_index("pc_key")["exclusion"].reindex(r0["pc_key"]).to_numpy()
    Xd["pf_platform__mac"] = (ptype == "Mac").astype(np.float32)
    Xd["pf_platform__vm"] = (ptype == "virtual machine").astype(np.float32)
    Xd.to_parquet(d / "X_raw.parquet", index=False, compression="zstd")
    (d / "columns.json").write_text(json.dumps({"groups": groups, "n_columns": int(Xd.shape[1])}))
    log(f"{name}: inputs {Xd.shape[1]} columns x {len(Xd):,} rows built in {time.time() - t0:.0f} s; free disk {K.free_gb():.1f} GB")


if __name__ == "__main__":
    for v in sys.argv[1:]:
        build(v)
