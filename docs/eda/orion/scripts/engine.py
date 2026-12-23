"""Profiling engine used by 11_store_tables.py and 12_raw_tables.py (read only).

A table is profiled from two inputs inside a DuckDB connection:
  * `daily`  (full data): one row per (pcid, day) with `n` = rows that PC-day has in the table  -> coverage (items 0b, 1)
  * `s`      (1-in-20 PC sample, all columns): pcid, day, data columns                           -> items 2 to 7
The PC id is a salted pc_key (store tables) or the normalised short host (raw tables). `rg` is the registry table
(pc_key, host, in_sample, os_group, model, chassis_type, store_pc, ...). Every result is written as a small csv part into
SCR/parts/<table>/ ; 19_assemble.py joins the parts into docs/eda/orion/. Nothing here writes a PC name, serial, user or text value.
"""
import os, re
import numpy as np, pandas as pd
from common import *

PARTS = SCR + "parts/"
PCT_NAME = re.compile(r"(pct|percent|util|utili[sz]ation|_rate$)", re.I)
TEXTY = re.compile(r"(message|evidence|status_message|additional_data|custom_tags|user|serial|computer_id|computer_name|host|fqdn|ip|dns|gateway|ts$|_date$)", re.I)
QS = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]


def part(table, name, df):
    os.makedirs(PARTS + table, exist_ok=True)
    df.insert(0, "table", table) if "table" not in df.columns else None
    df.to_csv(PARTS + table + f"/{name}.csv", index=False)


def coverage(con, table, n_registry, reg_key):
    """From `daily`: weekly rows, distinct PCs, share of registry PCs, days per PC, plus the table summary (first/last day, weeks without rows)."""
    wk = week_of("day")
    w = con.execute(f"""SELECT {wk} AS week, sum(n) AS rows, count(DISTINCT pcid) AS distinct_pcs, count(*) AS pc_days,
                              count(DISTINCT CASE WHEN in_reg THEN pcid END) AS registry_pcs, count(DISTINCT day) AS days_with_rows
                        FROM daily GROUP BY 1 ORDER BY 1""").df()
    w["days_per_pc"] = w["pc_days"] / w["distinct_pcs"]
    w["share_of_registry_pcs_reporting"] = w["registry_pcs"] / n_registry
    part(table, "coverage_weekly", w)
    first, last = con.execute("SELECT min(day), max(day) FROM daily").fetchone()
    allw = pd.period_range(first, last, freq="W") if first else []
    have = set(w["week"])
    iso = lambda d: f"{d.isocalendar()[0]}-W{d.isocalendar()[1]:02d}"
    seq = sorted({iso(d.start_time) for d in allw}) if len(allw) else []
    miss = [x for x in seq if x not in have]
    tot = con.execute("SELECT sum(n), count(DISTINCT pcid), count(*) FROM daily").fetchone()
    # PC-level gaps: PCs whose own first-last span holds a week without a row
    g = con.execute(f"""WITH x AS (SELECT pcid, {wk} AS w FROM daily GROUP BY 1,2), y AS (SELECT pcid, min(w) a, max(w) b, count(*) k FROM x GROUP BY 1)
                        SELECT count(*), sum((CAST(substr(b,7,2) AS INT) - CAST(substr(a,7,2) AS INT) + 1 > k)::INT) FROM y WHERE substr(a,1,4)=substr(b,1,4)""").fetchone()
    part(table, "coverage_summary", pd.DataFrame([dict(first_day=first, last_day=last, rows=tot[0], distinct_pcs=tot[1], pc_days=tot[2], weeks_between=len(seq), weeks_without_rows=len(miss),
                                                      weeks_without_rows_list=" ".join(miss), pcs_checked_for_week_gaps=g[0], pcs_with_a_week_gap=g[1])]))


def numeric_view(con, table):
    """View `v` over `s`: numeric columns (native numeric, or text where >=95% of non-empty values cast to DOUBLE) become DOUBLE. Returns (numeric cols, other cols, dtype map)."""
    desc = con.execute("DESCRIBE s").df()
    types = dict(zip(desc["column_name"], desc["column_type"]))
    num, oth, sel = [], [], []
    for c, t in types.items():
        if c in ("pcid", "day"):
            continue
        if re.match(r"(TINY|SMALL|BIG|U?INTEGER|DOUBLE|FLOAT|DECIMAL|HUGEINT|UBIGINT|USMALLINT|UTINYINT)", t.upper()):
            num.append(c); sel.append(f"CAST({qi(c)} AS DOUBLE) AS {qi(c)}")
        elif t.upper().startswith(("VARCHAR", "JSON")) and not TEXTY.search(c):   # some store text columns carry a JSON logical type
            miss = "('', '[no results]', 'n/a', 'nan', 'no data', 'none', 'null')"   # the project's missing-value tokens (configs/data.yaml _MISSING)
            r = con.execute(f"SELECT count(*) FILTER (WHERE lower(trim({qi(c)})) NOT IN {miss}), count(*) FILTER (WHERE try_cast({qi(c)} AS DOUBLE) IS NOT NULL) FROM s").fetchone()
            if r[0] and r[1] / r[0] >= 0.95:
                num.append(c); sel.append(f"try_cast({qi(c)} AS DOUBLE) AS {qi(c)}"); types[c] = "VARCHAR (numeric text)"
            else:
                oth.append(c); sel.append(qi(c))
        else:
            oth.append(c); sel.append(qi(c))
    con.execute(f"CREATE OR REPLACE VIEW v AS SELECT pcid, day, {week_of('day')} AS wk, {', '.join(sel)} FROM s")
    return num, oth, types


def chunks(xs, k):
    for i in range(0, len(xs), k):
        yield xs[i:i + k]


def column_stats(con, table, num, oth, types):
    rows, wrows = [], []
    for ch in chunks(num, 12):
        sel = []
        for c in ch:
            q = qi(c)
            sel += [f"count({q}) AS nn__{c}", f"count(*) FILTER (WHERE {q}=0) AS z__{c}", f"min({q}) AS mn__{c}", f"max({q}) AS mx__{c}", f"avg({q}) AS av__{c}", f"stddev_pop(CASE WHEN abs({q}) < 1e100 THEN {q} END) AS sd__{c}", f"count(*) FILTER (WHERE abs({q}) > 1e12) AS huge__{c}",
                    f"count(*) FILTER (WHERE {q}<0) AS neg__{c}", f"count(*) FILTER (WHERE {q}>100) AS gt100__{c}", f"approx_count_distinct({q}) AS dc__{c}"]
            sel += [f"quantile_cont({q}, {p}) AS q{int(p*100):02d}__{c}" for p in QS]
        r = con.execute("SELECT count(*) AS n, " + ", ".join(sel) + " FROM v").df().iloc[0]
        n = int(r["n"])
        for c in ch:
            g = lambda k: r[f"{k}__{c}"]
            nn = int(g("nn"))
            rows.append(dict(column=c, type=types[c], kind="numeric", rows_sample=n, share_empty=1 - nn / n if n else np.nan, share_zero=(g("z") / nn) if nn else np.nan, min=g("mn"), p01=g("q01"), p05=g("q05"), p25=g("q25"),
                             p50=g("q50"), p75=g("q75"), p95=g("q95"), p99=g("q99"), max=g("mx"), mean=g("av"), sd=g("sd"), distinct_approx=g("dc"),
                             negatives=int(g("neg")), above_100=int(g("gt100")), abs_above_1e12=int(g("huge")), all_empty=nn == 0, constant=bool(nn > 0 and g("dc") <= 1)))
        # weekly empty / zero / median / p95
        sel = []
        for c in ch:
            q = qi(c)
            sel += [f"count({q}) AS nn__{c}", f"count(*) FILTER (WHERE {q}=0) AS z__{c}", f"quantile_cont({q}, 0.5) AS med__{c}", f"quantile_cont({q}, 0.95) AS p95__{c}", f"avg({q}) AS av__{c}"]
        w = con.execute("SELECT wk, count(*) AS n, " + ", ".join(sel) + " FROM v GROUP BY wk ORDER BY wk").df()
        for c in ch:
            wrows.append(pd.DataFrame(dict(column=c, week=w["wk"], rows_sample=w["n"], share_empty=1 - w[f"nn__{c}"] / w["n"], share_zero=w[f"z__{c}"] / w[f"nn__{c}"].replace(0, np.nan),
                                           median=w[f"med__{c}"], p95=w[f"p95__{c}"], mean=w[f"av__{c}"], nonempty=w[f"nn__{c}"])))
    for c in oth:
        q = qi(c)
        r = con.execute(f"SELECT count(*), count(*) FILTER (WHERE {q} IS NULL OR lower(trim(CAST({q} AS VARCHAR))) IN ('', '[no results]', 'n/a', 'nan', 'no data', 'none', 'null')), approx_count_distinct({q}) FROM v").fetchone()
        rows.append(dict(column=c, type=types[c], kind="text / category", rows_sample=r[0], share_empty=r[1] / r[0] if r[0] else np.nan, distinct_approx=r[2], all_empty=r[1] == r[0], constant=r[2] <= 1))
    cs = pd.DataFrame(rows)
    # frozen columns per PC: share of PCs (>=10 non-empty days) whose value never changes
    fz = {}
    for ch in chunks(num, 12):
        sel = ", ".join(f"(max({qi(c)}) - min({qi(c)})) AS sd__{c}, count({qi(c)}) AS n__{c}" for c in ch)
        d = con.execute(f"SELECT pcid, {sel} FROM v GROUP BY pcid").df()
        for c in ch:
            ok = d[f"n__{c}"] >= 10
            fz[c] = float((d.loc[ok, f"sd__{c}"] == 0).mean()) if ok.any() else np.nan
    cs["share_pcs_frozen"] = cs["column"].map(fz)
    cs["pct_name_above_100"] = [bool(PCT_NAME.search(c) and (a or 0) > 0) for c, a in zip(cs["column"], cs.get("above_100", pd.Series(0, index=cs.index)))]
    part(table, "column_stats", cs)
    part(table, "column_weekly", pd.concat(wrows) if wrows else pd.DataFrame(columns=["column", "week"]))
    return cs, (pd.concat(wrows) if wrows else pd.DataFrame())


def drift(table, wk):
    """Weekly median / p95 per numeric column and jumps larger than 3 SD of the week-to-week change (needs >=200 non-empty sample rows in both weeks)."""
    out = []
    if wk.empty:
        part(table, "drift_jumps", pd.DataFrame(columns=["column", "stat", "week", "previous_week", "value", "previous_value", "change", "sd_of_change", "z"])); return
    for c, g in wk.groupby("column"):
        g = g.sort_values("week")
        for stat in ("median", "p95"):
            x = g[["week", stat, "nonempty"]].dropna()
            x = x[x["nonempty"] >= 200]
            if len(x) < 6:
                continue
            d = x[stat].diff()
            sd = d.std()
            if not sd or np.isnan(sd) or sd == 0:
                continue
            z = d / sd
            for i in np.where(z.abs() > 3)[0]:
                out.append(dict(column=c, stat=stat, week=x["week"].iloc[i], previous_week=x["week"].iloc[i - 1], value=x[stat].iloc[i], previous_value=x[stat].iloc[i - 1], change=d.iloc[i], sd_of_change=sd, z=z.iloc[i]))
    part(table, "drift_jumps", pd.DataFrame(out, columns=["column", "stat", "week", "previous_week", "value", "previous_value", "change", "sd_of_change", "z"]))
    part(table, "drift_weekly", wk[["column", "week", "median", "p95", "nonempty"]].copy())


def groups(con, table, num, key_kind):
    """Item 4: statistics by registry groups (OS group, model, chassis, store vs non-store); top 10 values each."""
    key = "pc_key" if key_kind == "pc_key" else "host"
    con.execute(f"CREATE OR REPLACE TEMP VIEW vg AS SELECT v.*, rg.os_group, rg.model, rg.chassis_type, CASE WHEN rg.store_pc THEN 'store' ELSE 'non-store' END AS store_flag FROM v LEFT JOIN rg ON v.pcid = rg.{key}")
    cols = [c for c in num][:80]
    res = []
    for gcol in ("os_group", "model", "chassis_type", "store_flag"):
        top = con.execute(f"SELECT {gcol} FROM vg WHERE {gcol} IS NOT NULL GROUP BY 1 ORDER BY count(*) DESC LIMIT 10").df()[gcol].tolist()
        if not top:
            continue
        inl = ", ".join("'" + t.replace("'", "''") + "'" for t in top)
        for ch in chunks(cols, 15):
            sel = []
            for c in ch:
                q = qi(c)
                sel += [f"count({q}) AS nn__{c}", f"count(*) FILTER (WHERE {q}=0) AS z__{c}", f"quantile_cont({q},0.5) AS med__{c}", f"quantile_cont({q},0.95) AS p95__{c}", f"avg({q}) AS av__{c}"]
            d = con.execute(f"SELECT {gcol} AS gval, count(*) AS n, count(DISTINCT pcid) AS pcs, " + ", ".join(sel) + f" FROM vg WHERE {gcol} IN ({inl}) GROUP BY 1").df()
            for c in ch:
                res.append(pd.DataFrame(dict(group_column=gcol, value=d["gval"], rows_sample=d["n"], pcs_sample=d["pcs"], column=c, share_empty=1 - d[f"nn__{c}"] / d["n"],
                                             share_zero=d[f"z__{c}"] / d[f"nn__{c}"].replace(0, np.nan), median=d[f"med__{c}"], p95=d[f"p95__{c}"], mean=d[f"av__{c}"])))
    part(table, "groups", pd.concat(res) if res else pd.DataFrame())


def within_between(con, table, num):
    res = []
    for ch in chunks(num, 10):
        sel = ", ".join(f"var_pop(CASE WHEN abs({qi(c)}) < 1e100 THEN {qi(c)} END) AS tv__{c}, avg(CASE WHEN abs({qi(c)}) < 1e100 THEN ({qi(c)} - m__{c})*({qi(c)} - m__{c}) END) AS wv__{c}" for c in ch)
        pre = ", ".join(f"avg(CASE WHEN abs({qi(c)}) < 1e100 THEN {qi(c)} END) AS m__{c}" for c in ch)
        d = con.execute(f"WITH m AS (SELECT pcid, {pre} FROM v GROUP BY pcid) SELECT {sel} FROM v JOIN m USING (pcid)").df().iloc[0]
        for c in ch:
            tv, wv = d[f"tv__{c}"], d[f"wv__{c}"]
            res.append(dict(column=c, total_variance=tv, within_pc_variance=wv, share_within_pc=(wv / tv) if tv and tv > 0 else np.nan, share_between_pc=1 - wv / tv if tv and tv > 0 else np.nan))
    part(table, "within_between", pd.DataFrame(res))


def correlations(con, table, num, cs):
    """Item 6 and column duplicates on a 300,000-row random subset of the sample."""
    use = [c for c in num if not bool(cs.loc[cs["column"] == c, "constant"].iloc[0]) and not bool(cs.loc[cs["column"] == c, "all_empty"].iloc[0])]
    if len(use) < 2:
        part(table, "correlations_top30", pd.DataFrame(columns=["column_a", "column_b", "pearson_r", "pairs"])); part(table, "duplicate_columns", pd.DataFrame(columns=["column_a", "column_b", "how"])); return
    df = con.execute("SELECT " + ", ".join(qi(c) for c in use) + " FROM v USING SAMPLE 300000 ROWS (reservoir, 7)").df().astype("float64")
    cm = df.corr(min_periods=1000)
    nn = df.notna().astype(np.float32)
    cnt = nn.T @ nn
    pairs = []
    for i, a in enumerate(use):
        for j in range(i + 1, len(use)):
            r = cm.iat[i, j]
            if not np.isnan(r):
                pairs.append((a, use[j], r, int(cnt.iat[i, j])))
    pairs.sort(key=lambda x: -abs(x[2]))
    part(table, "correlations_top30", pd.DataFrame(pairs[:30], columns=["column_a", "column_b", "pearson_r", "pairs"]))
    dups = []
    h = {c: int(pd.util.hash_pandas_object(df[c], index=False).sum()) for c in use}
    seen = {}
    for c in use:
        seen.setdefault(h[c], []).append(c)
    for k, cs_ in seen.items():
        for a in cs_[1:]:
            dups.append(dict(column_a=cs_[0], column_b=a, how="identical values in the 300k-row subset"))
    for a, b, r, n in pairs:
        if abs(r) >= 0.9999 and h[a] != h[b]:
            dups.append(dict(column_a=a, column_b=b, how=f"correlation {r:.5f} (same up to scale / rounding)"))
    part(table, "duplicate_columns", pd.DataFrame(dups, columns=["column_a", "column_b", "how"]))
