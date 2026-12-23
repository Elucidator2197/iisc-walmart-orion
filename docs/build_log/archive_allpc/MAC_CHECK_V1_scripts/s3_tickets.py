"""MAC_CHECK_V1, step 3: tickets on Macs (item 3). One process, read only.

Population P (results/issue_b_refresh/population/P.parquet), tickets opened before 2026-09-12 only (blocks W05-W21, train W22-W31, validation W32-W36; the test and live blocks are not read into
any table). Tickets per block, per issue (the 8 predicted issues and the 7 left-out device issues), each ticket once (first issue in training-block order) and every issue it fits, with hours
(resolved minus opened, no cap, tickets with no resolved time have no hours), for Macs, Windows PCs and the rest, plus the Mac share of all tickets and hours. Self-check against
FUNNEL_AND_HOURS.md. Writes reports/mac_check_v1/tickets_*.csv. No ticket number, text, PC name or serial is read or written.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s3_tickets.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

BLOCKS = ["W05-W21", "train W22-W31", "validation W32-W36"]

# Reference values of FUNNEL_AND_HOURS.md section 2a (each ticket once): (tickets, hours) per block and issue, all classes together
REF = {
    "train W22-W31": {"Slow / unresponsive": (2129, 156639.6), "Driver reinstall": (910, 45151.4), "Wi-Fi": (278, 23640.4), "Disk space / storage": (451, 25931.5), "Freezing / hanging": (260, 21912.7),
                      "Crash / blue screen / restart": (263, 39604.2), "Boot / power": (311, 24681.7), "Battery / charger": (84, 1010.3), "PC whole-unit / hardware replacement": (1580, 240502.6),
                      "Monitor / display / screen": (1074, 59685.5), "Network connectivity": (1032, 34694.9), "Component failure": (581, 18649.1), "PC offline": (676, 24402.9),
                      "Windows OS issue": (292, 12185.7), "Memory (RAM)": (6, 694.2)},
    "validation W32-W36": {"Slow / unresponsive": (799, 45311.1), "Driver reinstall": (251, 6722.3), "Wi-Fi": (95, 8807.4), "Disk space / storage": (198, 10427.8), "Freezing / hanging": (154, 30564.7),
                           "Crash / blue screen / restart": (108, 18997.6), "Boot / power": (158, 9287.6), "Battery / charger": (35, 1255.2), "PC whole-unit / hardware replacement": (931, 137411.8),
                           "Monitor / display / screen": (528, 18907.9), "Network connectivity": (455, 22322.4), "Component failure": (294, 9739.2), "PC offline": (346, 13805.1),
                           "Windows OS issue": (100, 4729.0), "Memory (RAM)": (3, 665.3)},
    "W05-W21": {"Slow / unresponsive": (3282, 431328.6), "Driver reinstall": (700, 127010.2), "Wi-Fi": (329, 75526.7), "Disk space / storage": (616, 50998.7), "Freezing / hanging": (425, 47327.6),
                "Crash / blue screen / restart": (550, 144888.3), "Boot / power": (500, 75134.1), "Battery / charger": (125, 6242.4), "PC whole-unit / hardware replacement": (2507, 525918.4),
                "Monitor / display / screen": (1912, 126414.6), "Network connectivity": (1563, 59936.0), "Component failure": (624, 48880.3), "PC offline": (1260, 33891.0),
                "Windows OS issue": (242, 21363.3), "Memory (RAM)": (9, 5781.9)},
}
# every issue it fits, validation block (FUNNEL_AND_HOURS.md section 2b)
REF_FITS_VALID = {"Slow / unresponsive": 799, "Driver reinstall": 260, "Wi-Fi": 112, "Disk space / storage": 207, "Freezing / hanging": 222, "Crash / blue screen / restart": 143, "Boot / power": 178,
                  "Battery / charger": 39, "PC whole-unit / hardware replacement": 954, "Monitor / display / screen": 593, "Network connectivity": 524, "Component failure": 601, "PC offline": 380,
                  "Windows OS issue": 222, "Memory (RAM)": 4}


def load() -> pd.DataFrame:
    con = C.connect(memory="8GB", threads=4)
    C.make_classes(con)
    cols = ", ".join([f"p.t{i}" for i in range(8)] + [f"p.x{i}" for i in range(7)])
    df = con.execute(f"""
    SELECT p.opened, p.resolved, p.res_hours, p.any_target, p.any_excluded, {cols}, p.pc AS pc, coalesce(c.cls, 'Other') AS klass, coalesce(c.cls4, 'Other') AS klass4
    FROM read_parquet('{C.POP_P}') p LEFT JOIN cls c ON c.pc_key = p.pc WHERE p.opened < TIMESTAMP '{C.TICKET_CUTOFF}'""").df()
    con.close()
    return df


def add_blocks(df: pd.DataFrame) -> pd.DataFrame:
    d = pd.to_datetime(df["opened"]).dt.normalize()
    since_sat = (d.dt.dayofweek + 2) % 7                       # Monday 0 ... Saturday 5, Sunday 6 -> days since the last Saturday
    sat = d - pd.to_timedelta(since_sat, unit="D")
    df["wk"] = sat.dt.isocalendar().week.astype(int)
    df["block"] = np.select([df["wk"].between(5, 21), df["wk"].between(22, 31), df["wk"].between(32, 36)], BLOCKS, default="other")
    return df


def once_issue(df: pd.DataFrame) -> pd.Series:
    out = pd.Series([None] * len(df), index=df.index, dtype="object")
    for name in reversed(C.ONCE_ORDER_8 + C.ONCE_ORDER_7):
        f = C.FLAG_OF[name]
        out = out.mask(df[f].astype(bool), name)
    return out


def stats(g: pd.DataFrame) -> dict:
    res = g["res_hours"].dropna()
    return {"tickets": int(len(g)), "pcs": int(g["pc"].nunique()), "no_resolved_time": int(g["res_hours"].isna().sum()), "hours": round(float(res.sum()), 1),
            "mean_hours": round(float(res.mean()), 2) if len(res) else np.nan, "median_hours": round(float(res.median()), 2) if len(res) else np.nan,
            "p90_hours": round(float(res.quantile(0.9)), 1) if len(res) else np.nan, "over_7_days_resolved": int((res > 168).sum())}


def main() -> None:
    C.guard("start s3")
    df = add_blocks(load())
    C.log(f"P tickets opened before {C.TICKET_CUTOFF}: {len(df):,}; blocks: {df['block'].value_counts().to_dict()}")
    assert (df["block"] != "other").all()
    df["issue_once"] = once_issue(df)
    df["group8"] = df["issue_once"].isin(C.ONCE_ORDER_8)
    df["device"] = df["any_target"].astype(bool) | df["any_excluded"].astype(bool)
    classes = {"Mac": df["klass"] == "Mac", "Windows": df["klass"] == "Windows", "Other": df["klass"] == "Other", "All": df["klass"].notna()}

    # ------------------------------------------------------------ funnel by class (W05-W36)
    rows = []
    for cname, m in classes.items():
        d = df[m]
        for step, sel in (("d. population P (every issue and none)", d.index == d.index), ("e(i). device / hardware issues (8 + 7)", d["device"]),
                          ("f.8 the 8 predicted issues (each ticket once)", d["group8"]), ("f.7 the 7 left-out device issues (each ticket once)", d["device"] & ~d["group8"])):
            g = d[sel]
            rows.append({"class": cname, "step": step, **stats(g)})
    C.write_csv(pd.DataFrame(rows), "tickets_funnel_by_class.csv")

    # ------------------------------------------------------------ per block and issue, each ticket once
    once_rows, fits_rows = [], []
    for cname, m in classes.items():
        d = df[m]
        for block in BLOCKS:
            b = d[d["block"] == block]
            for grp, names in (("8 predicted", C.ONCE_ORDER_8), ("7 left out", C.ONCE_ORDER_7)):
                for issue in names:
                    g = b[b["issue_once"] == issue]
                    once_rows.append({"class": cname, "block": block, "group": grp, "issue": issue, **stats(g)})
                gg = b[b["issue_once"].isin(names)]
                once_rows.append({"class": cname, "block": block, "group": grp, "issue": f"TOTAL of the {grp}", **stats(gg)})
                # every issue it fits
                for issue in names:
                    g = b[b[C.FLAG_OF[issue]].astype(bool)]
                    fits_rows.append({"class": cname, "block": block, "group": grp, "issue": issue, **stats(g)})
                flags = [C.FLAG_OF[i] for i in names]
                gg = b[b[flags].any(axis=1)]
                fits_rows.append({"class": cname, "block": block, "group": grp, "issue": f"TOTAL of the {grp} (distinct tickets)", **stats(gg)})
    once = pd.DataFrame(once_rows)
    fits = pd.DataFrame(fits_rows)
    C.write_csv(once, "tickets_by_block_issue_once.csv")
    C.write_csv(fits, "tickets_by_block_issue_fits.csv")

    # ------------------------------------------------------------ Mac share of all tickets and hours (each ticket once)
    mac = once[once["class"] == "Mac"].set_index(["block", "group", "issue"])
    allc = once[once["class"] == "All"].set_index(["block", "group", "issue"])
    win = once[once["class"] == "Windows"].set_index(["block", "group", "issue"])
    share = pd.DataFrame({"mac_tickets": mac["tickets"], "all_tickets": allc["tickets"], "windows_tickets": win["tickets"], "mac_hours": mac["hours"], "all_hours": allc["hours"], "windows_hours": win["hours"],
                          "mac_no_resolved": mac["no_resolved_time"], "mac_mean_hours": mac["mean_hours"], "windows_mean_hours": win["mean_hours"], "mac_median_hours": mac["median_hours"],
                          "windows_median_hours": win["median_hours"]})
    share["mac_share_of_tickets"] = (share["mac_tickets"] / share["all_tickets"]).round(4)
    share["mac_share_of_hours"] = (share["mac_hours"] / share["all_hours"]).round(4)
    C.write_csv(share.reset_index(), "tickets_mac_share.csv")

    # ------------------------------------------------------------ concentration: tickets per PC among the 8-issue tickets (each once), train and validation
    conc = []
    for cname in ("Mac", "Windows"):
        for block in ("train W22-W31", "validation W32-W36", "W05-W21"):
            g = df[(df["klass"] == cname) & (df["block"] == block) & df["group8"]]
            n = g.groupby("pc").size().sort_values(ascending=False)
            conc.append({"class": cname, "block": block, "tickets": int(n.sum()), "pcs": int(len(n)), "max_tickets_on_one_pc": int(n.iloc[0]) if len(n) else 0,
                         "pcs_with_3_or_more": int((n >= 3).sum()), "tickets_on_those_pcs": int(n[n >= 3].sum()), "tickets_on_the_10_busiest_pcs": int(n.iloc[:10].sum()),
                         "share_on_the_10_busiest_pcs": round(float(n.iloc[:10].sum() / n.sum()), 4) if n.sum() else np.nan})
    C.write_csv(pd.DataFrame(conc), "tickets_concentration.csv")

    # Mac active against Mac retired, 8-issue tickets (each once)
    mr = []
    for block in BLOCKS:
        for k4 in ("Mac active", "Mac retired"):
            g = df[(df["klass4"] == k4) & (df["block"] == block) & df["group8"]]
            h = df[(df["klass4"] == k4) & (df["block"] == block) & df["device"] & ~df["group8"]]
            mr.append({"block": block, "group": k4, "tickets_8_issues": int(len(g)), "hours_8_issues": round(float(g["res_hours"].sum()), 1), "tickets_7_left_out": int(len(h)),
                       "hours_7_left_out": round(float(h["res_hours"].sum()), 1)})
    C.write_csv(pd.DataFrame(mr), "tickets_mac_active_retired.csv")

    # ------------------------------------------------------------ checks against FUNNEL_AND_HOURS.md
    chk = []
    a = once[once["class"] == "All"].set_index(["block", "issue"])
    for block, d in REF.items():
        for issue, (t, h) in d.items():
            got_t, got_h = int(a.loc[(block, issue), "tickets"]), float(a.loc[(block, issue), "hours"])
            chk.append({"check": f"{block}: {issue}", "tickets_this_run": got_t, "tickets_funnel": t, "hours_this_run": got_h, "hours_funnel": h,
                        "equal": bool(got_t == t and abs(got_h - h) <= 0.15)})
    for block, tot8, tot7 in (("train W22-W31", 4686, 5241), ("validation W32-W36", 1798, 2657), ("W05-W21", 6527, 8117)):
        g8 = int(a.loc[(block, "TOTAL of the 8 predicted"), "tickets"])
        g7 = int(a.loc[(block, "TOTAL of the 7 left out"), "tickets"])
        chk.append({"check": f"{block}: TOTAL of the 8 / of the 7", "tickets_this_run": f"{g8} / {g7}", "tickets_funnel": f"{tot8} / {tot7}", "hours_this_run": "", "hours_funnel": "", "equal": bool(g8 == tot8 and g7 == tot7)})
    f = fits[(fits["class"] == "All") & (fits["block"] == "validation W32-W36")].set_index("issue")
    for issue, t in REF_FITS_VALID.items():
        chk.append({"check": f"validation, every issue it fits: {issue}", "tickets_this_run": int(f.loc[issue, "tickets"]), "tickets_funnel": t, "hours_this_run": "", "hours_funnel": "", "equal": int(f.loc[issue, "tickets"]) == t})
    # the classes add up to All
    for block in BLOCKS:
        s = once[(once["block"] == block) & (once["issue"] == "TOTAL of the 8 predicted") & once["class"].isin(["Mac", "Windows", "Other"])]["tickets"].sum()
        t = int(a.loc[(block, "TOTAL of the 8 predicted"), "tickets"])
        chk.append({"check": f"{block}: Mac + Windows + Other = All (8 issues)", "tickets_this_run": int(s), "tickets_funnel": t, "hours_this_run": "", "hours_funnel": "", "equal": int(s) == t})
    # IMPROVE_V2 section 6: the Mac validation tickets that have no BASE row (301 Mac + 9 Mac retired)
    mr_v = [r for r in mr if r["block"] == "validation W32-W36"]
    chk.append({"check": "validation 8-issue tickets on Mac (active / retired) vs IMPROVE_V2 section 6 (301 / 9)", "tickets_this_run": f"{mr_v[0]['tickets_8_issues']} / {mr_v[1]['tickets_8_issues']}",
                "tickets_funnel": "301 / 9", "hours_this_run": "", "hours_funnel": "", "equal": (mr_v[0]["tickets_8_issues"], mr_v[1]["tickets_8_issues"]) == (301, 9)})
    C.write_csv(pd.DataFrame(chk), "tickets_checks.csv")
    bad = [r for r in chk if not r["equal"]]
    for r in chk:
        if not r["equal"]:
            C.log(f"DIFF {r['check']}: {r['tickets_this_run']} vs {r['tickets_funnel']}, hours {r['hours_this_run']} vs {r['hours_funnel']}")
    C.log(f"checks: {len(chk) - len(bad)} equal, {len(bad)} different; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
