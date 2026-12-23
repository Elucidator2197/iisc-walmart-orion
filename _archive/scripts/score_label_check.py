#!/usr/bin/env python3
"""Score the blind label check after the sheets are filled -> DECISION.md (v4 or v5, and which v5 rules stay).

  python3 scripts/score_label_check.py [--dir runs/<date>_label_check]

Reads label_sheet.xlsx (+ second_rater.xlsx if filled) and the keys written by scripts/build_label_check.py.
Rules (fixed before labels; runs/<date>_label_check/GOLD_PROTOCOL_amendment_DRAFT.md):
  * per group: precision = yes / (yes + no), unsure and blank left out, 95% Wilson interval;
  * a rule that ADDS device health stays if the Wilson lower end is above 0.50 (30 judged tickets: >= 21 yes); a group
    with fewer than 30 tickets stays if more than half are yes;
  * a rule that REMOVES device health stays if the share of truly device-health tickets is low enough to raise F1:
    Wilson upper end below 0.25; a group with fewer than 30 tickets: fewer than a quarter yes;
  * physical damage: how many tickets the rater put in the "physical damage" category (the flag stays either way);
  * controls: agreement with both versions; Cohen's kappa on device_health if second_rater.xlsx is filled;
  * v5 (with the rules that stay) replaces v4 if at least one rule stays; otherwise v4 stays;
  * undecided (added 2026-10-22, before the decision): a rule group whose 95% interval still straddles its cut-off
    (adds: lower end <= 0.50 < upper end; removals: lower end < 0.25 <= upper end) is undecided; then no decision is
    written and next_rows.txt lists up to 40 unlabelled row numbers from the undecided groups (most borderline group
    first = point estimate closest to its cut-off; the file is sorted and names no group).
  * a group still undecided after all its rows are labelled fails its keep test (added 2026-10-22): an add rule is
    dropped, a removal is not applied (that group stays as in v4).
  * a group that stays undecided whatever its remaining blank rows are answered (yes, no or unsure) also fails its
    keep test now, and its blank rows are listed as unable to change the result (added 2026-10-22).
Only rows with device_health filled count; a group's size for the under-30 rule is its number of sampled tickets.
The decision uses all sampled tickets; precision on tickets of usable PCs (key column usable_pc) is reported for the
record only.
"""

import argparse
import json
import math
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
Z = 1.959964
ADD_MIN_LOWER, REMOVE_MAX_UPPER, FULL_GROUP = 0.50, 0.25, 30
KAPPA_MIN, CONTROL_MIN = 0.6, 0.8
SHEET_COLS = ["row", "id", "title", "description", "fix_section", "work_notes", "device_health", "category", "notes"]


def wilson(k, n):
    """95% Wilson score interval for k successes out of n (None, None if n == 0)."""
    if n == 0:
        return None, None
    p = k / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def read_sheet(path):
    from openpyxl import load_workbook
    ws = load_workbook(path, read_only=True, data_only=True)["label check"]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() if h is not None else "" for h in rows[0]]      # by header name: columns may be added
    missing = [c for c in SHEET_COLS if c not in head]
    if missing:
        sys.exit(f"{path.name}: missing columns {missing}")
    idx = [head.index(c) for c in SHEET_COLS]
    df = pd.DataFrame([[r[i] if i < len(r) else None for i in idx] for r in rows[1:]], columns=SHEET_COLS)
    df = df[df["row"].notna()].copy()
    df["row"] = df["row"].astype(int)
    for c in ("device_health", "category", "notes"):
        df[c] = df[c].fillna("").astype(str).str.strip()
    df["device_health"] = df["device_health"].str.lower()
    return df


def kappa(a, b):
    """Cohen's kappa of two label lists (same length)."""
    cats = sorted(set(a) | set(b))
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in cats)
    return None if pe == 1 else (po - pe) / (1 - pe)


def verdict(kind, yes, no, size):
    """'stays' / 'dropped' / 'undecided' for a rule group ('adds' or 'removes') with the fixed cut-offs."""
    n = yes + no
    if n == 0:
        return "undecided"
    lo, hi = wilson(yes, n)
    if kind == "adds":
        if lo <= ADD_MIN_LOWER < hi:
            return "undecided"
        ok = lo > ADD_MIN_LOWER if size >= FULL_GROUP else yes > n / 2
    else:
        if lo < REMOVE_MAX_UPPER <= hi:
            return "undecided"
        ok = hi < REMOVE_MAX_UPPER if size >= FULL_GROUP else yes < n / 4
    return "stays" if ok else "dropped"


def fmt(x, d=2):
    return "-" if x is None else f"{x:.{d}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="label-check folder (default: the latest runs/*_label_check)")
    a = ap.parse_args()
    d = Path(a.dir).resolve() if a.dir else sorted((ROOT / "runs").glob("*_label_check"))[-1]
    key = pd.read_csv(d / "label_key.csv")
    sheet = read_sheet(d / "label_sheet.xlsx")
    m = key.merge(sheet[["row", "id", "device_health", "category"]], on="row", suffixes=("", "_sheet"))
    if not (m["id"] == m["id_sheet"]).all():
        sys.exit("label_sheet.xlsx rows do not match label_key.csv (rows re-ordered or edited?)")
    bad = sorted(set(m["device_health"]) - {"", "yes", "no", "unsure"})
    if bad:
        sys.exit(f"unexpected device_health values: {bad}")
    sample = json.load(open(d / "sample.json"))["groups"] if (d / "sample.json").exists() else {}
    judged_any = (m["device_health"] != "").sum()
    if judged_any == 0:
        sys.exit("label_sheet.xlsx has no device_health answers yet")

    lines, stay, groups = [], [], []
    for g, x in m.groupby("group", sort=False):
        yes, no = int((x["device_health"] == "yes").sum()), int((x["device_health"] == "no").sum())
        uns, blank = int((x["device_health"] == "unsure").sum()), int((x["device_health"] == "").sum())
        n = yes + no
        lo, hi = wilson(yes, n)
        prec = yes / n if n else None
        size = len(x)
        u = x[x["usable_pc"] == "yes"] if "usable_pc" in x else x.iloc[0:0]
        uy, un = int((u["device_health"] == "yes").sum()), int((u["device_health"] == "no").sum())
        ulo, uhi = wilson(uy, uy + un)
        row = {"group": g, "tickets": size, "labelled": yes + no + uns, "yes": yes, "no": no, "unsure": uns, "blank": blank,
               "share_yes": prec, "lo": lo, "hi": hi, "verdict": "", "usable_tickets": len(u), "usable_yes": uy,
               "usable_no": un, "usable_share": uy / (uy + un) if uy + un else None, "usable_lo": ulo, "usable_hi": uhi}
        if g.startswith(("adds: ", "removes: ")):
            kind = g.split(":")[0]
            row["verdict"] = verdict(kind, yes, no, size)
            row["cut"] = ADD_MIN_LOWER if kind == "adds" else REMOVE_MAX_UPPER
            row["blank_rows"] = sorted(x.loc[x["device_health"] == "", "row"].astype(int))
            settled = blank > 0 and all(verdict(kind, yes + a, no + b, size) == "undecided"
                                        for a in range(blank + 1) for b in range(blank + 1 - a))
            if settled:
                row["settled_rows"] = row["blank_rows"]
            if row["verdict"] == "undecided" and (blank == 0 or settled):  # fails its keep test
                why = "undecided whatever the blank rows say" if settled else "undecided with all rows labelled"
                row["verdict"] = f"dropped ({why})" if kind == "adds" else f"not applied ({why})"
            if row["verdict"] == "stays":
                stay.append(g.split(": ", 1)[1])
            u_all = sample.get(g, {})
            if u_all and u_all.get("sampled_usable_pc") == u_all.get("population_usable_pc") and len(u):
                row["usable_verdict"] = verdict(kind, uy, un, len(u))
                if row["usable_verdict"] == "undecided" and (u["device_health"] == "").sum() == 0:
                    row["usable_verdict"] = ("dropped (undecided with all rows labelled)" if kind == "adds"
                                             else "not applied (undecided with all rows labelled)")
        elif g == "physical damage":
            row["verdict"] = f"{int((x['category'] == 'physical damage').sum())} of {size} put in category physical damage"
        elif g.startswith("control: "):
            agree = yes if "both device health" in g else no
            row["agreement"] = agree / n if n else None
            row["verdict"] = f"agrees with both versions on {agree} of {n} judged ({fmt(row['agreement'])})"
        groups.append(row)

    # second rater
    kap = kap_yn = None
    n_overlap = 0
    sec_path = d / "second_rater.xlsx"
    if sec_path.exists():
        sec = read_sheet(sec_path)
        if (sec["device_health"] != "").any():
            j = sec.merge(m[["id", "device_health"]], on="id", suffixes=("_2", "_1"))
            j = j[(j["device_health_1"] != "") & (j["device_health_2"] != "")]
            n_overlap = len(j)
            kap = kappa(j["device_health_1"].tolist(), j["device_health_2"].tolist())
            yn = j[j["device_health_1"].isin(["yes", "no"]) & j["device_health_2"].isin(["yes", "no"])]
            kap_yn = kappa(yn["device_health_1"].tolist(), yn["device_health_2"].tolist())

    ctrl = [g for g in groups if g["group"].startswith("control: ")]
    ctrl_n = sum(g["yes"] + g["no"] for g in ctrl)
    ctrl_agree = sum((g["yes"] if "both device health" in g["group"] else g["no"]) for g in ctrl)
    ctrl_share = ctrl_agree / ctrl_n if ctrl_n else None
    undecided = [g for g in groups if g["verdict"] == "undecided"]
    decision = "undecided - no decision yet" if undecided else ("v5" if stay else "v4")
    nxt = d / "next_rows.txt"
    if undecided:
        order = sorted(undecided, key=lambda g: abs((g["share_yes"] if g["share_yes"] is not None else g["cut"]) - g["cut"]))
        pick = []
        for g in order:
            pick += g["blank_rows"][:40 - len(pick)]
        nxt.write_text("\n".join(str(r) for r in sorted(pick)) + "\n")
    elif nxt.exists():
        nxt.unlink()
    notes = []
    for g in groups:
        if g.get("settled_rows"):
            notes.append(f"{g['group']}: row(s) {', '.join(map(str, g['settled_rows']))} left unlabelled - every possible "
                         "answer (yes, no or unsure) leaves the 95% interval straddling the cut-off, so the group fails "
                         "its keep test whatever is answered; the row(s) cannot change the result")
    if kap is not None and kap < KAPPA_MIN:
        notes.append(f"kappa {kap:.2f} is below {KAPPA_MIN}: the definition needs a calibration round before use")
    if ctrl_share is not None and ctrl_share < CONTROL_MIN:
        notes.append(f"controls agree with both versions on only {ctrl_share:.0%}: check the definition or the rater")
    if (m["device_health"] == "").any():
        notes.append(f"{int((m['device_health'] == '').sum())} rows are still blank")

    table = ["| group | tickets | labelled | yes | no | unsure | blank | yes / (yes + no) | 95% Wilson | result |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for g in groups:
        table.append(f"| {g['group']} | {g['tickets']} | {g['labelled']} | {g['yes']} | {g['no']} | {g['unsure']} | {g['blank']} | "
                     f"{fmt(g['share_yes'])} | {fmt(g['lo'])} - {fmt(g['hi'])} | {g['verdict']} |")
    utable = ["| group | usable-PC tickets | yes | no | yes / (yes + no) | 95% Wilson |", "|---|---:|---:|---:|---:|---|"]
    for g in groups:
        utable.append(f"| {g['group']} | {g['usable_tickets']} | {g['usable_yes']} | {g['usable_no']} | "
                      f"{fmt(g['usable_share'])} | {fmt(g['usable_lo'])} - {fmt(g['usable_hi'])} |")
    rem = [g for g in groups if g["group"].startswith("removes: ")]
    out = d / "DECISION.md"
    out.write_text(f"""# Label check: decision

Scored {date.today()} from `{d.name}/label_sheet.xlsx` by `scripts/score_label_check.py`.

## Decision: **{decision}**

{(f"{len(undecided)} rule groups are undecided (their 95% interval still straddles the cut-off): label the "
  f"{len(pick)} rows in next_rows.txt and score again. Groups decided so far are in the table; this is not a "
  "decision.") if undecided else
 ('v5 replaces v4 with these rules: ' + ', '.join(stay) + '.' if stay else 'No v5 rule passed: v4 stays the label version.')
 + ' Rules not listed are dropped from v5. Physical damage keeps its own flag either way.'}

{'' if undecided else chr(10).join([
    "**Final result**",
    "",
    "- v5 = v4 with " + (" and ".join(("the removal applied: " if r.startswith("removes: ") else "the rule added: ")
                                      + r.split(": ", 1)[1] for r in [g["group"] for g in groups if g["verdict"] == "stays"]))
    + " (" + ", ".join(("those tickets are not device health" if r.startswith("removes: ") else "those tickets are device health")
                       for r in [g["group"] for g in groups if g["verdict"] == "stays"]) + "; every other ticket keeps its v4 label).",
    "- Physical damage keeps its own flag (`physical_damage`) and stays out of the prediction labels: neither device "
    "health nor healthy; the PC is left out of any example whose label window holds the ticket. Ticket side: hardware.",
    "- Rules that add device health, all dropped: " + (", ".join(g["group"].split(": ", 1)[1] + " (" + g["verdict"] + ")"
                                                      for g in groups if g["group"].startswith("adds: ")
                                                      and g["verdict"] != "stays") or "none") + ".",
    "- Removals not applied (those tickets stay as in v4): " + (", ".join(g["group"].split(": ", 1)[1] + " (" + g["verdict"] + ")"
                                                      for g in groups if g["group"].startswith("removes: ")
                                                      and g["verdict"] != "stays") or "none") + "."])}

{chr(10).join('- ' + n for n in notes) if notes else '- No warnings.'}

## Per group

{chr(10).join(table)}

- Rules that add device health stay if the 95% Wilson lower end of yes / (yes + no) is above {ADD_MIN_LOWER:.2f}
  (30 judged: at least 21 yes); groups under {FULL_GROUP} tickets: more than half yes.
- Rules that remove device health stay if the Wilson upper end of the truly-device-health share is below
  {REMOVE_MAX_UPPER:.2f} (groups under {FULL_GROUP} tickets: fewer than a quarter yes). Removed tickets that were really
  device health: {', '.join(f"{g['group'][9:]} {g['yes']} of {g['yes'] + g['no']} judged" for g in rem)}.
- Controls: agree with both versions on {ctrl_agree} of {ctrl_n} judged tickets ({fmt(ctrl_share)}).

## Usable-PC tickets (for the record; not used for the decision)

Groups whose every usable-PC ticket is in the sheet, decided on those tickets alone: {', '.join(f"{g['group']}: {g['usable_verdict']} (all tickets: {g['verdict']})" for g in groups if 'usable_verdict' in g) or 'none'}.

{chr(10).join(utable)}

## Second rater

{f"Cohen's kappa on device_health over {n_overlap} tickets both answered: {fmt(kap)} (yes / no / unsure); "
 f"{fmt(kap_yn)} on the tickets both answered yes or no." if kap is not None else "second_rater.xlsx is not filled: no kappa."}
""")
    print(out.read_text())


if __name__ == "__main__":
    main()
