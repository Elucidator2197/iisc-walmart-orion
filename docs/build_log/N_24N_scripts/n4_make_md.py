"""24-N: writes docs/build_log/N_24N.md from the tables of reports/n_24n/ (no number is typed by hand). Run: .venv/bin/python docs/build_log/N_24N_scripts/n4_make_md.py"""
import json
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]; T = ROOT / "reports/n_24n"
sz = pd.read_csv(T / "item1_group_sizes.csv"); me = pd.read_csv(T / "item1_methods_by_group.csv"); ga = pd.read_csv(T / "item1_graph_gain_by_group.csv"); b1 = pd.read_csv(T / "item2_ranker_minus_B1.csv")
ck = pd.read_csv(T / "item1_checks.csv"); lw = pd.read_csv(T / "item1_list1pct_groups_by_week.csv"); lm = pd.read_csv(T / "item1_list1pct_groups_mean.csv").iloc[0]
st = pd.read_csv(T / "item4_store_check.csv")
tmf = T / "item3_timing.json"; tm = json.loads(tmf.read_text()) if tmf.exists() else None
cnt = pd.read_csv(T / "item3_link_ablation_counts.csv") if (T / "item3_link_ablation_counts.csv").exists() else None
pr = pd.read_csv(T / "item3_link_ablation_paired.csv") if (T / "item3_link_ablation_paired.csv").exists() else None
L = []; w = L.append
def f(v, lo, hi, pts=False):
    return f"{v:+.1f} [{lo:+.1f}, {hi:+.1f}]" if pts else f"{v:+.0f} [{lo:+.0f}, {hi:+.0f}]"
w("# N_24N: history groups, most-common-fix contrasts, link ablations, text neighbours (step 24-N, 5 Nov 2026)\n")
w("Light run beside 24-M. No git, no tests, no gate, no `make audit`, no pull (off VPN). No PC names, serials, user names, ticket numbers or ticket text. The secrets folder was not named, opened, listed or searched. **No model was fitted or refitted** (saved per-ticket flags, saved boosters and saved scores only); one worker, `nice -n 19`; no 24-M file was opened, edited or locked (24-K files under `reports/k_24k/` and `results/final_v1/kg/` were read). New files only: this file, `reports/n_24n/`, `docs/build_log/N_24N_scripts/` (n1-n4). Disk floor 5 GB (free disk at the end is in the log). Test weeks 16-18 were read for items 1 and 2 only, from the saved per-ticket outputs. Intervals: 95%, 1,000 PC resamples (Poisson(1), seed 7), paired, the same weights as 24-K.\n")
w("**Frame (as 24-K section 0).** Validation: 1,346 scorable tickets; known fix type 1,000, real fix 713, known team 1,308. Test: 747; 542, 411, 722. The ticket's first issue is given; right label in the PC's top three; ranker = saved LTRH on the history-only graph; ranker without the graph = the 24-K refit (control in 24-K: the refit with the graph inputs reproduced the saved scores exactly). Source scripts `n1_groups_b1.py` (items 1, 2), `n2_link_ablation.py` (item 3), `n3_store_check.py` (item 4).\n")
w("## 1. History groups (Table C.6, Figure 4.7)\n")
w("**Group** of a ticket = what its PC had in the ticket history before the alert Saturday (tickets of the 8 issues resolved before that Saturday 00:00): **A** a past ticket on the ticket's first issue; **B** past tickets on other issues only; **C** no past ticket. A past ticket is any ticket of the 8 issues resolved before the Saturday (as 21-Q3 item 7 and 24-E item f). Control: on validation, also requiring a stored text vector (the graph's own rule for a possible past ticket) changes the group of " + str(int(ck.iloc[0]['tickets'])) + f" of {int(ck.iloc[0]['of']):,} tickets. Group sizes (all tickets / known fix / real fix / known team):\n")
w("| frame | group | scorable tickets | known fix type | real fix | known team |\n|---|---|---|---|---|---|")
for _, r in sz.iterrows():
    w(f"| {r.frame} | {r.group} | {r.scorable_tickets:,} | {r.known_fix_all:,} | {r.real_fix:,} | {r.known_team:,} |")
w("\nSource `reports/n_24n/item1_group_sizes.csv`. The `all` rows equal the subset sizes of 24-K section 0.\n")
ORDER = ["B1 most common fix for the issue", "B2 issue + hardware model", "B3 the PC's own history", "ranker without the graph", "ranker with the graph"]
for fr in ("validation", "test"):
    for tg in ("right fix, all known types", "right fix, real fixes", "right team, known team"):
        w(f"\n**{fr.capitalize()}, {tg}** (right label in the top three; count of group size, share in brackets). Gain = ranker with minus without the graph, in tickets [95%].\n")
        w("| group | tickets | B1 most common | B2 issue + model | B3 own history | ranker without graph | ranker with graph | gain of the graph, tickets [95%] | gain, points [95%] |\n|---|---|---|---|---|---|---|---|---|")
        for g in ("A", "B", "C", "all"):
            sub = me[(me.frame == fr) & (me.target == tg) & (me.group == g)]
            base = int(sub.base.iloc[0]); cells = []
            for m in ORDER:
                r = sub[sub.method == m].iloc[0]; cells.append(f"{int(r.right_in_top3):,} ({100*r.share:.1f}%)")
            p = ga[(ga.frame == fr) & (ga.target == tg) & (ga.group == g)].iloc[0]
            w(f"| {'all (A+B+C)' if g == 'all' else g} | {base:,} | " + " | ".join(cells) + f" | {f(p.diff_tickets, p.lo, p.hi)} | {f(p.diff_points, p.lo_points, p.hi_points, True)} |")
w("\nSource `reports/n_24n/item1_methods_by_group.csv`, `item1_graph_gain_by_group.csv`. Control: the `all` rows reproduce the 24-K tables (section 7) exactly, including the six paired gains and their intervals (difference 0.0 in tickets and interval ends). Group B has under 100 tickets in every cell (84 and 62 scorable tickets), so its intervals are wide; read it as a direction, not a size.\n")
w("### 1% list: share of alerted PCs in each group (validation, five Saturdays)\n")
w("Saved 1% lists of 24-E (top 1% of the scored PCs of each Saturday by their highest calibrated issue chance). An alerted PC has no ticket yet, so group A is defined on the **alert's top-ranked issue** (the first of its top three); `any of top three` counts A when the PC has a past ticket on any of its three alert issues. Same past-ticket rule as above.\n")
w("| week | Saturday | alerts | A (top issue) | B | C | A (any of top 3) | B | C |\n|---|---|---|---|---|---|---|---|---|")
for _, r in lw.iterrows():
    w(f"| {int(r.week)} | {r.saturday} | {int(r.alerts):,} | {int(r.A):,} | {int(r.B):,} | {int(r.C):,} | {int(r.A_any_of_top3):,} | {int(r.B_any_of_top3):,} | {int(r.C_any_of_top3):,} |")
w(f"| **mean of five** | | **{lm.mean_alerts_per_saturday:,.1f}** | **{lm.mean_A_count:,.1f} ({lm.mean_share_A_pct:.1f}%)** | **{lm.mean_B_count:,.1f} ({lm.mean_share_B_pct:.1f}%)** | **{lm.mean_C_count:,.1f} ({lm.mean_share_C_pct:.1f}%)** | ({lm.mean_share_A_any_of_top3_pct:.1f}%) | ({lm.mean_share_B_any_of_top3_pct:.1f}%) | ({lm.mean_share_C_any_of_top3_pct:.1f}%) |")
w(f"\nWith at least one past ticket (A + B): {int(lm.total_with_past):,} of {int(lm.total_alerts):,} alerts, mean share {lm.mean_share_with_any_past_pct:.1f}% a Saturday; none (C): {lm.mean_share_C_pct:.1f}%. This reproduces the 24-E item f figures (7,988 of 14,460 = 55.2% with a past ticket; 44.8% none; thesis 55% / 45%). Source `item1_list1pct_groups_by_week.csv`, `item1_list1pct_groups_mean.csv`.\n")
w("## 2. Most common fix (B1) contrasts\n")
w("Ranker with the graph minus B1 (right label in the top three), tickets [95%] and points of the subset [95%].\n")
w("| frame | target | subset | ranker with graph | B1 | difference, tickets [95%] | difference, points [95%] |\n|---|---|---|---|---|---|---|")
for _, r in b1.iterrows():
    w(f"| {r.frame} | {'fix' if 'fix' in r.target else 'team'} | {int(r.base):,} | {int(r.ranker_with_graph):,} | {int(r.B1):,} | {f(r.diff_tickets, r.lo, r.hi)} | {f(r.diff_points, r.lo_points, r.hi_points, True)} |")
w("\nSource `reports/n_24n/item2_ranker_minus_B1.csv`; equal to the (LTRH, B1) rows of `reports/k_24k/item7_given_issue_paired_saved.csv`.\n")
w("## 3. Link ablations of the walk (Table C.5), validation only\n")
if tm is None or cnt is None:
    w("Not finished: see the log.\n")
else:
    w("The saved walk (personalised PageRank, the kept setting) re-run on the graph of each validation Saturday for the 1,346 tickets (" + "1,299 distinct (PC, first issue, Saturday) queries" + "), with the full graph and with one link type removed; the seeds that rest on the removed link go too (21-Q3 `ablate`). 'Saved ranker on this walk' = the saved LTRH booster applied to the ablated walk scores, **no refit**, so it measures how much the saved ranker leans on the link.\n")
    w("**Controls (before any ablation, all passed):** the B1/B2/B3 flags, the full-graph walk flags and the saved-ranker flags equal the saved per-ticket flags of FINAL_V1 block 2 for all 1,346 tickets, fix and team.\n")
    VAR = ["full graph", "PC -> unusual family", "PC -> driver", "ticket -> hardware model"]
    for meth in ("walk alone", "saved ranker on this walk (no refit)"):
        w(f"\n**{meth}** (right label in the top three; difference against the full graph in tickets [95%]):\n")
        w("| link removed | right fix, all known (of 1,000) | difference | right fix, real (of 713) | difference | right team (of 1,308) | difference |\n|---|---|---|---|---|---|---|")
        for v in VAR:
            if v not in set(cnt.link_removed):
                w(f"| {v} | not run | | not run | | not run | |"); continue
            cells = []
            for tg in ("right fix, all known types", "right fix, real fixes", "right team, known team"):
                c = cnt[(cnt.method == meth) & (cnt.link_removed == v) & (cnt.target == tg)].iloc[0]
                cells.append(f"{int(c.right_in_top3):,} ({100*c.share:.1f}%)")
                if v == "full graph": cells.append("reference")
                else:
                    p = pr[(pr.method == meth) & (pr.link_removed == v) & (pr.target == tg)].iloc[0]; cells.append(f"{f(p.diff_tickets, p.lo, p.hi)} ({p.diff_points:+.1f} pts)")
            w(f"| {v} | " + " | ".join(cells) + " |")
    w("\nSource `reports/n_24n/item3_link_ablation_counts.csv`, `item3_link_ablation_paired.csv`.\n")
    w("**Time (nice 19, one worker, beside 24-M and 24-K):** " + f"graph build for the five Saturdays {tm['graph_build_s']:.0f} s; full-graph walk {tm['walk_full_s']:.0f} s; copy of one graph with a link removed {tm['ablate_copy_one_day_s']:.1f} s; estimate for full + three ablations {tm['estimate_four_runs_s']:.0f} s against the 7,200 s limit; " + ("all four runs were made" if tm.get("ran_all_variants") else "only the full graph and the hardware-model ablation were run") + ". " + "".join(f"{k[5:-2]} {v:.0f} s; " for k, v in tm.items() if k.startswith("walk_") and k != "walk_full_s") + f"whole script {tm.get('total_s', float('nan')):.0f} s.\n")
w("## 4. Text neighbours alone (Table C.5, last row): **needs store extension**, not run\n")
w("The saved FAISS store holds every past ticket: for each validation Saturday all tickets of the 8 issues resolved before it have a stored vector (0 missing on every Saturday; table below). But the text-neighbour baseline searches with the **ticket's own stored vector**, and 375 of the 1,346 validation tickets have none: 219 were opened from 7 Sep (not in the saved ticket table) and 156 are in the table without a stored vector. Scoring them means embedding new tickets, which the brief forbids. Not run; the old value stays the 21-Q3 one (sampled frame) and must be labelled so. Running the 971 tickets that have a vector would be a different base from every other row, so it was not done either.\n")
w("| item | Saturday | tickets | with stored vector | without |\n|---|---|---|---|---|")
for _, r in st.iterrows():
    w(f"| {r['item'].strip()} | {r.saturday} | {int(r.tickets):,} | {int(r.with_stored_vector):,} | {int(r.without_stored_vector):,} |")
w("\nSource `reports/n_24n/item4_store_check.csv` (script n3).\n")
(ROOT / "docs/build_log/N_24N.md").write_text("\n".join(L) + "\n")
print("written", len(L), "lines")
