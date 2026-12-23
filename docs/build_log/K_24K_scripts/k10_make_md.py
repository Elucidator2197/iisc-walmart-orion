"""24-K: writes docs/build_log/K_24K.md and reports/k_24k/table_C1_paired_differences.csv from the saved tables of k1-k9 (numbers are read, old thesis values are typed with their source)."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT)
import numpy as np, pandas as pd
R = ROOT / "reports/k_24k"
f0 = lambda x: f"{x:,.0f}"
def _g(r, k): return getattr(r, k) if hasattr(r, "_fields") else r[k]
def ci(r, k="diff", lo="lo", hi="hi"): return f"{_g(r, k):+,.0f} [{_g(r, lo):+,.0f}, {_g(r, hi):+,.0f}]"
def md(rows, head): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])
S = pd.read_csv(R / "item0_subset_sizes.csv"); V = pd.read_csv(R / "item_variants_validation.csv").set_index("variant"); SP = pd.read_csv(R / "item_signals_paired_validation.csv")
G = pd.read_csv(R / "item7_given_issue_all_methods.csv"); GP = pd.read_csv(R / "item7_given_issue_paired_all.csv"); TR = pd.read_csv(R / "item8_triage_vs_ranker.csv"); TS = pd.read_csv(R / "item8_validation_refit_vs_saved.csv")
out = []
A = out.append
A("""# K_24K: every validation number on the weekly frame (1,346 scorable tickets), every test number on the 747 (step 24-K, 5 Nov 2026)

Replaces 24-J (stopped before any result was written; its few files are in `reports/j_24j/` and `docs/build_log/J_24J_scripts/`, not used). No git, no tests, no gate, no `make audit`, no pull (off VPN). No PC names, serials, user names, ticket numbers or ticket text (hashed keys only in `reports/k_24k/_work/`). The secrets folder was not named, opened, listed or searched. New files only: this file, `reports/k_24k/`, `models/k_24k/`, `docs/build_log/K_24K_scripts/` (k1-k10; `J_24J_scripts/jcommon.py` is reused). No setting was changed. Test weeks 16-18 were opened for the given-issue, triage and end-to-end items only (k2, k3, k4); the variant fits and the validation scoring pass read validation days only. Intervals: 95%, 1,000 PC resamples (Poisson(1), seed 7), paired. I read your message "you should have all 11 workers" as lifting "one heavy process at a time"; the triage refit and the wave-1 variant fits ran at the same time (disk stayed at 25 GB).

**Frame.** Validation = the weekly scoring of every eligible PC on Saturdays 8 Aug - 5 Sep (weeks 11-15) and the 1,346 scorable tickets of the eight issues (107,866 h): opened in the 7 days after the Saturday on a PC scored that Saturday. Named right = any issue of the ticket in the PC's top three. One fleet list at 0.1 / 0.25 / 1 / 5%. Test = the same on 12, 19, 26 Sep (weeks 16-18): 747 tickets (43,062 h).

## 0. Subset sizes (used everywhere below)

""")
A(md([[r.frame, f0(r.scorable_tickets), f0(r.hours), f0(r.known_fix_type_41), f0(r.real_fix_not_note_only), f0(r.known_resolving_team), f0(r.known_team_in_205)] for r in S.itertuples()], ["frame", "scorable tickets", "hours", "known fix type (41)", "real fix (not note-only)", "known resolving team", "of them in the 205 saved teams"]))
A("\nSource `reports/k_24k/item0_subset_sizes.csv` (script k1; from the per-ticket flags of FINAL_V1 block 2 restricted to the scorable tickets).\n")
# --- algorithms
oldalg = {"kept XGBoost": (1158, 786, 240, 423), "logistic regression": (1166, 742, 231, 399), "random forest": (1156, 778, 233, 374), "multilayer perceptron": (1074, 661, 210, 370), "LightGBM": (1128, 696, 43, 298), "XGBoost re-tuned": (1137, 757, 259, 404)}
newname = {"kept XGBoost": "KEPT (saved weekly A4)", "logistic regression": "alg_logistic_regression", "random forest": "alg_random_forest", "multilayer perceptron": "alg_mlp", "LightGBM": "alg_lightgbm", "XGBoost re-tuned": "alg_xgboost_retuned"}
rows = []
for k, (a, b, c, d) in oldalg.items():
    nn = newname[k]
    if nn in V.index:
        r = V.loc[nn]
        if nn.startswith("KEPT"):
            rows.append([k, f"{a:,} / {b} / {c} / {d}", f"{r.right_top3:,.0f} / {r['first']:.0f}", f"{r.pred_0p1:.0f} / {r.pred_0p25:.0f} / {r.pred_1p0:.0f} / {r.pred_5p0:.0f}", "reference"])
        else:
            rows.append([k, f"{a:,} / {b} / {c} / {d}", f"{r.right_top3:,.0f} / {r['first']:.0f}", f"{r.pred_0p1:.0f} / {r.pred_0p25:.0f} / {r.pred_1p0:.0f} / {r.pred_5p0:.0f}", f"top 3 {ci(r, 'diff_top3', 'diff_top3_lo', 'diff_top3_hi')}; 1% {ci(r, 'diff_pred_1p0', 'diff_pred_1p0_lo', 'diff_pred_1p0_hi')}"])
    else:
        rows.append([k, f"{a:,} / {b} / {c} / {d}", "not run", "not run", "not run (see below)"])
A("""## 1. Algorithms, first search (thesis Table 4.4 / Figure 4.7), direct design

Each classifier with the setting chosen on the training weeks in compare_v1 (the first search, 8 settings each; the kept XGBoost is the step-16 setting), refitted on the weekly training inputs (W22-W31, kernel-built, no weights, 5 out-of-fold fits + full fit per issue, isotonic on W28-W31, seed 0) and scoring every eligible PC on every validation Saturday. OLD = the sampled training-style rows of compare_v1 (1,359 tickets; top 3 / first / 1% / 5% of the fleet flag of that frame; `reports/compare_v1/clf_direct_settings_cv_and_validation.csv`, kept = BASE). NEW = the weekly frame: of 1,346, right issue in top 3 / first, tickets predicted on the 0.1 / 0.25 / 1 / 5% lists. Source `reports/k_24k/item_variants_validation.csv`; scripts k6, k7. The kept model is re-scored in the same pass from its saved boosters and reproduces 1,143 / 773 / 71 / 145 / 341 / 561 exactly.

""")
A(md(rows, ["algorithm", "OLD (top 3 / first / 1% / 5%, of 1,359)", "NEW top 3 / first (of 1,346)", "NEW predicted 0.1 / 0.25 / 1 / 5%", "NEW paired difference against the kept XGBoost"]))
A("""

Logistic regression (refit in parallel over its 48 independent fits, 11 workers; same setting and seed): see the row above. **Mixed design (fusion classifier with each of the six): not run.** It needs the family scores of the whole fleet for each validation Saturday and a fusion model per classifier; not built here. A reading: on the weekly frame the algorithms are as in the old table: random forest (+3 [-14, +22]) and logistic regression (+16, see the row) name as many tickets as the kept model or a few more, but both put fewer PCs on the 1% list; XGBoost re-tuned, LightGBM and the MLP are behind it. LightGBM puts few PCs on the short lists (6 at 0.1%, 95 at 1%), as it did on the sampled frame (43).
""")
# --- seeds
sd = ["KEPT (saved weekly A4)", "A4_seed1", "A4_seed2", "A4_seed3", "A4_seed4"]
oldseed = [(1158, 240), (1148, 245), (1165, 257), (1157, 252), (1145, 254)]
rows = [[f"seed {i}" + (" (kept)" if i == 0 else ""), f"{oldseed[i][0]:,}", f"{oldseed[i][1]}", f"{V.loc[n].right_top3:,.0f}", f"{V.loc[n].pred_1p0:.0f}"] for i, n in enumerate(sd)]
rt, p1 = V.loc[sd].right_top3, V.loc[sd].pred_1p0
rows.append(["**min - max**", "1,145 - 1,165 / 240 - 257", "", f"**{rt.min():,.0f} - {rt.max():,.0f}**", f"**{p1.min():.0f} - {p1.max():.0f}**"])
A("\n## 2. Seed band, kept XGBoost, five seeds (Figure 4.7)\n\nOLD = sampled frame (of 1,359; fleet flag at 1%; IMPROVE_V2 I6). NEW = weekly frame (of 1,346; predicted on the 1% list). Seeds 1-4 are refits with the kept setting; seed 0 = saved weekly boosters.\n\n" + md(rows, ["seed", "OLD named right (of 1,359)", "OLD 1% (sampled frame)", "NEW named right (of 1,346)", "NEW predicted at 1% (of 1,346)"]))
A("\nThe band on the weekly frame is narrower in the 1% count (6 tickets) than on the sampled frame (17) and 11 tickets wide in the named count (20 before). The seed 4 count is 10 above the kept seed 0; the interval of that difference includes zero (-4, +24).\n")
# --- detectors
A("\n## 3. Detectors of the mixed design: **not run**\n\nRobust z-score (4 settings), CUSUM, ECOD, LOF, Isolation Forest and the autoencoder need their family scores for every eligible PC on every validation Saturday and the fusion classifier on top; none of those weekly whole-fleet score sets exists, and building them is a separate pipeline (the family scores of mixed_v2 exist only for the robust z-score). Old values stay as in COMPARE_V1 (sampled frame, 1,359) and must be labelled so.\n")
# --- signals
sig = [("readings only", "sig_readings_only", None), ("PC profile only", "sig_profile_only", (1117, 184, 320)), ("ticket history only", "sig_history_only", (989, 196, 271)), ("profile + history, no readings", "sig_profile_history", None),
       ("readings + profile, no history", "A3r_saved", (1162, None, None)), ("all signals (kept)", "KEPT (saved weekly A4)", (1168, 257, 427))]
rows = []
for nm, v, o in sig:
    r = V.loc[v]
    rows.append([nm, "no saved run" if o is None else f"{o[0]:,}" + ("" if o[1] is None else f" / {o[1]} / {o[2]}"), f"{r.right_top3:,.0f}", f"{r.pred_1p0:.0f}", f"{r.pred_5p0:.0f}"])
A("\n## 4. Signals (thesis Section 4.7)\n\nOLD = direct_v1 registered runs on the sampled frame (named right of 1,359 / caught at 1% / 5%: `reports/direct_v1/table1_named_correctly.csv`, `early_warning_fleet_flag.csv`; the kept model there is 1,168 (calibration on all ten weeks) or 1,158 (W28-W31)). NEW = weekly frame, named right of 1,346 and predicted at 1% / 5%. Refits: readings only, profile only, history only, profile + history; the readings + profile model is the saved weekly A3r booster, the kept model the saved A4.\n\n" + md(rows, ["input set", "OLD (named right / 1% / 5%)", "NEW named right (of 1,346)", "NEW predicted 1%", "NEW predicted 5%"]))
rows = [[f"{r.a} minus {r.b}", ci(r, "diff_top3", "lo_top3", "hi_top3"), ci(r, "diff_first", "lo_first", "hi_first"), ci(r, "diff_pred_1p0", "lo_pred_1p0", "hi_pred_1p0"), ci(r, "diff_pred_5p0", "lo_pred_5p0", "hi_pred_5p0")] for r in SP.itertuples()]
A("\nPaired differences (tickets of 1,346; `reports/k_24k/item_signals_paired_validation.csv`):\n\n" + md(rows, ["contrast", "named right (top 3)", "named first", "predicted 1%", "predicted 5%"]))
A("\nReading: on naming the readings alone are as good as the kept model (+4 [-11, +17]); on the lists they are behind it (-32 at 1%, -52 at 5%). The readings + profile model names 12 more tickets than the kept model (interval -25 to 0 for the kept minus that) but puts 21 fewer on the 1% list. Profile + history without readings is behind the kept model on naming (kept minus it: +27 [+3, +51]) and clearly on the lists (+77 [+50, +105] at 1%).\n")
# --- sequence, wider
A("\n## 5. Sequence models (thesis Table 4.5): **not run**\n\nGRU and TCN alone, Direct + GRU scores and Direct + TCN scores need the 43 x 71 event tensor for every eligible PC on every validation Saturday and the networks' scores on that frame; not built. The old rows (sampled frame) must be labelled as such.\n")
h = V.loc["healthy_half"]
A(f"""
## 6. Wider search and settings (Appendix A.2, "Settings tested and kept"): **only partly run**

Done on the weekly frame (refit, kept setting otherwise): healthy rows 10 per case (every second healthy training row dropped, weights of the kept ones doubled): named right {h.right_top3:,.0f} of 1,346 (kept 1,143; {ci(h, 'diff_top3', 'diff_top3_lo', 'diff_top3_hi')}), predicted at 1% {h.pred_1p0:.0f} ({ci(h, 'diff_pred_1p0', 'diff_pred_1p0_lo', 'diff_pred_1p0_hi')}). OLD (sampled frame, IMPROVE_V1): 1,158 for 20 rows; the 10-row value there is in `improve_v1/variants/s3_healthy_half`.

Not run, with the reason: (i) the wider-search challengers (XGBoost wider settings, LightGBM wider, CatBoost, random forest 800 trees, extra trees, MLP, logistic regression): their recorded fit times are 187 s (LightGBM) to 13,459 s (random forest) and 11,018 s (extra trees) for the eight issues without the five out-of-fold fits, i.e. up to 22 h each; (ii) calibration choices: need the out-of-fold scores of the kept model, which were not saved (the weekly fit saved only the isotonic functions); (iii) reading window 14 / 28 days, gap 3 days, healthy rows 40, training weeks 2-8: need a different input build for the training rows and a second whole-fleet scoring pass (about 20 min each) plus fits, and, for 40 healthy rows and for 2-8 weeks, a changed training frame; not built.

**How the old 5-seed rows were summarised (random forest 1,158; extra trees 1,162).** They are counts from the scores averaged over the five seeds (the probabilities averaged, then the lists and top three recomputed), not the mean of the five counts: for the random forest the five seed counts are 1,154, 1,156, 1,153, 1,149, 1,163 (mean 1,155.0) against the 5-seed row 1,158; for the kept XGBoost the five counts average 1,154.6 and the 5-seed row is 1,164 (`reports/algo_wide_v1/decision_p1_direct.csv`, FROZEN_SETUP_ALGO_WIDE_V1 Part 1). For extra trees the two coincide (1,162).
""")
# --- given issue
old = {("fix", "all known types"): ("1,259", [34.7, 48.7, 48.2, 48.8, None, 53.5]), ("fix", "real fixes only"): ("922", [28.6, 43.6, 43.9, 43.8, None, 47.3]), ("team", "known team"): ("1,728", [43.2, 68.8, 69.8, 70.5, None, 73.4])}
oldt = {("fix", "all known types"): ("688", [34.3, 47.7, 46.7, 43.9, None, 46.8]), ("fix", "real fixes only"): ("532", [31.0, 42.7, 42.7, 37.6, None, 40.8]), ("team", "known team"): ("965", [36.3, 67.5, 68.1, 69.0, None, 69.7])}
ML = ["B1 most common for the issue", "B2 issue + hardware model", "B3 the PC's own history", "graph walk alone", "ranker without the graph", "ranker with the graph (kept)"]
A("\n## 7. Fix and team given the issue (Figure 4.3, Tables C.4, C.5, C.7, Figure 4.8)\n\nThe ticket's first issue is given; right label in the PC's top three; counts of the subset. OLD = FINAL_V1_V2 (day 1-7 tickets of all PCs, validation with the stored family scores / test, % of 1,259 / 922 / 1,728 and 688 / 532 / 965 tickets). NEW = the scorable tickets only (subset sizes in section 0). Source `reports/k_24k/item7_given_issue_all_methods.csv`, `item7_given_issue_paired_all.csv` (scripts k1, k2, k5). **Refit:** the ranker without the graph (recorded setting, seed 0, the same 4,543 training queries; control: the refit with the graph inputs reproduces the saved LTRH validation scores exactly). All other methods are the saved ones.\n")
for fr, oo in (("validation", old), ("test", oldt)):
    rows = []
    for (kind, sub), (n_old, pc) in oo.items():
        g = G[(G.frame == fr) & (G.target == kind) & (G.subset == sub) & (G.measure == "top3")]
        base = int(g.base.iloc[0])
        cells = []
        for j, m in enumerate(ML):
            x = g[g.method == m]
            cells.append(f"{int(x.right.iloc[0])} ({100 * x.share.iloc[0]:.1f}%)" + ("" if pc[j] is None else f" [old {pc[j]}%]"))
        rows.append([f"{'right fix' if kind == 'fix' else 'right team'}, {sub}", f"{base:,} [old {n_old}]"] + cells)
    A(f"\n**{fr.capitalize()} frame, right label in the top three (NEW count and share; old share in brackets):**\n\n" + md(rows, ["target, subset", "base"] + [m.split(" (")[0] for m in ML]))
rows = []
for fr in ("validation", "test"):
    for (kind, sub) in (("fix", "all known types"), ("fix", "real fixes only"), ("team", "known team")):
        x = GP[(GP.frame == fr) & (GP.target == kind) & (GP.subset == sub) & (GP.measure == "top3")]
        row = [fr, f"{kind}, {sub}", f0(x.base.iloc[0])]
        for a, b in (("ranker with the graph (kept)", "ranker without the graph"), ("ranker with the graph (kept)", "B3 the PC's own history"), ("graph walk alone", "B3 the PC's own history")):
            y = x[(x.a == a) & (x.b == b)].iloc[0]; row.append(ci(y, "diff_tickets", "lo", "hi"))
        rows.append(row)
A("\nPaired differences, top three, in tickets:\n\n" + md(rows, ["frame", "target, subset", "base", "ranker with minus without graph", "ranker with graph minus B3", "walk minus B3"]) + "\n\nOld paired values for comparison: ranker minus B3, validation fix +5.2 points [+3.2, +7.2] (all known types), team +3.6; test fix +0.1, team +1.7 (RECONCILE / FINAL_V1_V2).\n")
A("\n**Not run:** text neighbours alone (needs the vectors of the tickets opened after 6 Sep and the FAISS store extended), the link ablations of the walk (Table C.5; needs the 21-Q3 walk re-run per removed link type on the 1,346 queries) and the A / B / C history-group tables (Table C.7). Old values stay as in EXAMINER_21Q3 (sampled frame).\n")
# --- triage
oldtr = {("team", "known team", "first"): "82.8% (1,305)", ("team", "known team", "top3"): "91.9% (1,305)", ("fix", "all known types", "top3"): "82.0% (970)", ("fix", "real fixes only", "top3"): "79.9% (723)"}
rows = []
for r in TR.itertuples():
    ov = oldtr.get((r.target, r.subset, r.measure), "")
    rows.append([r.setting, f"right {'team' if r.target == 'team' else 'fix'}, {r.subset}, {'first choice' if r.measure == 'first' else 'top 3'}", f"{r.base:,}", f"{r.triage_right:,} ({100 * r.triage_share:.1f}%)", f"{r.ranker_right:,} ({100 * r.ranker_share:.1f}%)", f"{r.diff_diff_tickets:+,.0f} [{r.diff_diff_lo:+,.0f}, {r.diff_diff_hi:+,.0f}]", ov if r.setting == "validation" else ""])
A("\n## 8. Triage (Table 4.2)\n\nTriage with the opening text (the I1 stack) against the alert-time ranker (saved LTRH, given the issue), same tickets. OLD (validation, IMPROVE_V2, sets of 1,305 / 970 / 723 tickets of the step-21 comparison): stack 82.8% / 91.9% / 82.0% (79.9% on real fixes). **Refits:** the stack (text models TF-IDF + SGD and MiniLM + multinomial LR, LightGBM LambdaRank with 15 leaves, learning rate 0.05, 200 trees, min 50 per leaf, rows and columns 0.8, seed 0, out-of-fold inputs) for both settings: validation (labelled tickets opened up to ISO week 31 and resolved before 8 Aug, stack rows W22-W31) and test (opened up to week 36, resolved before 12 Sep, stack rows W27-W36, the same ten weeks before the first Saturday). The stack code reproduces the saved validation run exactly when given the saved inputs (identical top three on all 16,076 team and 11,672 fix validation tickets; `reports/j_24j/item1_validation_reproduction.csv`: 82.84% / 91.88% / 81.96% and 79.9% on real fixes, 578 of 723, recomputed in the session). Source `reports/k_24k/item8_triage_vs_ranker.csv`; scripts k3, k4, k8.\n\n" + md(rows, ["setting", "measure", "base", "triage", "ranker", "triage minus ranker, tickets [95%]", "OLD triage"]))
ho = TR[TR.measure == "first"]
A("\nShare of the ticket hours (of the known-team tickets, hours = resolved minus opened) of tickets routed right on the first choice: " + "; ".join(f"{r.setting}: triage {100 * r.hours_share_triage:.1f}%, ranker {100 * r.hours_share_ranker:.1f}% of {r.base_hours:,.0f} h" for r in ho.itertuples()) + ".\n")
rows = [[r.target, f"{r.tickets_in_both:,}", f"{r.saved_first} / {r.refit_first}", f"{r.saved_top3} / {r.refit_top3}", f"{r.identical_top1:,} / {r.identical_top3_in_order:,}"] for r in TS.itertuples()]
A("\n**Does the validation refit reproduce the saved validation run on the same tickets?** On the validation-frame tickets that carry a saved score (opened up to 6 Sep): " + "\n\n" + md(rows, ["target", "tickets in both", "first choice saved / refit", "top 3 saved / refit", "identical first choice / identical top 3 in order"]) + "\n\nThe counts agree within 1-10 tickets; the scores are not identical on the frame because the refit takes the alert-time ranker (LTRH) as the stack's ranker input for the frame tickets, where the saved run used the step-21 ranker (GraphC); with the saved inputs the code is exact (above). Caveat for the test: the stack uses the training-time ranker scores of the step-21 ranker and the test-time scores of the saved LTRH, the same mismatch as in the validation refit. Note also that the opening text may carry resolution wording (IMPROVE_V2 leakage checks).\n")
# --- e2e
A("""
## 9. End to end (Tables 4.1 and 4.6, fix and team columns)

Already on the 1,346 / 747 frames; no recomputation needed (`reports/e2e_24e/chain_validation.csv`, `chain_test_w16_18.csv`; E2E_24E.md): OLD = NEW.

""")
A(md([["validation", "1,346", "341", "225 (of 341)", "332 (of 341)", "561", "303 (of 561)", "486 (of 561)"], ["test", "747", "181", "92 (of 181)", "173 (of 181)", "309", "134 (of 309)", "268 (of 309)"]], ["frame", "scorable", "predicted at 1%", "right fix", "right team", "predicted at 5%", "right fix", "right team"]))
# --- C1
rows = []
for r in GP.itertuples():
    rows.append(dict(table="given the issue", frame=r.frame, item=f"{r.target}, {r.subset}, {r.measure}", base=r.base, contrast=f"{r.a} minus {r.b}", diff=r.diff_tickets, lo=r.lo, hi=r.hi, unit="tickets"))
for r in TR.itertuples():
    rows.append(dict(table="triage", frame=r.setting, item=f"{r.target}, {r.subset}, {r.measure}", base=r.base, contrast="triage minus ranker", diff=r.diff_diff_tickets, lo=r.diff_diff_lo, hi=r.diff_diff_hi, unit="tickets"))
for v, r in V.iterrows():
    if v.startswith("KEPT") or v == "A4_saved":
        continue
    for key, nm in (("top3", "named right"), ("first", "named first")):
        rows.append(dict(table="variants vs kept", frame="validation", item=f"{v}, {nm}", base=1346, contrast=f"{v} minus kept XGBoost", diff=r[f"diff_{key}"], lo=r[f"diff_{key}_lo"], hi=r[f"diff_{key}_hi"], unit="tickets"))
    for s in ("0p1", "0p25", "1p0", "5p0"):
        rows.append(dict(table="variants vs kept", frame="validation", item=f"{v}, predicted {s.replace('p', '.')}%", base=1346, contrast=f"{v} minus kept XGBoost", diff=r[f"diff_pred_{s}"], lo=r[f"diff_pred_{s}_lo"], hi=r[f"diff_pred_{s}_hi"], unit="tickets"))
for r in SP.itertuples():
    for key, nm in (("top3", "named right"), ("first", "named first"), ("pred_1p0", "predicted 1%"), ("pred_5p0", "predicted 5%")):
        rows.append(dict(table="signals", frame="validation", item=nm, base=1346, contrast=f"{r.a} minus {r.b}", diff=getattr(r, f"diff_{key}"), lo=getattr(r, f"lo_{key}"), hi=getattr(r, f"hi_{key}"), unit="tickets"))
C1 = pd.DataFrame(rows); C1.to_csv(R / "table_C1_paired_differences.csv", index=False)
A(f"\n## Table C.1: every paired difference\n\n`reports/k_24k/table_C1_paired_differences.csv`: {len(C1)} rows (given-issue methods, triage, variants against the kept model, signal contrasts), each with base, difference in tickets and the 95% interval from 1,000 PC resamples. Rows for the items not run (mixed design, detectors, sequence models, wider search, links) are absent.\n")
A("""
## List of refits (all with the recorded setting, the same training weeks and calibration, seed 0 unless a seed is the variant)

1. Ranker without the graph, fix and team (k2): LightGBM LambdaRank, the recorded LTR setting per target, 7 inputs (PageRank share and rank dropped), 4,543 training queries; control reproduces the saved LTRH exactly.
2. Triage stack, validation setting and test setting (k4): text models a and b, 5 folds + full fit, and the LightGBM stack; TF-IDF vocabulary refitted per setting; opening-text MiniLM vectors recomputed (the saved ones were deleted).
3. Kept XGBoost seeds 1-4 on the weekly training inputs (k6).
4. Signal sets: readings only, profile only, history only, profile + history (k6).
5. Healthy rows 10 (k6).
6. Algorithms with the compare_v1 settings: random forest (300 trees, depth 8, leaf 5, max features 0.1, balanced subsample), XGBoost re-tuned (learning rate 0.1, depth 3, subsample 0.9, columns 0.8, lambda 10, early stopping), LightGBM (15 leaves, learning rate 0.03, min child 100, columns 0.5, lambda 0), MLP (128-64, alpha 0.01, learning rate 0.001) (k6); logistic regression (C 0.001, elastic net 0.2, balanced; the 48 fits run in parallel, same results as sequential).
Not refitted (saved): the kept weekly boosters (A4), the readings + profile weekly boosters (A3r), the LTRH ranker, all graph methods B1, B2, B3 and the walk.

## What I could not do, and why

Mixed design (all six classifiers), the detector variants, the sequence models, the wider-search challengers, calibration / reading-window / gap / healthy-40 / training-weeks variants, text neighbours alone, link ablations, the A/B/C group tables: see sections 1, 3, 5, 6, 7 for the reason of each (no whole-fleet weekly score set or input build exists for them; or fits of up to 22 h; or out-of-fold scores not saved).
""")
(ROOT / "docs/build_log/K_24K.md").write_text("\n".join(out))
print(len(C1), "rows in C.1; doc written")
