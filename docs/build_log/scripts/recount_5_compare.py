"""Recount stage 5a: items 1-9 as one long OLD / NEW table with the change in percent and the >1% flag, from the scratch files of stages 2 and 3 and the saved reports.
Writes <scratch>/cmp_long.csv. No ticket numbers, PC names or ticket text.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_5_compare.py <scratch_dir>"""
import json, os, sys
import numpy as np, pandas as pd

SCR = sys.argv[1].rstrip("/") + "/"
BL = "docs/build_log/"
t = pd.read_csv(SCR + "items_1_8.csv")
t["old_num"] = pd.to_numeric(t["old"], errors="coerce")
t["new_num"] = pd.to_numeric(t["new"], errors="coerce")
t["same_num"] = pd.to_numeric(t["new_period_same"] if "new_period_same" in t else t["new_same_period"], errors="coerce")

# item 9 from item9.csv: OLD and NEW side by side
n9 = pd.read_csv(SCR + "item9.csv")
w = n9.pivot_table(index=["variant", "rule", "issue", "metric"], columns="version", values="value", aggfunc="first").reset_index()
rows9 = pd.DataFrame({"item": 9, "table": "validation round 1: " + w["variant"] + ", " + w["rule"], "row": w["issue"], "column": w["metric"], "old": w["OLD"], "new": w["NEW"], "new_same_period": np.nan,
                      "old_num": w["OLD"], "new_num": w["NEW"], "same_num": np.nan})
# the OLD column of the report: ISSUE_B_REPORT_TABLES.csv table2 equals the stage-3 OLD / all (checked in the md)
a = pd.concat([t, rows9], ignore_index=True)
a["change_pct"] = np.where(a["old_num"].abs() > 0, 100 * (a["new_num"] - a["old_num"]) / a["old_num"].abs(), np.where((a["old_num"] == 0) & (a["new_num"] != 0), np.inf, np.nan))
a["same_vs_old_pct"] = np.where(a["old_num"].abs() > 0, 100 * (a["same_num"] - a["old_num"]) / a["old_num"].abs(), np.nan)
a["over_1pct"] = a["change_pct"].abs() > 1
a.to_csv(SCR + "cmp_long.csv", index=False)
print(a.groupby("item")["over_1pct"].agg(["size", "sum"]))
