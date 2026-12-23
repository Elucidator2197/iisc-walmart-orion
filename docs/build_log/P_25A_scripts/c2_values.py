"""25-A part A3: the numbers the v6 build shows (reports/p_25a/_shown_values.json, written by dashboard.build_v6 from the saved files) next to the expected values of the brief's appendix.
Writes reports/p_25a/values_check.csv (page, item, expected, shown, same?). The expected values are typed here, in the check only; the pages hold no typed result number.
    .venv/bin/python docs/build_log/P_25A_scripts/c2_values.py"""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import c1_check as C

REP = C.REP
shown = json.loads((REP / "_shown_values.json").read_text())
by = {}
for s in shown:
    by.setdefault((s["page"], s["item"]), s["shown"])
exp = []                                         # (page, item, expected, shown-key override)


def add(page, item, expected, got=None):
    exp.append((page, item, expected, got))


for lab, big, sub in [("Tickets predicted ahead", "About 70", "a week, at the validation rate"), ("Ticket hours of predicted tickets", "About 1,200 h", "a week; upper bound"), ("Median warning", "3 days", "before the ticket is raised"),
                      ("Right issue in top 3", "85%", "of all 1,346 scorable tickets, against 76% for always naming the three most common issues")]:
    add("4.7(a) tiles", lab, f"{big} | {sub}")
for rk, line, iss, ch, rs, rd, fx, tm, st in C.R:
    fxx = C.SAME_FIX.get(rk, fx) if fx == "same" else fx
    s = by[("4.7(a) rows", f"row {int(rk.replace(',', ''))}")]
    for field, e, g in [("PC line", f"PC {rk}, {line}", f"PC {s['rank']:,}, {s['chassis']} · {s['model_mask']}"), ("issue", iss, s["issue"]), ("chance", ch, s["chance_txt"]), ("main reason", rs, s["reason"]),
                        ("reading line", rd or "–", ("Reading: " + s["reading"]) if s["reading"] else "–"), ("fix shown", fxx, s["fix_txt"]), ("team", tm, s["team"]), ("what happened", st, s["status"])]:
        exp.append(("4.7(a) rows", f"{rk} {field}", e, g))
add("4.8(a) header", "line", "Mini PC · Model B · reporting on 38 of the last 43 days · 2 past tickets in 90 days")
add("4.8(a) header", "Likely issue", "Disk space")
add("4.8(a) header", "Chance (ranking score)", "3.6%")
add("4.8(a) header", "What happened", "Ticket followed")
add("4.8(a) chart", "peak", "16")
add("4.8(a) chart", "days with no reading", "5")
add("4.8(a) why", "input 1", "Disk used on its fullest day | 100% · most PCs: 43%")
add("4.8(a) why", "input 2", "Last Disk ticket | 21 days ago · most PCs: no ticket in the last 216 days")
add("4.8(a) why", "input 3", "Disk capacity events per day, on average | 1.6 · most PCs: 0")
for k, v in [("Disk space", "3.6%"), ("Slow", "0.01%"), ("Driver reinstall", "<0.01%"), ("Crash", "<0.01%"), ("Freezing", "<0.01%"), ("Wi-Fi", "<0.01%"), ("Battery", "<0.01%"), ("Boot / power", "<0.01%")]:
    add("4.8(a) chance by issue", k, v)
add("4.8(b) fixes", "fix 1", "Free up disk space or increase storage (ranker's #4)")
add("4.8(b) fixes", "fix 2", "Correct the office-app licence or storage account (ranker's #9)")
for j, t in enumerate(["Team D", "Team Q", "Team FH"], 1):
    add("4.8(b) teams", f"team {j}", t)
for j, t in enumerate(["Run disk clean-up (temporary files, caches, old update files).", "Move large user files to cloud storage.", "If still below 15% free, expand or replace the disk."], 1):
    add("4.8(b) steps", f"step {j}", t)
HL = {"CPU use": True, "Memory use": False, "Free disk share": True, "Orion performance score": False, "Uptime": True, "Application crashes per day": False, "Driver error rows per day": True, "Battery health": False}
rd = [("CPU use", "9.7%", "4.9–19%", "above 35%", "Slow: 16% vs 9.7%"), ("Memory use", "61%", "52–74%", "above 85%", "Slow: 57% vs 61%"), ("Free disk share", "60%", "40–70%", "below 8.6%", "Disk space: 11% vs 60%"),
      ("Orion performance score", "92", "85–97", "below 72", "Slow: 91 vs 92"), ("Uptime", "4.9 days", "2.5–9.5 days", "above 21 days", "Boot: 2.8 days vs 4.9 days"), ("Application crashes per day", "0.29", "0–1.1", "above 55", "Crash: 0.29 vs 0.29"),
      ("Driver error rows per day", "0", "0–1", "above 2", "Driver reinstall: 0.43 vs 0"), ("Battery health", "82%", "71–98%", "below 44%", "Battery: 81% vs 82%")]
for k, a, b, c, d in rd:
    add("4.9 readings", k, f"{a} | {b} | {c} | {d} | highlighted={HL[k]}")
for k, v in [("Slow", "47%"), ("Driver reinstall", "17%"), ("Disk space", "12%"), ("Freezing", "7.4%"), ("Boot", "5.6%"), ("Crash", "5.6%"), ("Wi-Fi", "4%"), ("Battery", "1.6%")]:
    add("4.9 tickets by first issue", k, v)
add("4.9 hardware model X", "scored PCs", "0.27% (802 of 299,172)")
add("4.9 hardware model X", "scorable tickets", "13% (171 of 1,346)")
add("4.9 hardware model X", "Driver reinstall tickets", "36% (80 of 225)")
for k, a, b in [("Scorable tickets", "1,346 · 107,866 h", "1,346 · 107,866 h"), ("Predicted with the right issue", "341 · 6,039 h", "561 · 19,404 h"), ("Also the right fix", "225 · 2,858 h", "303 · 6,821 h"), ("Also the right team", "332 · 5,409 h", "486 · 14,035 h")]:
    add("4.10 chain", k, f"{a} | {b}")
for k, v in [("Top 0.1%", "6,050 h"), ("Top 0.25%", "14,650 h"), ("Top 1%", "64,650 h"), ("Top 5%", "207,750 h")]:
    add("4.10 per year", k, v)
for k, a, b, c in [("Right issue in top 3", "1,143", "1,131", "not significant"), ("Tickets, 0.1% list", "71", "65", "not significant"), ("Tickets, 0.25% list", "145", "152", "not significant"),
                   ("Tickets, 1% list", "341", "270", "significant: direct larger"), ("Tickets, 5% list", "561", "523", "significant: direct larger"), ("Hours, 0.1% list", "566", "1,102", "significant: mixed larger"),
                   ("Hours, 0.25% list", "1,370", "2,166", "significant: mixed larger"), ("Hours, 1% list", "6,039", "7,951", "not significant"), ("Hours, 5% list", "19,404", "16,298", "not significant")]:
    add("4.10 direct against mixed", k, f"{a} | {b} | {c}")
rows = []
for page, item, expected, got in exp:
    sh = got if got is not None else by.get((page, item), "(not shown)")
    rows.append({"page": page, "item": item, "expected": expected, "shown": sh, "same?": "yes" if sh == expected else "NO"})
with open(REP / "values_check.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["page", "item", "expected", "shown", "same?"])
    w.writeheader()
    w.writerows(rows)
bad = [r for r in rows if r["same?"] != "yes"]
print(len(rows), "values;", len(bad), "differ")
for r in bad:
    print(r)
