"""21-H step 5: writes docs/build_log/HISTORY_SPLIT_V1.md from the JSON files of steps 2 and 3."""
import json, sys
from pathlib import Path

OUT = Path(sys.argv[1])
M = json.load(open(OUT / "h2_metrics.json"))
A = json.load(open(OUT / "h3_alerts.json"))
meth = M["meth"]
N = M["names"]
GN = {"A": "A. past ticket, same issue", "B": "B. past tickets, none about this issue", "C": "C. no past ticket", "ALL": "All validation tickets"}


def cell(h, n):
    return f"{h} ({100 * h / n:.1f}%)"


def table(kind, label):
    R = M[kind]
    lines = [f"| Group | Tickets | " + " | ".join(N[m] for m in meth) + " |", "|---|---|" + "---|" * len(meth)]
    for g in ("A", "B", "C", "ALL"):
        r = R[g]
        lines.append(f"| {GN[g]} | {r['n']} | " + " | ".join(cell(r["hits"][m], r["n"]) for m in meth) + " |")
    lines += ["", f"Paired difference, {label}: ranker with the graph minus ranker without it (right label in the top 3; points = percentage points of the group's tickets; interval = 95%, 1,000 PC resamples):", "",
              "| Group | Tickets | Difference (tickets) | Difference (points) | 95% interval (points) |", "|---|---|---|---|---|"]
    for g in ("A", "B", "C", "ALL"):
        r = R[g]
        d = r["diff"]
        if d["small"]:
            lines.append(f"| {GN[g]} | {r['n']} | {d['tickets']:+d} | {d['pts']:+.1f} | too small (under 30 tickets) |")
        else:
            lines.append(f"| {GN[g]} | {r['n']} | {d['tickets']:+d} | {d['pts']:+.1f} | [{d['lo_pts']:+.1f}, {d['hi_pts']:+.1f}] |")
    return "\n".join(lines)


fx, tm = M["fixtype"], M["team"]


def sh(R, g):
    return 100 * R[g]["n"] / R["ALL"]["n"]


def gain(R, g, a, b):
    return R[g]["hits"][a] - R[g]["hits"][b]


md = f"""# HISTORY_SPLIT_V1: fix type and team by the PC's ticket history (step 21-H, 4 Nov 2026)

Read-only on saved scores. Nothing was trained, scored or re-scored; no pull, off VPN; the test weeks W37-W41 were not read (validation Saturdays W32-W36, 8 Aug to 5 Sep 2026). One process at a time, `nice -n 19`; free disk stayed above 14 GB; 21-W and 21-R were not touched. No git, no tests, no gates, no `make audit`. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file.

## What was done

* **Tickets and scores.** The validation (ticket, issue) pairs of compare_v1 (1,718 pairs; the order and the issue of every pair were checked against the saved `reference.npz`). As in COMPARE_V1 only the ticket's first issue is asked ("given the true issue"): **970 tickets with a fix type, 1,305 with a team** (both counts reproduced). Scores are the saved validation scores of `results/compare_v1/kg/scores/` at the setting chosen on the training weeks (never on validation); the ranker without the graph is the saved score file of `improve_v1` item 2. Overall hit@3 reproduces the published values (fix types B1 36.5, B2 50.3, B3 50.7, PageRank 51.6, ranker 54.0, ranker without graph 50.8; team 46.3, 70.6, 71.6, 72.5, 75.3, 71.1).
* **History groups.** Past ticket = a ticket of the 8 issues resolved before the alert Saturday (the saved ticket table, W05 to W36). A: at least one past ticket about the same issue as the question; B: past tickets but none about this issue; C: no past ticket. Requiring a text vector on the past ticket (the graph's own rule) changes the group of 0 of the 1,718 pairs.
* **B4 (text nearest neighbours)** was dropped from compare_v1 and has no compare_v1 scores. The scores saved by kg_v2 for the same validation queries were used (50 fix types; the 9 generic types' columns removed to get the 41 kept types; team unchanged). Its overall hit@3 is 42.6 (fix types) and 62.7 (team). It was not retuned, so read it as the old B4, not a compare_v1 candidate.
* **Interval.** Difference per ticket (ranker with minus without the graph), resampling PCs with Poisson(1) weights, 1,000 times, same seed as the other tables; the interval is on the group's rate. Every group has at least 30 tickets, so every group has an interval.

## Fix types: right fix type in the top 3 (given the true issue)

{table("fixtype", "fix types")}

## Support team: right team in the top 3 (given the true issue)

{table("team", "team")}

PCs per group (fix types): A {fx['A']['pcs']}, B {fx['B']['pcs']}, C {fx['C']['pcs']}; (team): A {tm['A']['pcs']}, B {tm['B']['pcs']}, C {tm['C']['pcs']}. Most PCs have one ticket in the validation weeks, so the PC resamples behave like ticket resamples.

## The same split for the PCs on the 1% list (direct model, weekly A4)

The 1% Saturday list of the direct model was rebuilt with the stored list function on the saved weekly scores of every scorable PC: {A['alerts']:,} alerts over the 5 Saturdays (equals the saved total). The group is that of the alerted PC and the issue the alert names, as of the alert Saturday.

| | Alerts (PC, issue, Saturday) | A: same issue | B: other issues only | C: no past ticket | Distinct PCs | of them A | B | C |
|---|---|---|---|---|---|---|---|---|
| 1% list, W32-W36 | {A['alerts']:,} | {A['A']:,} ({100 * A['A'] / A['alerts']:.1f}%) | {A['B']:,} ({100 * A['B'] / A['alerts']:.1f}%) | {A['C']:,} ({100 * A['C'] / A['alerts']:.1f}%) | {A['pcs']:,} | {A['pcsA']:,} | {A['pcsB']:,} | {A['pcsC']:,} |

By Saturday (alerts A / B / C): """ + "; ".join(f"W{w} {v['A']:,} / {v['B']:,} / {v['C']:,}" for w, v in A["by_week"].items()) + f""".

Distinct PCs are grouped at their first alert. A PC can be alerted again after its alert closes, so the 4,264 PCs carry the 14,460 alerts. 55.2% of the alerts have a past ticket (KG_FACTS_V1 had 55.0% from an approximate rebuild of the list; this one uses the stored list function).

## Reading

1. The hardware-model counts (B2 over B1) help in every group and most where most tickets are: fix types {gain(fx, 'A', 'B2', 'B1'):+d} / {gain(fx, 'B', 'B2', 'B1'):+d} / {gain(fx, 'C', 'B2', 'B1'):+d} tickets and team {gain(tm, 'A', 'B2', 'B1'):+d} / {gain(tm, 'B', 'B2', 'B1'):+d} / {gain(tm, 'C', 'B2', 'B1'):+d} in A / B / C; with a same-issue past ticket the PC's own last fix is the strongest single input (B3 over B2: fix types {gain(fx, 'A', 'B3', 'B2'):+d}, team {gain(tm, 'A', 'B3', 'B2'):+d}), and the graph adds nothing there ({fx['A']['diff']['tickets']:+d} [{fx['A']['diff']['lo_pts']:+.1f}, {fx['A']['diff']['hi_pts']:+.1f}] points fix types, {tm['A']['diff']['tickets']:+d} [{tm['A']['diff']['lo_pts']:+.1f}, {tm['A']['diff']['hi_pts']:+.1f}] team).
2. The graph's score helps where the PC has no same-issue past ticket: in C it adds {fx['C']['diff']['tickets']:+d} fix-type and {tm['C']['diff']['tickets']:+d} team tickets (intervals above 0), and in B the largest gain per ticket, team {tm['B']['diff']['pts']:+.1f} points [{tm['B']['diff']['lo_pts']:+.1f}, {tm['B']['diff']['hi_pts']:+.1f}] on only {tm['B']['n']} tickets and fix types {fx['B']['diff']['pts']:+.1f} points [{fx['B']['diff']['lo_pts']:+.1f}, {fx['B']['diff']['hi_pts']:+.1f}] on {fx['B']['n']} (interval touches 0), and PageRank alone is far ahead of B2 / B3 for team in B ({tm['B']['hits']['PR']} of {tm['B']['n']} against {tm['B']['hits']['B2']} / {tm['B']['hits']['B3']}); C holds {sh(fx, 'C'):.0f}% (fix types) and {sh(tm, 'C'):.0f}% (team) of the validation tickets, so it carries the overall gain.
3. On the 1% list the groups are very different from the tickets: {100 * A['A'] / A['alerts']:.0f}% of the alerts are A and {100 * A['C'] / A['alerts']:.0f}% C (against {sh(fx, 'A'):.0f}% and {sh(fx, 'C'):.0f}% of validation tickets), so a live alert more often has a same-issue past ticket than a ticket does, where the PC's own last fix already does most of the work; the {100 * (A['B'] + A['C']) / A['alerts']:.0f}% of alerts in B and C are where the graph's gain would apply (not measured on the alerts here).

## Limits

* The groups are by the PC's history, not a random split: A tickets are repeat cases (PCs that had the same issue before), so differences between groups mix history with other differences between those PCs. The tickets of B are few (51 fix types, 71 team): read their points with the interval, not alone.
* The ranker with and without the graph is one fit each, one seed (as in IMPROVE_V1 item 2); seed noise of the fit is not in the interval, which resamples PCs only.
* The comparison with the 1% list is counts only: the model's right-fix numbers were not computed on the alerts here (an alert caught a ticket in only some cases; that is KG_FACTS_V1 / COMPARE_V1 part c).
* Methods are at the settings chosen on the training weeks of compare_v1; ties at the edge of the top 3 follow `hit_arrays` of compare_v1.

Scripts: `docs/build_log/HISTORY_SPLIT_V1_scripts/` (h1_prep.py groups, h2_metrics.py hit counts and intervals, h3_alerts.py the 1% list, h4_check.py history rule check, h5_doc.py this file).
"""
Path(sys.argv[2]).write_text(md)
print(md)
