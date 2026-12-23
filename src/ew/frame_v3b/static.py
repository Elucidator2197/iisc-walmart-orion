"""The inputs that are not daily reading summaries: PROFILE (what kind of PC it is, with the flag pf_has_battery_reading), HISTORY (ticket history before S), and the driver and application history (the presence flags are the group PRESENCE, the change counts stay in NEW)
(days with a change, number of changes, presence of each top-100 name).

PROFILE (known on the alert day): hardware model (one-hot of the 30 most common, rest 'other'), chassis type, device role, manufacturer, OS version (Windows 11 / 10, Enterprise / Pro),
all from the registry; days since first seen, RAM size and store PC or not from the last row of the D3 device table on or before the window end.
HISTORY (P tickets opened before S only): tickets of each of the 8 issues in the previous 7, 28 and 90 days; days since the last ticket of each issue and of any (capped at 365, none = 366);
a ticket of each issue open at S; the issue of the last ticket (one-hot).
Presence: the 100 most common application and driver names, the flag of the last full ISO week before the window end (as the add-on tables of the project do). The driver names of the
12-week session-1 table (to W30) are mapped to the ranks of the local table (W31 on) by name; the 5 names that are not in the session-1 list are missing before W31.
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Dict, List

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as ST

OPEN_STATES = {"Assigned", "Pending", "Work in Progress"}


# ------------------------------------------------------------------------------------------------ PROFILE
def _os_class(s: str) -> str:
    s = str(s)
    for k, v in (("Windows 11 Enterprise", "win11_ent"), ("Windows 10 Enterprise", "win10_ent"), ("Windows 11 Pro", "win11_pro"), ("Windows 10 Pro", "win10_pro")):
        if s == k:
            return v
    if "Windows 11" in s:
        return "win11_other"
    if "Windows 10" in s:
        return "win10_other"
    return "other"


def registry_profile() -> pd.DataFrame:
    """Static profile of every registry-population PC: one-hot columns pf_*; index pc_key."""
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population", "model", "manufacturer", "chassis_type", "operating_system", "device_role_type"])
    reg = reg[reg["in_population"]].drop_duplicates("pc_key").set_index("pc_key")
    out = pd.DataFrame(index=reg.index)
    top_models = reg["model"].astype(str).value_counts().head(30).index
    m = reg["model"].astype(str).where(reg["model"].astype(str).isin(top_models), "other_model")
    for v in sorted(m.unique()):
        out[f"pf_model__{v}"] = (m == v).astype(np.float32)
    for col, key, k in (("manufacturer", "mfr", 6), ("chassis_type", "chassis", 9), ("device_role_type", "role", 6)):
        s = reg[col].astype(str)
        top = s.value_counts().head(k).index
        s = s.where(s.isin(top), "other")
        for v in sorted(s.unique()):
            out[f"pf_{key}__{v}"] = (s == v).astype(np.float32)
    o = reg["operating_system"].map(_os_class)
    for v in sorted(o.unique()):
        out[f"pf_os__{v}"] = (o == v).astype(np.float32)
    return out


def device_extra_profile(con, rows: pd.DataFrame, gap: int, chunk: int = 60000) -> pd.DataFrame:
    """days since first seen, RAM (GB) and store-PC flag at S from the last D3 device-table row in the window."""
    files = sorted(str(p) for p in (paths.get_fleet_store() / "extra" / "d3_device_extra__device_extra_daily").glob("2026-W*.parquet") if int(p.stem[6:8]) <= ST.LAST_READ_WEEK)
    out = pd.DataFrame({"pf_first_seen_days": np.nan, "pf_ram_gb": np.nan, "pf_store_pc": np.nan}, index=rows.index, dtype="float64")
    c2 = duckdb.connect()
    cols = {f: {r[0] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()} for f in files}
    c2.close()
    for S, idx in rows.groupby("ref_day").groups.items():
        S = pd.Timestamp(S)
        a, end = ST.window(S, gap)
        wk_lo, wk_hi = a.isocalendar()[1], end.isocalendar()[1]
        fs = [f for f in files if wk_lo - 1 <= int(f.split("2026-W")[1][:2]) <= wk_hi + 1]
        parts = []
        for f in fs:
            c = cols[f]
            fsn = 'try_cast(first_seen_days_ago AS DOUBLE)' if "first_seen_days_ago" in c else "CAST(NULL AS DOUBLE)"
            ram = 'try_cast(os_available_ram_gb AS DOUBLE)' if "os_available_ram_gb" in c else "CAST(NULL AS DOUBLE)"
            role = 'CAST(provisioning_role AS VARCHAR)' if "provisioning_role" in c else "CAST(NULL AS VARCHAR)"
            parts.append(f"SELECT t.pc_key, CAST(t.date AS DATE) AS d, {fsn} AS fs, {ram} AS ram, {role} AS role FROM read_parquet('{f}') t JOIN pcs p USING (pc_key) "
                         f"WHERE CAST(t.date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{end.date()}'")
        idx = np.asarray(idx)
        for c0 in range(0, len(idx), chunk):
            sel = idx[c0:c0 + chunk]
            pcs = pd.DataFrame({"pc_key": rows.loc[sel, "pc_key"].to_numpy()})
            con.register("pcs_df", pcs)
            con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT DISTINCT * FROM pcs_df")
            if not parts:
                continue
            q = " UNION ALL ".join(parts)
            d = con.execute(f"SELECT pc_key, max(d) AS d, arg_max(fs, d) FILTER (WHERE fs IS NOT NULL) AS fs, arg_max(fs_d, d) AS fs_d, arg_max(ram, d) FILTER (WHERE ram IS NOT NULL) AS ram, "
                            f"arg_max(role, d) FILTER (WHERE role IS NOT NULL) AS role FROM (SELECT *, d AS fs_d FROM ({q})) GROUP BY pc_key").df().set_index("pc_key")
            j = d.reindex(rows.loc[sel, "pc_key"].to_numpy())
            lag = (S - pd.to_datetime(j["d"])).dt.days.to_numpy(dtype=float)
            out.loc[sel, "pf_first_seen_days"] = j["fs"].to_numpy(dtype=float) + lag
            out.loc[sel, "pf_ram_gb"] = j["ram"].to_numpy(dtype=float)
            role = j["role"].astype("object")
            known = role.notna() & (role != "not available in tanium")
            out.loc[sel, "pf_store_pc"] = np.where(known, role.fillna("").str.contains(".store.", regex=False).astype(float), np.nan)
    return out


def has_battery_reading(con, rows: pd.DataFrame, gap: int) -> pd.Series:
    """pf_has_battery_reading: 1 when the PC has a battery reading (battery health or cycle count, the no-reading markers and the impossible values excluded) on a day on or before the end of the input window (known on the
    alert day), else 0. Desktops and mini PCs have none: the old tables held the marker -99999 read as 99999 for them, which made the battery columns a hidden "no battery" flag."""
    import glob
    fs = sorted(f for g in cfg_battery_globs() for f in glob.glob(str(paths.get_root() / g)) if int(f.split("2026-W")[1][:2]) <= ST.LAST_READ_WEEK)
    from ew.frame_v3b.features import num
    v = lambda c: num(c, c)                    # the markers and the impossible values (health above 120, cycles 65535) are no reading
    first = con.execute(f"SELECT pc_key, min(CAST(date AS DATE)) AS d FROM read_parquet({fs}, union_by_name=true) WHERE CAST(date AS DATE) <= DATE '{ST.LAST_READ_DAY.date()}' "
                        f"AND ({v('bat_cycles')} IS NOT NULL OR {v('bat_health_pct')} IS NOT NULL) GROUP BY pc_key").df().set_index("pc_key")["d"]
    first = pd.to_datetime(rows["pc_key"].map(first)).reset_index(drop=True)
    end = (pd.to_datetime(rows["ref_day"]) - pd.Timedelta(days=int(gap))).reset_index(drop=True)
    return (first <= end).astype(np.float32).rename("pf_has_battery_reading")


def cfg_battery_globs():
    return ST.fv()["sources"]["new"]["battery"]["globs"]


def profile(con, rows: pd.DataFrame, gap: int) -> pd.DataFrame:
    reg = registry_profile()
    base = reg.reindex(rows["pc_key"].to_numpy()).reset_index(drop=True)
    dev = device_extra_profile(con, rows.reset_index(drop=True), gap)
    return pd.concat([base.astype(np.float32), dev.astype(np.float32), has_battery_reading(con, rows.reset_index(drop=True), gap)], axis=1)


# ------------------------------------------------------------------------------------------------ HISTORY (tickets before S)
def open_forever_path():
    p = ST.result_dir() / "tickets"
    p.mkdir(parents=True, exist_ok=True)
    return p / "open_forever_tk.json"


def open_forever(P: pd.DataFrame) -> set:
    """Salted ids of P tickets with no resolved time whose state says the work is still open (Assigned, Pending, Work in Progress); cached."""
    f = open_forever_path()
    if f.exists():
        return set(json.loads(f.read_text()))
    from ew.issue_b import measure_v3 as M3
    s = M3.open_forever_set(P)
    f.write_text(json.dumps(sorted(s)))
    return s


def target_tickets(P: pd.DataFrame) -> pd.DataFrame:
    t = P[P["any_target"]].copy()
    t["opened"] = pd.to_datetime(t["opened"])
    t["resolved"] = pd.to_datetime(t["resolved"])
    return t


def long_tickets(P: pd.DataFrame, forever: set) -> pd.DataFrame:
    """One line per (ticket, issue it fits): pc, issue index, opened, open_until (resolved time; NaT = still open or unknown), open_forever."""
    t = target_tickets(P)
    k = len(ST.targets())
    parts = []
    for i in range(k):
        x = t[t[f"t{i}"].astype(bool)]
        parts.append(pd.DataFrame({"pc": x["pc"].to_numpy(), "issue": i, "opened": x["opened"].to_numpy(), "resolved": x["resolved"].to_numpy(), "forever": x["tk"].isin(forever).to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def open_at_S(L: pd.DataFrame, S: pd.Timestamp) -> pd.DataFrame:
    """Lines of the long table that are open at S: opened before S and (resolved after S, or never resolved and open by state)."""
    op = L["opened"] < S
    return L[op & (((L["resolved"] > S)) | (L["resolved"].isna() & L["forever"]))]


def history(rows: pd.DataFrame, L: pd.DataFrame) -> pd.DataFrame:
    """The HISTORY inputs of the rows (pc_key, ref_day)."""
    k = len(ST.targets())
    names: List[str] = []
    for w in (7, 28, 90):
        names += [f"hx_n{w}d__{i}" for i in range(k)]
    names += [f"hx_days_since__{i}" for i in range(k)] + ["hx_days_since__any"] + [f"hx_open__{i}" for i in range(k)] + [f"hx_last_issue__{i}" for i in range(k)]
    out = np.zeros((len(rows), len(names)), dtype=np.float32)
    pos = {n: j for j, n in enumerate(names)}
    rows = rows.reset_index(drop=True)
    for S, idx in rows.groupby("ref_day").groups.items():
        S = pd.Timestamp(S)
        idx = np.asarray(idx)
        before = L[L["opened"] < S]
        pcs = rows.loc[idx, "pc_key"].to_numpy()
        base = pd.Series(np.arange(len(idx)), index=pcs)
        sub = before[before["pc"].isin(set(pcs))]
        out[np.ix_(idx, [pos[n] for n in names if n.startswith("hx_days_since")])] = 366.0
        if len(sub):
            for w in (7, 28, 90):
                s = sub[sub["opened"] >= S - timedelta(days=w)]
                if len(s):
                    c = s.groupby(["pc", "issue"]).size()
                    r = base.reindex(c.index.get_level_values(0)).to_numpy()
                    out[idx[r], [pos[f"hx_n{w}d__{i}"] for i in c.index.get_level_values(1)]] = c.to_numpy()
            last = sub.groupby(["pc", "issue"])["opened"].max()
            r = base.reindex(last.index.get_level_values(0)).to_numpy()
            ds = np.minimum((S.to_datetime64() - last.to_numpy()).astype("timedelta64[s]").astype(float) / 86400, 365.0)
            out[idx[r], [pos[f"hx_days_since__{i}"] for i in last.index.get_level_values(1)]] = ds
            anyl = sub.groupby("pc")["opened"].max()
            r = base.reindex(anyl.index).to_numpy()
            out[idx[r], pos["hx_days_since__any"]] = np.minimum((S.to_datetime64() - anyl.to_numpy()).astype("timedelta64[s]").astype(float) / 86400, 365.0)
            # the issue of the last ticket (ties: the lowest issue index)
            lt = sub.sort_values(["opened", "issue"], ascending=[True, False]).groupby("pc").tail(1)
            r = base.reindex(lt["pc"]).to_numpy()
            out[idx[r], [pos[f"hx_last_issue__{i}"] for i in lt["issue"]]] = 1.0
        o = open_at_S(L[L["pc"].isin(set(pcs))], S)
        if len(o):
            c = o.groupby(["pc", "issue"]).size()
            r = base.reindex(c.index.get_level_values(0)).to_numpy()
            out[idx[r], [pos[f"hx_open__{i}"] for i in c.index.get_level_values(1)]] = 1.0
    return pd.DataFrame(out, columns=names)


def open_matrix(rows: pd.DataFrame, L: pd.DataFrame) -> np.ndarray:
    """[rows, 8] bool: the PC has a ticket of the issue open at S (these issues are not offered)."""
    k = len(ST.targets())
    rows = rows.reset_index(drop=True)
    out = np.zeros((len(rows), k), dtype=bool)
    for S, idx in rows.groupby("ref_day").groups.items():
        idx = np.asarray(idx)
        o = open_at_S(L, pd.Timestamp(S))
        if not len(o):
            continue
        key = pd.Series(np.arange(len(idx)), index=rows.loc[idx, "pc_key"].to_numpy())
        key = key[~key.index.duplicated()]
        c = o.drop_duplicates(["pc", "issue"])
        r = key.reindex(c["pc"]).to_numpy()
        ok = ~np.isnan(r)
        out[idx[r[ok].astype(int)], c["issue"].to_numpy()[ok]] = True
    return out


# ------------------------------------------------------------------------------------------------ driver and application history of the NEW group
def _safe_week(end: pd.Timestamp) -> str:
    sunday = end - timedelta(days=(end.weekday() + 1) % 7)
    iso = sunday.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def host_map() -> pd.Series:
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "host", "ambiguous"])
    ok = reg[~reg["ambiguous"].astype(bool)]
    n = ok.groupby("host")["pc_key"].nunique()
    return ok[ok["host"].isin(n[n == 1].index)].drop_duplicates("host").set_index("host")["pc_key"]


def top_names() -> Dict[str, Dict[int, str]]:
    base = paths.get_root() / "data" / "incoming" / "fleet_names"
    return {k: {d["rank"]: d["name"] for d in json.load(open(base / f"{k}_top_names.json"))} for k in ("apps", "drivers")}


def presence(rows: pd.DataFrame, gap: int, con) -> pd.DataFrame:
    """pr_apps__r1..r100 and pr_drivers__r1..r100 (1 present, 0 absent, missing when the PC has no presence row of that week)."""
    rows = rows.reset_index(drop=True)
    tn = top_names()
    f1 = paths.get_root() / "data" / "features"
    out = {}
    for kind in ("apps", "drivers"):
        out[kind] = np.full((len(rows), 100), np.nan, dtype=np.float32)
    safe = np.array([_safe_week(ST.window(pd.Timestamp(S), gap)[1]) for S in rows["ref_day"]])
    need = pd.DataFrame({"pc_key": rows["pc_key"].to_numpy(), "week": safe, "i": np.arange(len(rows))})
    con.register("need_df", need)
    con.execute("CREATE OR REPLACE TEMP TABLE need AS SELECT * FROM need_df")
    # applications: session-2 table (ranks are the local ranks)
    a = con.execute(f"SELECT n.i, p.ranks FROM need n JOIN read_parquet('{f1 / 'backfill_vpn2_tables' / 'apps_presence.parquet'}') p ON p.pc_key = n.pc_key AND p.week = n.week").df()
    for i, r in zip(a["i"], a["ranks"]):
        out["apps"][i, :] = 0.0
        for x in str(r).split(","):
            if x.strip().isdigit() and 1 <= int(x) <= 100:
                out["apps"][i, int(x) - 1] = 1.0
    # drivers: session-1 table (its own rank list, to W30) mapped to the local ranks by name, then the local table (W31 on)
    v1 = pd.read_parquet(f1 / "backfill_vpn1_tables" / "drivers_top_names.parquet")
    local_rank = {n: r for r, n in tn["drivers"].items()}
    v1_to_local = {int(r): local_rank.get(n) for r, n in zip(v1["rank"], v1["name"])}
    in_v1 = set(v for v in v1_to_local.values() if v)
    d1 = con.execute(f"SELECT n.i, p.ranks FROM need n JOIN read_parquet('{f1 / 'backfill_vpn1_tables' / 'drivers_presence.parquet'}') p ON p.pc_key = n.pc_key AND p.week = n.week").df()
    for i, r in zip(d1["i"], d1["ranks"]):
        row = out["drivers"][i]
        for lr in in_v1:
            row[lr - 1] = 0.0
        for x in str(r).split(","):
            if x.strip().isdigit() and v1_to_local.get(int(x)):
                row[v1_to_local[int(x)] - 1] = 1.0
    hk = host_map()
    pl = pd.read_parquet(paths.get_root() / "data" / "incoming" / "fleet_names" / "drivers_presence.parquet")
    pl = pl[pl["week"] <= f"2026-W{ST.LAST_READ_WEEK:02d}"]
    pl["pc_key"] = pl["host"].map(hk)
    pl = pl.dropna(subset=["pc_key"]).drop_duplicates(["pc_key", "week"]).drop(columns="host")
    m = need.merge(pl, on=["pc_key", "week"], how="inner")
    if len(m):
        cols = [f"r{i}" for i in range(1, 101)]
        out["drivers"][m["i"].to_numpy()] = np.nan_to_num(m[cols].to_numpy(float), nan=0.0).astype(np.float32)
    cols = [f"pr_apps__r{i}" for i in range(1, 101)] + [f"pr_drivers__r{i}" for i in range(1, 101)]
    return pd.DataFrame(np.concatenate([out["apps"], out["drivers"]], axis=1), columns=cols)


def change_counts(rows: pd.DataFrame, gap: int, con) -> pd.DataFrame:
    """hc_apps_* and hc_drivers_*: days with a change, names changed (sum over days), the largest day, in the 43-day window; 0 when no change day, missing when the table does not cover the window at all
    (drivers: session-1 table to 26 Jul, local table from 28 Jul)."""
    rows = rows.reset_index(drop=True)
    f1 = paths.get_root() / "data" / "features"
    base = paths.get_root() / "data" / "incoming" / "fleet_names"
    hk = host_map()
    names = ["hc_apps_days", "hc_apps_names", "hc_apps_maxday", "hc_drivers_days", "hc_drivers_names", "hc_drivers_maxday"]
    out = np.zeros((len(rows), len(names)), dtype=np.float32)
    lo = ST.window(ST.ref_day(int(ST.fv()["first_week"])), 3)[0]
    hi = ST.LAST_READ_DAY
    for kind, srcs in (("apps", [f1 / "backfill_vpn2_tables" / "apps_changes.parquet"]), ("drivers", [f1 / "backfill_vpn1_tables" / "drivers_changes.parquet", base / "drivers_changes.parquet"])):
        ch = []
        for s in srcs:
            d = con.execute(f"SELECT {'pc_key' if 'features' in str(s) else 'host'} AS k, CAST(date AS DATE) AS day, length(changed_names) - length(replace(changed_names, '|', '')) + 1 AS n "
                            f"FROM read_parquet('{s}') WHERE CAST(date AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{hi.date()}'").df()
            if "features" not in str(s):
                d["k"] = d["k"].map(hk)
                d = d.dropna(subset=["k"])
            ch.append(d.rename(columns={"k": "pc_key"}))
        C = pd.concat(ch, ignore_index=True).groupby(["pc_key", "day"], as_index=False)["n"].sum()
        for S, idx in rows.groupby("ref_day").groups.items():
            a, end = ST.window(pd.Timestamp(S), gap)
            idx = np.asarray(idx)
            c = C[(C["day"] >= a) & (C["day"] <= end) & C["pc_key"].isin(set(rows.loc[idx, "pc_key"]))]
            g = c.groupby("pc_key")["n"].agg(["count", "sum", "max"])
            key = pd.Series(np.arange(len(idx)), index=rows.loc[idx, "pc_key"].to_numpy())
            key = key[~key.index.duplicated()]
            r = key.reindex(g.index).to_numpy().astype(int)
            j0 = 0 if kind == "apps" else 3
            out[idx[r], j0], out[idx[r], j0 + 1], out[idx[r], j0 + 2] = g["count"].to_numpy(), g["sum"].to_numpy(), g["max"].to_numpy()
    return pd.DataFrame(out, columns=names)
