"""allpc_compare_v1: the tables, decisions, final_candidates.yaml (stage 1), registry rows and docs/build_log/ALLPC_COMPARE_V1.md. Reads the stores written by the drivers; light CPU.
Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/make_report.py [tables|doc|registry]  (default: all)"""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd, yaml
import common2 as K, kit as KT, runner as R, report as RP

OUT = K.OUT
RANGES = {
    "C1": "6 input sets (A1 profile+platform, A2 history, A3 readings+presence+profile, A3r without presence, A4 without PRESENCE, A4 without NEW) and A4 with each of 11 summary statistics dropped.",
    "C2": "input window 14 and 28 days (against 43): span14 / span28 on the same weeks; span14x / span28x on a longer training period (training from W18 / W20 instead of W22, the extra weeks being the weeks the shorter window makes usable). 4 settings (REDUCED from a finer grid).",
    "C3": "gap before the alert day 3 days (against 1).",
    "C4": "label window 14 days (against 7), scored on the same tickets at their own Saturday (the 14-day frame lists each ticket twice, once per Saturday of its window; the comparison uses the first copy only). Two runs: NOT purged (the last training week keeps labels from tickets opened in the first check week: a leak, shown for the record, not used for the decision) and purged (the last training week left out, so no training label reaches into the check weeks).",
    "C5": "healthy rows per case in training: 5, 10, 40, 50 (against 20).",
    "C6": "training weights: frame weights, class-balanced, positive weight x2, x5, recency half-life 4 and 8 weeks (against the class balance by scale_pos_weight).",
    "C7": "XGBoost, LightGBM, CatBoost, random forest, logistic regression (l1, l2, elastic net), MLP: 16 settings per family drawn at random from the brief's grids (caps in the table below), screened on fold 3 (ratio 10, calibration on 2 weeks), the best 3 per family on all folds under the standard protocol.",
    "C8": "the 2 best classifiers of C7: 1 seed against the average of 5 seeds.",
    "C9": "one binary model per issue (current), one multiclass model, any ticket then the issue: (a) the any-ticket chance times the current per-issue chances renormalised to sum to 1 (the order of the issues within a PC is then the current one by construction, so top-3 and top-1 equal the current choice; only the fleet-list key differs) and (b) the any-ticket chance times a multiclass model fitted on the case rows only.",
    "C10": "GRU and TCN on the daily event-count sequences of the 43-day window (66 count channels + 5 day-present flags), trained on 10 healthy rows per case, their out-of-fold chances (3 week groups) stacked as extra inputs of the XGBoost. REDUCED: ONE setting per net (hidden size 32, dropout 0.1, learning rate 0.001, frame weights, 8 epochs), not a grid.",
    "C11": "calibration: isotonic, Platt, none; last 4 and 6 training weeks; per issue the method with the lowest Brier score inside the training weeks.",
    "C12": "weekly Saturday list, daily list (each day b/7 % of that day's eligible PCs), Saturday + daily top-up (Saturday b/2 plus b/12 on each of the 6 following days), at equal alerts per week (b = 1% and 5%). REDUCED: the weekly-trained model is applied to the daily rows, it is NOT retrained on daily rows (direct_daily_v1 found retraining on daily rows cost about an hour of fitting for no gain). Tickets: those opened from 6 days after the first alert day to the last alert day (Sat 12 Sep at the latest), the same set for all arms.",
    "C13": "fleet list (one issue per PC), per-issue budgets by training yield, tiers T/A; budget curve 0.1% - 10%.",
    "C14": "6 window-summary detectors (robust z-score, CUSUM, ECOD, isolation forest, local outlier factor, autoencoder), 2 to 4 settings each chosen by stability (mean Spearman correlation of the scores over the 3 folds), each fused with the A4 inputs by the step-16 XGBoost (fusion set F3). REDUCED: only fusion set F3 was run, F1 and F2 were not.",
}
STORE = {"C1": "C01_inputs", "C2": "C02_window", "C3": "C03_gap", "C4": "C04_label", "C5": "C05_healthy", "C6": "C06_weights", "C7": "C07_final", "C8": "C08_seeds", "C9": "C09_structure",
         "C10": "C10_sequence", "C11": "C11_calibration", "C14": "C14_mixed"}
TITLE = {c: v[1] for c, v in RP.CHOICES.items()}
RUNNOTES = """## How this run was done and what was reduced

- **Time.** Started 2 Nov 00:31. About 2.3 h ran before a stop for free disk (02:49), then 15.6 h from 14:53 on 2 Nov to 06:30 on 3 Nov: about 17.9 h of running time, with 12 h stopped in between. The estimate printed first was 15 h, over the 14 h limit, so settings were reduced for every candidate alike (below); the run still took longer because of a period with 6 instead of 11 parallel fits (kept disk swap down), CatBoost fits that cost 3 times XGBoost, and about 1 h lost to three process hangs and one leak, all fixed (below).
- **Reductions (same rule for every candidate of a choice).** C1: complete (17 candidates). C2: 4 settings. C5, C6: complete. C7: 16 settings per family drawn at random from the brief's grids (caps in the all-settings table), screened on fold 3 only (healthy ratio 10, calibration on 2 weeks), the best 3 per family on all folds under the standard protocol. C8: the best setting of the 2 best families (CatBoost and the current XGBoost), 5 seeds each. C10: one setting per net. C12: the weekly-trained model is applied to daily rows, not retrained. C14: 2 to 4 settings per detector chosen by stability, fusion set F3 only.
- **Problems found and fixed during the run.** (1) C4: a 14-day label lets the last training week carry labels from the first check week; the first run (+116 top-3 tickets) is shown but not used; the purged run is the one decided on. (2) Two forked worker pools hung after PyTorch or BLAS threads had run in the parent (C10 nets, C14 detectors): the nets and the detector workers now run in spawned processes. (3) C12: the ticket-to-alert-row match used different date units, so the daily arms first caught 0 tickets; fixed and re-run.
- **Disk.** The owner set the floor to 22 GB, then 10 GB, then 5 GB. Free disk was 19.7 GB at the end; temporary files (sequence tensors, the memory-mapped detector inputs, the daily frame) were deleted: 3.5 GB freed.
- **Not read.** The final test W38-W42; no reading after Fri 18 Sep; no BigQuery; no new pulls; no tests, gates or audit; no git. Privacy scan of the new documents, reports, scripts and configs: 0 findings.
"""

CURRENT = {c: v[2] for c, v in RP.CHOICES.items()}
_B = {}
NOTES = {"C4": "The 14-day label window looks +116 top-3 tickets better when the last training week is kept, but that week's labels reach into the first check week (leak). With the last training week purged it is -20 [-58, +24] (it also trains on one week less).",
         "C11": "Isotonic on the last 6 training weeks is +31 top-3 tickets [+2, +61]: the interval is above zero but the gain is inside the seed spread (46), so not adopted; carry it to stage 2 as a candidate.",
         "C9": "'Any ticket then the issue (renormalised)' has the same top-3 and top-1 as the current choice by construction (it only rescales each PC's per-issue chances); only its fleet-list key differs.",
         "C12": "REDUCED: the weekly-trained model is applied to daily rows, not retrained on them.",
         "C10": "REDUCED: one setting per net.", "C14": "REDUCED: fusion set F3 only."}


def base():
    if "w" not in _B:
        _B["w"] = R.worlds("base")
    return _B["w"]


def trunc(v, fold):
    n = len(base()[fold].t)
    if len(v["h3"]) == n:
        return v
    assert len(v["h3"]) > n
    return {k: a[:n] for k, a in v.items()}


def vecs(store, cand, pj):
    return {f: trunc(v, f) for f, v in R.vectors_for(store, cand, pj).items()}


def hours_line(v, measure="c1"):
    """tickets caught, with hours: (caught tickets (>= 0.5), their hours, median hours, caught without resolved time)."""
    n, hs, nores = 0, [], 0
    for f, vv in v.items():
        h = base()[f].hours
        c = vv[measure] >= 0.5
        n += int(c.sum()); hs += list(h[c & ~np.isnan(h)]); nores += int((c & np.isnan(h)).sum())
    return n, float(np.sum(hs)), float(np.median(hs)) if hs else float("nan"), nores


def compare(store, pairs=None):
    """Pooled comparison of the complete candidates of `store` (and the current choice) against the current choice (C00_ref seed 0); truncates longer vectors to the base tickets."""
    P = R.pair()
    refp = RP.ref_params()
    refv = vecs(RP.REF_STORE, "A4_current", refp)
    items = [(store, c, p) for (c, p) in RP.candidates_in(store)]
    items = [(s, c, p) for s, c, p in items if not (s == RP.REF_STORE)] + [(RP.REF_STORE, "A4_current", refp)]
    rows = []
    for s, c, p in items:
        v = vecs(s, c, p)
        if len(v) < 3: continue
        name = c if s != RP.REF_STORE else "current choice (A4, XGBoost step-16)"
        if s == "C04_label" and c == "label window 14 days":
            name = "label window 14 days, NOT purged (last training week's labels reach into the check weeks; shown, not used for the decision)"
        r = {"candidate": name, "parameters": p if s != RP.REF_STORE else "{}", "store": s}
        for m in ("h3", "h1", "c1", "c5"):
            for f in ("fold1", "fold2", "fold3"):
                r[f"{f}_{m}"] = float(v[f][m].sum())
            a, lo, hi = P.pooled(v, m); r[f"pooled_{m}"], r[f"pooled_{m}_lo"], r[f"pooled_{m}_hi"] = a, lo, hi
            d, dl, dh = P.diff(v, refv, m); r[f"diff_{m}"], r[f"diff_{m}_lo"], r[f"diff_{m}_hi"] = d, dl, dh
        n, hh, mh, nr = hours_line(v)
        r.update({"c1_caught_tickets": n, "c1_hours_caught": hh, "c1_median_hours": mh, "c1_caught_without_resolved_time": nr})
        rows.append(r)
    return pd.DataFrame(rows)


def decide2(df, spread):
    """The best candidate by pooled top-3 tickets (then 1% catches) other than the current choice and other than a candidate marked 'not used'; change only beyond the seed spread with the pooled paired interval above zero."""
    d = df[~df["candidate"].str.startswith("current choice") & ~df["candidate"].str.contains("shown, not used")]
    if not len(d): return None
    b = d.sort_values(["pooled_h3", "pooled_c1"], ascending=False).iloc[0]
    return {"best": b["candidate"], "best_parameters": b["parameters"], "diff_h3": float(b["diff_h3"]), "diff_lo": float(b["diff_h3_lo"]), "diff_hi": float(b["diff_h3_hi"]), "seed_spread": spread,
            "change": bool(b["diff_h3_lo"] > 0 and b["diff_h3"] > (spread if spread == spread else 0))}


def settings_table(stores):
    """Every setting tried, from the stores (several stores = several protocols)."""
    parts = []
    for s in stores:
        t = R.table(s)
        if len(t): t.insert(0, "protocol", s); parts.append(t)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def md(df, cols, fmt=None, heads=None):
    fmt = fmt or {}
    heads = heads or cols
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            x = r[c]
            if isinstance(x, float) and np.isnan(x): cells.append("")
            elif c in fmt: cells.append(fmt[c](x))
            else: cells.append(f"{x:,.0f}" if isinstance(x, (float, np.floating)) and abs(x) >= 100 else (f"{x:.1f}" if isinstance(x, (float, np.floating)) else str(x)))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def interval(r, m):
    return f"{r[f'pooled_{m}']:,.0f} [{r[f'pooled_{m}_lo']:,.0f}, {r[f'pooled_{m}_hi']:,.0f}]"


def diffint(r, m):
    if r.get("candidate", "").startswith("current choice"): return "-"
    return f"{r[f'diff_{m}']:+,.0f} [{r[f'diff_{m}_lo']:+,.0f}, {r[f'diff_{m}_hi']:+,.0f}]"


def comp_md(df, maxrows=40):
    d = df.sort_values(["pooled_h3", "pooled_c1"], ascending=False).head(maxrows).copy()
    d["name"] = d["candidate"].str.slice(0, 60)
    d["h3 f1/f2/f3"] = d.apply(lambda r: f"{r['fold1_h3']:.0f} / {r['fold2_h3']:.0f} / {r['fold3_h3']:.0f}", axis=1)
    d["h3 pooled"] = d.apply(lambda r: interval(r, "h3"), axis=1); d["h3 diff"] = d.apply(lambda r: diffint(r, "h3"), axis=1)
    d["c1 f1/f2/f3"] = d.apply(lambda r: f"{r['fold1_c1']:.0f} / {r['fold2_c1']:.0f} / {r['fold3_c1']:.0f}", axis=1)
    d["c1 pooled"] = d.apply(lambda r: interval(r, "c1"), axis=1); d["c1 diff"] = d.apply(lambda r: diffint(r, "c1"), axis=1)
    d["c5 pooled"] = d.apply(lambda r: interval(r, "c5"), axis=1)
    d["h1 pooled"] = d.apply(lambda r: interval(r, "h1"), axis=1)
    d["c1 hours (n; median h)"] = d.apply(lambda r: f"{r['c1_hours_caught']:,.0f} h ({r['c1_caught_tickets']:.0f} tickets; median {r['c1_median_hours']:.1f} h; {r['c1_caught_without_resolved_time']:.0f} without resolved time)", axis=1)
    return md(d, ["name", "h3 f1/f2/f3", "h3 pooled", "h3 diff", "h1 pooled", "c1 f1/f2/f3", "c1 pooled", "c1 diff", "c5 pooled", "c1 hours (n; median h)"],
              heads=["candidate", "top-3 tickets, folds 1/2/3", "top-3 pooled [95%]", "top-3 vs current [95%]", "top-1 pooled", "1% list, folds 1/2/3", "1% pooled [95%]", "1% vs current [95%]", "5% pooled", "hours of 1%-caught tickets"])


def stats_line(t):
    """best / median / worst of the mean top-3 tickets over the folds scored, among the settings with all 3 folds scored (else all)."""
    if not len(t): return "no settings"
    d = t[t["folds_scored"] == 3] if (t["folds_scored"] == 3).any() else t
    m = d["mean_h3"]
    return f"{len(t)} settings tried ({len(d)} on all 3 folds); mean top-3 tickets per fold: best {m.max():.0f}, median {m.median():.0f}, worst {m.min():.0f}"


def tables_and_decisions():
    OUT.mkdir(parents=True, exist_ok=True)
    spread, st = RP.seed_range()
    K.write_csv(st, "seed_spread_current_choice.csv")
    dec, comps, setcount = {}, {}, {}
    for c, store in STORE.items():
        stores = [store] + (["C07_screen"] if c == "C7" else [])
        t = settings_table(stores)
        if not len(t): continue
        K.write_csv(t, f"all_settings_{store}.csv" if c != "C7" else "all_settings_C07_classifier.csv")
        setcount[c] = (len(t), stats_line(t))
        if c == "C4":                                 # recomputed on the base tickets (the stored sums count each ticket twice)
            dd = compare(store); dd = dd[~dd["candidate"].str.startswith("current choice")]
            tt = pd.DataFrame({"mean_h3": dd[["fold1_h3", "fold2_h3", "fold3_h3"]].mean(axis=1), "folds_scored": 3})
            setcount[c] = (len(dd), stats_line(tt))
        df = compare(store)
        if len(df):
            K.write_csv(df, f"comparison_{store}.csv"); comps[c] = df
            dec[c] = decide2(df, spread)
            if c == "C4":                              # the 14-day label frame lists each ticket twice: its stored sums are replaced by those over the base tickets (first n of the vector)
                keep = ["candidate", "parameters"] + [f"{f}_{m}" for f in ("fold1", "fold2", "fold3") for m in ("h3", "h1", "c1", "c5")]
                K.write_csv(df[~df["candidate"].str.startswith("current choice")][keep], f"all_settings_{store}.csv")
    pd.DataFrame([{"choice": c, "title": TITLE[c], "current": CURRENT[c], **(d or {})} for c, d in dec.items()]).to_csv(OUT / "decisions.csv", index=False)
    return spread, st, comps, dec, setcount


def c_spread(st):
    return float(st["pooled_c1"].max() - st["pooled_c1"].min()) if len(st) > 1 else float("nan")


def csv_or_none(name):
    p = OUT / name
    return pd.read_csv(p) if p.exists() else None


def custom_decisions(st):
    """C12 and C13: the 1% working point; change only beyond the seed spread of the 1% catches and with the paired interval above zero."""
    sp = c_spread(st); out = {}
    c12 = csv_or_none("c12_cadence_pooled.csv")
    if c12 is not None:
        x = c12[(c12["budget_pct_per_week"] == 1.0) & (c12["arm"] != "weekly Saturday list")].sort_values("diff_vs_weekly", ascending=False).iloc[0]
        out["C12"] = {"best": x["arm"], "diff": float(x["diff_vs_weekly"]), "lo": float(x["diff_lo"]), "hi": float(x["diff_hi"]), "seed_spread_c1": sp, "change": bool(x["diff_lo"] > 0 and x["diff_vs_weekly"] > sp)}
    c13 = csv_or_none("c13_list_pooled_paired.csv")
    if c13 is not None:
        x = c13[c13["budget_pct"] == 1.0].iloc[0]
        out["C13"] = {"best": "per-issue budgets", "diff": float(x["diff_per_issue_minus_fleet"]), "lo": float(x["diff_lo"]), "hi": float(x["diff_hi"]), "seed_spread_c1": sp, "change": bool(x["diff_lo"] > 0 and x["diff_per_issue_minus_fleet"] > sp)}
    return out


def why(c, d, spread):
    if d is None: return "not run"
    if "best" not in d: return "not run"
    if c in ("C12", "C13"):
        return (f"best alternative at the 1% working point: {d['best']}, {d['diff']:+.0f} caught tickets against the current choice [95% {d['lo']:+.0f}, {d['hi']:+.0f}]; seed spread of the 1% catches {d['seed_spread_c1']:.0f}. "
                + ("Beyond the spread and the interval above zero: CHANGE." if d["change"] else "Not beyond the seed spread with an interval above zero: KEEP the current choice."))
    return (f"best other candidate by pooled top-3 tickets: {d['best']}, {d['diff_h3']:+.0f} tickets against the current choice [95% {d['diff_lo']:+.0f}, {d['diff_hi']:+.0f}]; seed spread of the current choice {d['seed_spread']:.0f}. "
            + ("Beyond the spread and the interval above zero: CHANGE." if d["change"] else "Not beyond the seed spread with an interval above zero: KEEP the current choice."))


def write_doc(spread, st, comps, dec, setcount):
    dec = {**dec, **custom_decisions(st)}
    L = ["# ALLPC_COMPARE_V1: stage-1 comparisons on ALL PCs (Windows, Mac, VM), rolling folds", "",
         "Contest `allpc_compare_v1`. One system for all PCs; 11 issues; folds: 1 train W22-W27 / check W28-W31, 2 train W22-W31 / check W32-W34, 3 train W22-W34 / check W35-W37 (alert weeks Saturday-Friday). "
         "The final test W38-W42 is not read. Measures per scorable ticket: top-3 / top-1 (an issue of the ticket is among the 3 highest / the highest chance of the PC's row on its alert Saturday; issues open at that time are not offered) and the fleet list at 0.25 / 1 / 5% "
         "(one issue per PC; per Saturday the PCs with the highest chance until the share of that Saturday's eligible PCs is reached). Intervals: 1,000 resamples of PCs, paired, the 3 folds pooled. "
         "Decision rule (owner): keep the current choice unless another beats it beyond the seed spread with a pooled paired interval above zero. Hours = resolved minus opened as recorded, uncapped; each hours figure shown with its ticket count and median hours, tickets without a resolved time counted apart.", ""]
    L += ["## The current choice and the seed spread", "",
          "Current choice: XGBoost per issue (step-16 setting), inputs A4, window 43 days, gap 1 day, label window 7 days, 20 healthy rows per case, class balance by scale_pos_weight, isotonic calibration on the last 4 training weeks, weekly Saturday fleet list. "
          f"Five seeds of the same fit: pooled top-3 tickets range {spread:.0f} (the seed spread used below); 1% catches range {c_spread(st):.0f}.", "",
          md(st.assign(seed=st["seed"].astype(int)), [c for c in st.columns if c in ("seed", "fold1_h3", "fold2_h3", "fold3_h3", "pooled_h3", "fold1_c1", "fold2_c1", "fold3_c1", "pooled_c1", "pooled_h1")]) if len(st) else "(seeds not finished)", ""]
    L += [RUNNOTES, ""]
    for c in [f"C{i}" for i in range(1, 15)]:
        L += [f"## {c}. {TITLE[c]}", "", f"Current choice: {CURRENT[c]}.", f"Candidates and ranges: {RANGES[c]}", ""]
        if c in setcount:
            L += [f"Settings: {setcount[c][1]}.", ""]
        if c in comps:
            L += ["Per fold and pooled (candidates complete on the 3 folds, best 40 by pooled top-3 tickets; every setting is in `reports/allpc_compare_v1/all_settings_*.csv`):", "", comp_md(comps[c]), ""]
        if c == "C12":
            a, b = csv_or_none("c12_cadence_by_fold.csv"), csv_or_none("c12_cadence_pooled.csv")
            if b is not None:
                L += ["Caught tickets at equal alerts per week (the same tickets for all arms; the weekly-trained model, not retrained on daily rows):", "", md(b, list(b.columns)), "", "By fold, with hours:", "", md(a, list(a.columns)), ""]
        if c == "C13":
            a, b = csv_or_none("c13_list_pooled_paired.csv"), csv_or_none("c13_list_curve_by_fold.csv")
            if a is not None:
                L += ["Fleet list against per-issue budgets, pooled over the folds (tickets caught, paired difference):", "", md(a, list(a.columns)), ""]
                L += ["By fold (including tiers T / A, alerts per Saturday and hours of caught tickets):", "", md(b, list(b.columns)), ""]
        L += [f"Decision: {why(c, dec.get(c), spread)}", ""]
    L += ["## Decisions", "", md(pd.DataFrame([{"choice": c, "title": TITLE[c], "current": CURRENT[c], "changed": ("yes" if d and d.get("change") else "no"), "best other": d.get("best", "") if d else ""} for c, d in sorted(dec.items(), key=lambda x: int(x[0][1:]))]),
                                ["choice", "title", "current", "changed", "best other"]), ""]
    (K.ROOT / "docs" / "build_log" / "ALLPC_COMPARE_V1.md").write_text("\n".join(L), encoding="utf-8")
    pd.DataFrame([{"choice": c, "title": TITLE[c], "current": CURRENT[c], **{k: v for k, v in (d or {}).items()}} for c, d in dec.items()]).to_csv(OUT / "decisions.csv", index=False)
    return dec


def write_yaml(dec):
    ent = {}
    for c, d in sorted(dec.items(), key=lambda x: int(x[0][1:])):
        e = {"title": TITLE[c], "current": CURRENT[c], "changed": bool(d and d.get("change"))}
        if d and d.get("change"):
            e["chosen"] = d.get("best"); e["parameters"] = d.get("best_parameters")
        else:
            e["chosen"] = CURRENT[c]
        if d: e["evidence"] = {k: v for k, v in d.items() if k not in ("best_parameters",)}
        if c in NOTES: e["note"] = NOTES[c]
        ent[c] = e
    doc = {"stage1": {"contest": "allpc_compare_v1", "rule": "keep the current choice unless another beats it beyond the seed spread with a pooled paired 95% interval above zero", "choices": ent},
           "stage2": "added by step 21j"}
    (K.ROOT / "configs" / "final_candidates.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")


def write_registry(comps):
    sys.path.insert(0, str(K.ROOT / "src"))
    from ew.direct import registry as RG
    idx = RG.read_index()
    done = set(idx["run_id"]) if len(idx) else set()
    n = 0
    for c, df in comps.items():
        for _, r in df.iterrows():
            rid = f"allpc_compare_v1_{c}_{KT.setting_key(c, r['candidate'], r['parameters'], 'all')[:8]}"
            if rid in done: continue
            RG.append_index({"run_id": rid, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "stage1_comparison", "experiment": f"allpc_compare_v1_{STORE[c]}", "architecture": "direct",
                             "input_set": "A4", "algorithm_json": json.dumps({"candidate": r["candidate"]}), "params_json": r["parameters"], "seed": 0, "status": "ok",
                             "scorable_tickets": None, "top3_tickets": r["pooled_h3"], "top1_tickets": r["pooled_h1"], "alerts_1pct_tickets": r["pooled_c1"], "alerts_5pct_tickets": r["pooled_c5"],
                             "alerts_1pct_hours": r["c1_hours_caught"], "frame": "allpc_compare_v1/base"})
            n += 1
    K.log(f"registry: {n} rows appended")


def main():
    what = sys.argv[1:] or ["tables", "doc", "registry"]
    t0 = time.time()
    spread, st, comps, dec, setcount = tables_and_decisions()
    json.dump({"spread": spread, "dec": dec, "setcount": setcount}, open(K.RES / "report_state.json", "w"), default=str)
    K.log(f"tables done in {time.time() - t0:.0f} s; seed spread {spread}")
    if "doc" in what:
        d2 = write_doc(spread, st, comps, dec, setcount); write_yaml(d2)
    if "registry" in what:
        write_registry(comps)


if __name__ == "__main__":
    main()
