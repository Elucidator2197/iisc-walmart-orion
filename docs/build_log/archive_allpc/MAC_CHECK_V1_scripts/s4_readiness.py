"""MAC_CHECK_V1, step 4a: READINESS of a Mac frame (item 4): rows, cases and positives, replicated with the frame's own rules. One process, read only, nothing is fitted or built.

Rules replicated from src/ew/issue_b2/rows.py (the frame_v3b rows are those rows):
- eligible PC-Saturday: a registry PC with 7 or more distinct telemetry days in the 43-day window [S-43, S-1], Saturdays S of W22-W36;
- label: a P ticket of issue i opened in [S, S+7); case = any of the 8 targets; a PC with only excluded-issue tickets is dropped; a PC with only other tickets is healthy;
- healthy rows: per Saturday and per number of days with readings, 20 (train W22-W31) or 50 (validation W32-W36) times the cases of that stratum, capped by the healthy PCs of the stratum.
The same replication is run on the Windows population as a check: it must give saturday_counts.csv of frame_v3b and the 71,631 / 65,943 rows (FRAME_V3.md).
Readings only up to 6 Sep 2026 (telemetry week files W16-W36), tickets opened before 12 Sep 2026. Test and live weeks are never read. No identifier is written: only counts.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s4_readiness.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

CFG = C.frame_cfg()
PER_CASE = CFG["healthy_per_case"]                     # train 20, validation 50
MIN_POS = int(CFG["min_positives"])                    # 30 (the frame flags an issue with fewer than 30 validation tickets)
GROUPS = [("Windows", "cls = 'Windows'"), ("Mac (active + retired)", "cls = 'Mac'"), ("Mac active", "cls4 = 'Mac active'"), ("Mac retired", "cls4 = 'Mac retired'")]
POS_COLS = [f"positives_{n}" for n in C.TARGETS]
TIMING: dict = {}


def block_of(w: int) -> str:
    return "train W22-W31" if w <= 31 else "validation W32-W36"


def build_cells(con) -> None:
    """TEMP TABLES: el_long (every PC with telemetry x Saturday week: days with readings), lab (labels per PC and Saturday week), el (eligible PC-Saturdays of Macs and Windows PCs with labels)."""
    t = time.time()
    C.make_classes(con)
    C.telemetry_counts(con)
    TIMING["telemetry day counts (all PCs, W16-W36 files)"] = time.time() - t
    t = time.time()
    cols = ", ".join(f"c{w}" for w in range(C.FIRST_WEEK, C.LAST_WEEK + 1))
    con.execute(f"CREATE OR REPLACE TEMP TABLE el_long AS SELECT pc_key, CAST(substr(cw, 2) AS INTEGER) AS wk, days FROM (UNPIVOT tel_cnt ON {cols} INTO NAME cw VALUE days)")
    tcols = ", ".join(f"bool_or(t{i}) AS t{i}" for i in range(8))
    ts = ", ".join(f"t{i}" for i in range(8))
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE lab AS
    SELECT pc AS pc_key, wk, {tcols}, bool_or(any_excluded) AS any_excluded
    FROM (SELECT pc, any_excluded, {ts}, week(CAST(opened AS DATE) - CAST((isodow(CAST(opened AS DATE)) + 1) % 7 AS INTEGER)) AS wk
          FROM read_parquet('{C.POP_P}') WHERE (any_target OR any_excluded) AND opened < TIMESTAMP '{C.TICKET_CUTOFF}')
    GROUP BY pc, wk""")
    sel_t = ", ".join(f"coalesce(l.t{i}, false) AS t{i}" for i in range(8))
    anyt = " OR ".join(f"coalesce(l.t{i}, false)" for i in range(8))
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE el AS
    SELECT e.pc_key, e.wk, e.days, c.cls, c.cls4, {sel_t}, coalesce(l.any_excluded, false) AS any_excluded, ({anyt}) AS is_case
    FROM el_long e JOIN cls c ON c.pc_key = e.pc_key LEFT JOIN lab l ON l.pc_key = e.pc_key AND l.wk = e.wk
    WHERE e.days >= {C.MIN_DAYS} AND c.cls IN ('Mac', 'Windows')""")
    n = con.execute("SELECT cls, count(*), count(*) FILTER (WHERE is_case) FROM el GROUP BY 1 ORDER BY 1").fetchall()
    TIMING["cells, labels, eligible table"] = time.time() - t
    C.log(f"eligible PC-Saturdays W22-W36 (eligible, cases): {n}")


def saturday_stats(con) -> pd.DataFrame:
    """Per group and Saturday: eligible PCs, cases, excluded-only, positives per issue, healthy supply and the rows of the frame (strata rule)."""
    out = []
    for gname, cond in GROUPS:
        tcount = ", ".join(f"count(*) FILTER (WHERE t{i}) AS p{i}" for i in range(8))
        d = con.execute(f"SELECT wk, count(*) AS eligible_pcs, count(*) FILTER (WHERE is_case) AS cases, count(*) FILTER (WHERE any_excluded AND NOT is_case) AS dropped_excluded_only, {tcount} "
                        f"FROM el WHERE {cond} GROUP BY wk ORDER BY wk").df()
        s = con.execute(f"SELECT wk, days, count(*) FILTER (WHERE is_case) AS n_case, count(*) FILTER (WHERE NOT is_case AND NOT any_excluded) AS n_healthy FROM el WHERE {cond} GROUP BY wk, days").df()
        s["per_case"] = np.where(s["wk"] <= 31, PER_CASE["train"], PER_CASE["validation"])
        s["kept"] = np.minimum(s["n_healthy"], s["per_case"] * s["n_case"])
        s["short"] = np.maximum(0, s["per_case"] * s["n_case"] - s["n_healthy"])
        s["has_case"] = s["n_case"] > 0
        g = s.groupby("wk").agg(healthy_supply=("n_healthy", "sum"), healthy_kept=("kept", "sum"), healthy_short=("short", "sum"), strata_with_cases=("has_case", "sum"),
                                strata_short=("short", lambda x: int((x > 0).sum())))
        d = d.merge(g, left_on="wk", right_index=True)
        d = d.rename(columns={f"p{i}": f"positives_{C.TARGETS[i]}" for i in range(8)})
        d.insert(0, "group", gname)
        d.insert(1, "week", [f"2026-W{w:02d}" for w in d["wk"]])
        d.insert(2, "block", [block_of(int(w)) for w in d["wk"]])
        d["rows"] = d["cases"] + d["healthy_kept"]
        d["share_of_eligible_that_are_cases"] = (d["cases"] / d["eligible_pcs"]).round(5)
        out.append(d.drop(columns=["wk"]))
    return pd.concat(out, ignore_index=True)


def block_table(sat: pd.DataFrame, conc: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (g, b), d in sat.groupby(["group", "block"], sort=False):
        row = {"group": g, "block": b, "saturdays": int(len(d)), "eligible_pc_saturdays": int(d["eligible_pcs"].sum()), "eligible_pcs_per_saturday_mean": round(float(d["eligible_pcs"].mean())),
               "cases": int(d["cases"].sum()), "cases_per_saturday_mean": round(float(d["cases"].mean()), 1), "cases_per_saturday_min": int(d["cases"].min()), "cases_per_saturday_max": int(d["cases"].max()),
               "dropped_excluded_only": int(d["dropped_excluded_only"].sum()), "healthy_kept": int(d["healthy_kept"].sum()), "healthy_short_of_the_rule": int(d["healthy_short"].sum()),
               "rows": int(d["rows"].sum()), "rows_per_saturday_mean": round(float(d["rows"].mean())), "rows_per_saturday_min": int(d["rows"].min()), "rows_per_saturday_max": int(d["rows"].max()),
               "case_rate_per_1000_eligible": round(1000 * d["cases"].sum() / d["eligible_pcs"].sum(), 2)}
        c = conc[(conc["group"] == g) & (conc["block"] == b) & (conc["issue"] == "any of the 8")]
        if len(c):
            row.update({"distinct_case_pcs": int(c["distinct_pcs"].iloc[0]), "max_case_saturdays_on_one_pc": int(c["max_saturdays_one_pc"].iloc[0]),
                        "share_of_cases_on_10_busiest_pcs": float(c["share_top10_pcs"].iloc[0])})
        rows.append(row)
    return pd.DataFrame(rows)


def concentration(con) -> pd.DataFrame:
    cases = con.execute(f"SELECT pc_key, wk, cls, cls4, {', '.join(f't{i}' for i in range(8))}, is_case FROM el WHERE is_case").df()
    cases["block"] = [block_of(int(w)) for w in cases["wk"]]
    rows = []
    for gname, sel in (("Windows", cases["cls"] == "Windows"), ("Mac (active + retired)", cases["cls"] == "Mac"), ("Mac active", cases["cls4"] == "Mac active"), ("Mac retired", cases["cls4"] == "Mac retired")):
        for b in ("train W22-W31", "validation W32-W36"):
            d = cases[sel & (cases["block"] == b)]
            for name, col in [("any of the 8", "is_case")] + [(C.TARGETS[i], f"t{i}") for i in range(8)]:
                dd = d[d[col].astype(bool)]
                n = dd.groupby("pc_key").size().sort_values(ascending=False)
                rows.append({"group": gname, "block": b, "issue": name, "positive_pc_saturdays": int(len(dd)), "distinct_pcs": int(len(n)), "max_saturdays_one_pc": int(n.iloc[0]) if len(n) else 0,
                             "share_top10_pcs": round(float(n.iloc[:10].sum() / n.sum()), 4) if len(n) else np.nan})
    return pd.DataFrame(rows)


def once_issue(df: pd.DataFrame) -> pd.Series:
    out = pd.Series([None] * len(df), index=df.index, dtype="object")
    for name in reversed(C.ONCE_ORDER_8 + C.ONCE_ORDER_7):
        out = out.mask(df[C.FLAG_OF[name]].astype(bool), name)
    return out


def tickets_cells(con) -> pd.DataFrame:
    """Device tickets (the 8 and the 7 issues, each ticket once) of W22-W36 by class: how many sit in an eligible PC-Saturday cell, how many do not."""
    flags = ", ".join([f"t{i}" for i in range(8)] + [f"x{i}" for i in range(7)])
    df = con.execute(f"""
    WITH q AS (SELECT pc, res_hours, {flags}, week(CAST(opened AS DATE) - CAST((isodow(CAST(opened AS DATE)) + 1) % 7 AS INTEGER)) AS wk
               FROM read_parquet('{C.POP_P}') WHERE (any_target OR any_excluded) AND opened < TIMESTAMP '{C.TICKET_CUTOFF}')
    SELECT coalesce(c.cls, 'Other') AS klass, coalesce(c.cls4, 'Other') AS klass4, q.wk, q.pc AS pc_key, q.res_hours, e.days, {', '.join('q.' + f for f in flags.split(', '))}
    FROM q LEFT JOIN cls c ON c.pc_key = q.pc LEFT JOIN el_long e ON e.pc_key = q.pc AND e.wk = q.wk
    WHERE q.wk BETWEEN {C.FIRST_WEEK} AND {C.LAST_WEEK}""").df()
    df["issue_once"] = once_issue(df)
    df["group"] = np.where(df["issue_once"].isin(C.ONCE_ORDER_8), "8 predicted issues", "7 left-out issues")
    df["block"] = [block_of(int(w)) for w in df["wk"]]
    df["days"] = df["days"].fillna(0)
    df["state"] = np.select([df["days"] >= C.MIN_DAYS, df["days"] >= 1], ["in an eligible cell (7+ days)", "no cell: 1-6 days with readings"], default="no cell: no reading in the window")
    rows = []
    for cname, sel in (("Windows", df["klass"] == "Windows"), ("Mac (active + retired)", df["klass"] == "Mac"), ("Mac active", df["klass4"] == "Mac active"), ("Mac retired", df["klass4"] == "Mac retired"),
                       ("Other", df["klass"] == "Other"), ("All", df["klass"].notna())):
        for b in ("train W22-W31", "validation W32-W36"):
            for grp in ("8 predicted issues", "7 left-out issues"):
                d = df[sel & (df["block"] == b) & (df["group"] == grp)]
                cell = d[d["days"] >= C.MIN_DAYS]
                rows.append({"class": cname, "block": b, "group": grp, "tickets": int(len(d)), "in_eligible_cell": int(len(cell)), "share_in_cell": round(len(cell) / len(d), 4) if len(d) else np.nan,
                             "no_cell_1_to_6_days": int(((d["days"] >= 1) & (d["days"] < C.MIN_DAYS)).sum()), "no_cell_no_reading": int((d["days"] < 1).sum()),
                             "distinct_pc_saturday_cells": int(cell.groupby(["pc_key", "wk"]).ngroups), "hours": round(float(d["res_hours"].sum()), 1), "hours_in_cell": round(float(cell["res_hours"].sum()), 1)})
    return pd.DataFrame(rows), df


def main() -> None:
    C.guard("start s4")
    t_all = time.time()
    con = C.connect(memory="16GB", threads=8)
    build_cells(con)
    C.guard("after cells")

    t = time.time()
    sat = saturday_stats(con)
    conc = concentration(con)
    blocks = block_table(sat, conc)
    TIMING["weekly counts, strata, concentration"] = time.time() - t
    C.write_csv(sat, "readiness_saturday_counts.csv")
    C.write_csv(conc, "readiness_positives_by_issue.csv")
    C.write_csv(blocks, "readiness_blocks.csv")

    t = time.time()
    tc, tickets = tickets_cells(con)
    TIMING["tickets against cells"] = time.time() - t
    C.write_csv(tc, "readiness_tickets_cells.csv")

    # ------------------------------------------------------------------ checks: the Windows replication must give the frame's own numbers
    chk = []

    def check(name, got, want, source):
        chk.append({"check": name, "this_run": got, "earlier_document": want, "source": source, "equal": str(got) == str(want)})

    sc = pd.read_csv(C.FRAME_DIR / "gap1" / "saturday_counts.csv")
    w = sat[sat["group"] == "Windows"].reset_index(drop=True)
    sc = sc.reset_index(drop=True)
    check("Windows: Saturdays W22-W36", len(w), len(sc), "saturday_counts.csv")
    for col in ["eligible_pcs", "cases", "dropped_excluded_only"] + POS_COLS:
        check(f"Windows: {col} equal in all 15 weeks", bool((w[col].to_numpy() == sc[col].to_numpy()).all()), True, "saturday_counts.csv")
    check("Windows: eligible PC-Saturdays W22-W36", int(w["eligible_pcs"].sum()), 4319176, "FRAME_V3.md (eligible_all.parquet)")
    wb = blocks[blocks["group"] == "Windows"].set_index("block")
    check("Windows: train rows", int(wb.loc["train W22-W31", "rows"]), 71631, "FRAME_V3.md section 2")
    check("Windows: train cases", int(wb.loc["train W22-W31", "cases"]), 3411, "FRAME_V3.md section 2")
    check("Windows: validation rows", int(wb.loc["validation W32-W36", "rows"]), 65943, "FRAME_V3.md section 2")
    check("Windows: validation cases", int(wb.loc["validation W32-W36", "cases"]), 1293, "FRAME_V3.md section 2")
    exp_rows = [5670, 6531, 8526, 10731, 5439, 7392, 7371, 6636, 7413, 5922, 13719, 14637, 12342, 13515, 11730]
    check("Windows: rows per week (15 values)", bool((w["rows"].to_numpy() == np.array(exp_rows)).all()), True, "FRAME_V3.md section 2")
    # tickets without a frame row (IMPROVE_V2 section 6): 439 validation tickets = Macs 301 + 9, others outside the population 63, Windows PCs with 0-6 days 58 + first seen after / never 8
    v = tickets[(tickets["block"] == "validation W32-W36") & (tickets["group"] == "8 predicted issues")]
    no_row = int(((v["klass"] != "Windows") | (v["days"] < C.MIN_DAYS)).sum())
    check("validation 8-issue tickets with no frame row (not Windows population, or under 7 days)", no_row, 439, "IMPROVE_V2 section 6")
    check("  of which Windows PCs with under 7 days", int(((v["klass"] == "Windows") & (v["days"] < C.MIN_DAYS)).sum()), 66, "IMPROVE_V2 section 6 (58 + 8)")
    check("  of which Mac (active 301 + retired 9)", int((v["klass"] == "Mac").sum()), 310, "IMPROVE_V2 section 6")
    check("  of which Other class", int((v["klass"] == "Other").sum()), 63, "IMPROVE_V2 section 6 (58 + 4 + 1)")
    C.write_csv(pd.DataFrame(chk), "readiness_checks.csv")
    for r in chk:
        C.log(f"check {'OK ' if r['equal'] else 'DIFF'} {r['check']}: {r['this_run']} vs {r['earlier_document']}")

    TIMING["total this script"] = time.time() - t_all
    C.write_csv(pd.DataFrame([{"stage": k, "seconds": round(v, 1)} for k, v in TIMING.items()]), "readiness_timing.csv")
    con.close()
    C.log(f"done in {time.time() - t_all:.0f} s; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
