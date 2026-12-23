"""allpc_compare_v1, PART 1 (tables 1-4): the recomputed counts on ALL PCs. Reads the scratch tables of s0 (no ticket number, no text). Blocks count tickets by the alert's Saturday-to-Friday week (alert_week = ISO
week of the Saturday on or before the opened date); the ISO-week view of ALLPC_SPLIT_V1 is reproduced for the reconciliation. Hours = resolved minus opened, uncapped; every hours figure comes with its ticket count
and median hours; no resolved time = counted, no hours. Writes reports/allpc_compare_v1/part1_*.csv.

Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/s1_counts.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
import yaml

import common2 as K

ROOT = K.ROOT
SPL = yaml.safe_load((ROOT / "configs" / "split_allpc.yaml").read_text())
ISS = yaml.safe_load((ROOT / "configs" / "issues_allpc.yaml").read_text())
ISSUES = list(ISS["issues"])
LEFT = list(ISS["left_out_device_issues"])
BLOCKS = {"whole period": (0, 99), "history W05-W21": tuple(SPL["history"]), "development W22-W37": tuple(SPL["development"]),
          "fold 1 train W22-W27": tuple(SPL["folds"]["fold1"]["train"]), "fold 1 check W28-W31": tuple(SPL["folds"]["fold1"]["check"]),
          "fold 2 train W22-W31": tuple(SPL["folds"]["fold2"]["train"]), "fold 2 check W32-W34": tuple(SPL["folds"]["fold2"]["check"]),
          "fold 3 train W22-W34": tuple(SPL["folds"]["fold3"]["train"]), "fold 3 check W35-W37": tuple(SPL["folds"]["fold3"]["check"]),
          "final train W22-W33": tuple(SPL["final"]["train"]), "calibration W34-W37": tuple(SPL["final"]["calibration"]),
          "test W38-W42 (counts only)": tuple(SPL["final"]["test"]), "dropped W43+": tuple(SPL["dropped"])}


def cell(h: np.ndarray) -> dict:
    n = len(h)
    hv = h[~np.isnan(h)]
    return {"tickets": n, "no_resolved_time": n - len(hv), "hours": round(float(hv.sum()), 1), "median_hours": round(float(np.median(hv)), 2) if len(hv) else np.nan}


def main():
    f = pd.read_parquet(K.DATA / "funnel_tickets.parquet")
    h = f["h"].to_numpy(dtype=float)
    wk = f["sat_week"].to_numpy()
    iso = f["iso_week"].to_numpy()
    a = np.ones(len(f), bool)
    b = f["tied"].to_numpy()
    c = b & ~f["conflict"].to_numpy()
    d = c & f["readings_before"].to_numpy()
    e = d & f["ptype"].isin(K.WORK).to_numpy()
    g = e & ~f["bulk_closed"].to_numpy()
    assert (e == f["reach"].to_numpy()).all()
    steps = [("a. all tickets", a), ("b. tied to a PC (full name, serial, text name)", b), ("c. conflicting links removed", c), ("d. the PC has readings before the ticket", d),
             ("e. PCs in use (Windows, Mac, VM; retired and unknown out)", e), ("f. bulk-closed Freezing tickets out = P", g)]
    rows = []
    prev = None
    for name, m in steps:
        for blk, (lo, hi) in BLOCKS.items():
            if blk not in ("whole period", "history W05-W21", "development W22-W37", "test W38-W42 (counts only)", "dropped W43+"):
                continue
            mm = m & (wk >= lo) & (wk <= hi)
            r = {"step": name, "block": blk, **cell(h[mm])}
            if prev is not None:
                pm = prev & (wk >= lo) & (wk <= hi) & ~m
                x = cell(h[pm])
                r.update({"removed_tickets": x["tickets"], "removed_no_resolved": x["no_resolved_time"], "removed_hours": x["hours"], "removed_median_hours": x["median_hours"]})
            rows.append(r)
        prev = m
    F1 = pd.DataFrame(rows)
    K.write_csv(F1, "part1_table1_funnel.csv")
    # reconciliation with FUNNEL_AND_HOURS.md (old, all registry groups, 8 issues) and ALLPC_SPLIT_V1.md (ISO weeks, short-name tickets dropped, 120,695)
    strict = e & (f["stored_rule"] != "short name").to_numpy()
    rec = [{"item": "tickets, all", "this_run": int(a.sum()), "earlier": 3998450, "source": "FUNNEL_AND_HOURS / ALLPC_SPLIT_V1"},
           {"item": "tied (stored links, four rules)", "this_run": int(f['stored_rule'].isin(['full name', 'short name', 'serial', 'text name']).sum()), "earlier": 141739, "source": "FUNNEL_AND_HOURS step b"},
           {"item": "tied by the kept rules (short name dropped, re-linked)", "this_run": int(b.sum()), "earlier": 141739 - 5710, "source": "stored links 141,739 less the 5,710 tied only by the short-name rule (expected 136,029; +2 tied by other rules at once)"},
           {"item": "conflicts among the tied tickets", "this_run": int((b & f['conflict'].to_numpy()).sum()), "earlier": 1707, "source": "FUNNEL_AND_HOURS step c"},
           {"item": "P used by ALLPC_SPLIT_V1 (W+M+VM, short-name stored dropped) - this run, same definition, reading limit 18 Sep", "this_run": int(strict.sum()), "earlier": 120695, "source": "ALLPC_SPLIT_V1 table 1 step f"},
           {"item": "...of which opened in ISO W05-W37 (up to Sun 13 Sep)", "this_run": int((strict & (iso <= 37)).sum()), "earlier": int(pd.read_csv(ROOT / 'reports' / 'allpc_split_v1' / 'p_used_tickets_by_iso_week.csv').query('week <= 37')['P_used_tickets'].sum()),
            "source": "ALLPC_SPLIT_V1 p_used_tickets_by_iso_week (W05-W37)"},
           {"item": "...opened in ISO W38 and later", "this_run": int((strict & (iso >= 38)).sum()), "earlier": int(pd.read_csv(ROOT / 'reports' / 'allpc_split_v1' / 'p_used_tickets_by_iso_week.csv').query('week >= 38')['P_used_tickets'].sum()),
            "source": "ALLPC_SPLIT_V1 (explained: a PC whose first reading day is after Fri 18 Sep cannot be seen as 'readings before the ticket' without reading after that day)"}]
    R = pd.DataFrame(rec)
    R["difference"] = R["this_run"] - R["earlier"]
    K.write_csv(R, "part1_reconciliation_with_split_v1.csv")
    iso_tab = pd.DataFrame({"iso_week": range(5, 45)})
    iso_tab["P_used_this_run_strict"] = [int((strict & (iso == w)).sum()) for w in iso_tab["iso_week"]]
    K.write_csv(iso_tab, "part1_p_by_iso_week.csv")

    # ------------------------------------------------------------------ the population tickets: kind, issue, once
    t = pd.read_parquet(K.DATA / "tickets_p.parquet")
    t = t[~t["bulk_closed"]].reset_index(drop=True)
    assert len(t) == int(g.sum()), (len(t), int(g.sum()))
    th = t["h"].to_numpy(dtype=float)
    tw = t["alert_week"].to_numpy()
    T = np.column_stack([t[f"t{i}"].to_numpy() for i in range(len(ISSUES))])
    X = np.column_stack([t[f"x{i}"].to_numpy() for i in range(len(LEFT))])
    anyt = T.any(1)
    anyx = X.any(1) & ~anyt
    kind = np.select([anyt, anyx, t["any_other_hw"].to_numpy(), t["any_rule"].to_numpy()], ["the 11 issues", "left-out device issues (4)", "other hardware rules only", "other rules only (not about the PC)"], default="fits no issue")
    once = np.full(len(t), "", dtype=object)
    for i in reversed(range(len(ISSUES))):
        once[T[:, i]] = ISSUES[i]
    rows2, rows3, rows4, rows3f = [], [], [], []
    for blk, (lo, hi) in BLOCKS.items():
        inb = (tw >= lo) & (tw <= hi)
        for kname in ["other rules only (not about the PC)", "fits no issue", "other hardware rules only", "left-out device issues (4)", "the 11 issues"]:
            rows2.append({"kind": kname, "block": blk, **cell(th[inb & (kind == kname)])})
        rows2.append({"kind": "all P tickets", "block": blk, **cell(th[inb])})
        for iss in ISSUES:
            rows3.append({"issue": iss, "block": blk, **cell(th[inb & (once == iss)])})
            rows3f.append({"issue": iss, "block": blk, **cell(th[inb & T[:, ISSUES.index(iss)]])})
        rows3.append({"issue": "TOTAL the 11", "block": blk, **cell(th[inb & anyt])})
        for tp in ["ALL", "Windows", "Mac", "VM"]:
            m_ = inb & anyt & (True if tp == "ALL" else (t["ptype"] == tp).to_numpy())
            rows4.append({"ptype": tp, "block": blk, **cell(th[m_])})
        rows4.append({"ptype": "P tickets in block (all kinds)", "block": blk, **cell(th[inb])})
    K.write_csv(pd.DataFrame(rows2), "part1_table2_p_by_kind.csv")
    K.write_csv(pd.DataFrame(rows3), "part1_table3_per_issue_each_once.csv")
    K.write_csv(pd.DataFrame(rows3f), "part1_table3b_per_issue_every_issue_it_fits.csv")
    K.write_csv(pd.DataFrame(rows4), "part1_table4_eleven_together_by_pc_type.csv")
    # PC-type lines
    tl = {}
    for nm, m_ in (("P", np.ones(len(t), bool)), ("the 11 issues", anyt)):
        tl[nm] = t.loc[m_, "ptype"].value_counts().to_dict()
    K.write_csv(pd.DataFrame([{"set": k, **v} for k, v in tl.items()]), "part1_pc_type_counts.csv")
    # old Windows-only beside new, the same funnel on Windows PCs only
    rows5 = []
    for name, m in steps[3:]:
        for tp in ["Windows", "Mac", "VM"]:
            mm = m & (f["ptype"] == tp).to_numpy() & (wk >= 0)
            rows5.append({"step": name, "ptype": tp, **cell(h[mm])})
    K.write_csv(pd.DataFrame(rows5), "part1_funnel_by_pc_type.csv")
    K.log(f"Part 1 tables 1-4 written; P {len(t):,}; the 11 issues {int(anyt.sum()):,}")


if __name__ == "__main__":
    main()
