import altair as alt
import pandas as pd
import streamlit as st

import common as ui


def method_text(d):
    return d["method"] if d["description"] == d["method"] else f"{d['method']}: {d['description']}"


def rc_chosen(rc, mode):
    """Board row picked by the study's chosen rule (macro-F1 with a top-3 floor), not simply the top-F1 row."""
    label = rc["extra"][mode].get("rules", {}).get("chosen", {}).get("label")
    return next((r for r in rc["boards"][mode] if r["label"] == label), rc["boards"][mode][0])

w, p, t, k, fz, rc, cb = (ui.tuning(n) for n in ("1_windows", "2_predictor", "3_text", "4_kg", "5_fusion",
                                                 "7_root_cause", "8_calibration"))

ui.page_header("Govern", "Tuning & Selection",
               "Why every setting is what it is. Each component was compared exhaustively on the final data; every "
               "combination is saved in outputs/tuning/.",
               ["Selection on development weeks only", "Latest week untouched until the end"])

if not any((w, p, t, k, fz)):
    st.info("No tuning results yet. Run `python run_tuning.py` from the project root.")
    st.stop()

n_pred = sum(f["combinations"] for f in p["families"].values()) if p else 0
n_text = sum(f["combinations"] for f in t["families"].values()) if t else 0
ui.kpi_row([
    ("Window settings", f"{len(w['rows']) if w else 0}", "lookback × min coverage", ui.BLUE),
    ("Predictor combos", f"{n_pred:,}", f"{len(p['families']) if p else 0} algorithms", "#0EA5E9"),
    ("Text-model combos", f"{n_text:,}", f"{len(t['families']) if t else 0} algorithms", "#14B8A6"),
    ("KG settings", f"{len(k['rows']) if k else 0}", "pattern + case-based", ui.TIER_COLORS["High"]),
    ("Fusion methods", f"{len(fz['leaderboard']) if fz else 0}", "25-fold device-grouped CV", "#8B5CF6"),
    ("Root-cause configs", f"{sum(len(b) for b in rc['boards'].values()) if rc else 0:,}", "3 scenarios", "#14B8A6"),
    ("Calibration x cut-off", f"{len(cb['pairs']) if cb else 0}", "pairs compared", "#F59E0B"),
])
st.write("")

tabs = st.tabs(["Decision record", "Fusion", "Root cause", "Calibration & tiers", "Predictor", "Text model",
                "Knowledge Graph", "Window"])
T_DEC, T_FUS, T_RC, T_CAL, T_PRED, T_TEXT, T_KG, T_WIN = tabs
RC_MODES = {"B": "New ticket (text + telemetry)", "Cd": "Predicted incident - device causes (used for alerts)",
            "C": "Predicted incident - all causes (not used)"}

with T_DEC, st.container(border=True):
    ui.section("What we chose and why", "One line per component. Details and every combination are in the other tabs.")
    rec = []
    if w:
        b = w["rows"][0]
        rec.append({"Component": "Telemetry window", "Chosen": f"{b['lookback']}-day lookback, ≥{b['min_coverage']} days data",
                    "Compared": f"{len(w['rows'])} settings", "Evidence": f"CV AUC {b['cv_auc']:.4f}"})
    if p:
        d = p["decision"]
        f = p["families"][d["algorithm"]]
        rec.append({"Component": "Predictor", "Chosen": d["algorithm"], "Compared": f"{n_pred} combos / 10 algorithms",
                    "Evidence": f"CV AUC {f['cv_auc']:.4f} · unseen week {f['test_auc']:.4f}"})
    if t:
        d = t["decision"]
        f = t["families"][d["algorithm"]]
        rec.append({"Component": "Text model (Signal A)", "Chosen": d["algorithm"], "Compared": f"{n_text} combos / 7 algorithms",
                    "Evidence": f"AUC {f['unseen_template_auc']:.4f} on unseen ticket templates"})
    if k:
        d = k["decision"]
        b = k["rows"][0]
        rec.append({"Component": "Knowledge Graph", "Chosen": f"{d['method']}, p{d['symptom_pct']}, support {d['min_support']}",
                    "Compared": f"{len(k['rows'])} settings",
                    "Evidence": f"issue {b['issue_useful']:.0%} / fix {b['fix_useful']:.0%} correct (baseline "
                                f"{k['baseline']['issue_useful']:.0%} / {k['baseline']['fix_useful']:.0%})"})
    if fz:
        d = fz["decision"]
        b = next(r for r in fz["leaderboard"] if r["method"] == d["method"])
        rec.append({"Component": "Fusion (text + telemetry)", "Chosen": method_text(d),
                    "Compared": f"{len(fz['leaderboard'])} methods × 25 folds",
                    "Evidence": f"CV AUC {b['auc']:.4f} · {b['vs_previous']:+.4f} vs previous rule ({b['wins_vs_previous']}/25 wins)"})
    if rc:
        for mode in ("B", "Cd"):
            b = rc_chosen(rc, mode)
            base = next(r for r in rc["boards"][mode] if r["label"] == "Baseline (class prior)")
            rec.append({"Component": f"Root cause · {RC_MODES[mode]}", "Chosen": b["label"],
                        "Compared": f"{len(rc['boards'][mode])} configurations",
                        "Evidence": f"top-1 {b['test_acc1']:.0%} / top-3 {b['test_acc3']:.0%} (baseline "
                                    f"{base['test_acc1']:.0%} / {base['test_acc3']:.0%}) · macro-F1 {b['test_macro_f1']:.3f} "
                                    f"vs {base['test_macro_f1']:.3f}"})
        fs = rc["extra"].get("feature_sets")
        if fs:
            rec.append({"Component": "Extra Orion tables (root cause)",
                        "Chosen": "Adopted: " + ", ".join(fs["adopt"]) if fs["adopt"] else "Not adopted - base 15 metrics kept",
                        "Compared": f"{len(fs['best_per_set'])} feature sets on {fs['n_cases']:,} identical cases",
                        "Evidence": f"best with extras {fs['gain']:+.3f} macro-F1 vs base (needs +0.02 and a win every week)"})
    if cb:
        d = cb["decision"]
        r = next(x for x in cb["calibration"] if x["key"] == d["method"])
        raw = next(x for x in cb["calibration"] if x["key"] == "none")
        cut = next(x for x in cb["pairs"] if x["cal"] == d["method"] and x["cut"] == d["tiers"])
        rec.append({"Component": "Risk calibration", "Chosen": r["method"],
                    "Compared": f"{len(cb['calibration'])} methods",
                    "Evidence": f"unseen week Brier {r['test_brier']:.4f} vs raw {raw['test_brier']:.4f} · ECE "
                                f"{r['test_ece']:.3f} vs {raw['test_ece']:.3f}"})
        rec.append({"Component": "Risk-tier cut-offs", "Chosen": cut["cut_name"],
                    "Compared": f"{len(cb['pairs'])} calibration × cut-off pairs",
                    "Evidence": f"precision shortfall dev {cut['dev_shortfall']:.3f} · unseen {cut['test_shortfall']:.3f}"})
    st.dataframe(pd.DataFrame(rec), hide_index=True, use_container_width=True,
                 column_config={"Chosen": st.column_config.TextColumn(width="large"),
                                "Evidence": st.column_config.TextColumn(width="large")})
    ui.callout("<b>Protocol.</b> Every choice was made with blocked-by-week cross-validation on the development weeks "
               "(or device-grouped CV for fusion). The latest week was never used to choose anything; it only reports "
               "how the final choices perform. Reports: <code>outputs/tuning/*_summary.txt</code>, every combination in "
               "<code>*_detailed.txt</code> and <code>*_results.json</code>.")

with T_FUS:
    if not fz:
        st.info("Fusion study not run yet.")
    else:
        s = fz["signals"]
        ui.kpi_row([
            ("Tickets in study", f"{s['n_tickets']:,}", f"{s['n_devices']:,} devices · {s['hardware_share']:.0%} hardware", ui.BLUE),
            ("Text alone", f"{s['text_auc']:.3f}", f"AUC · unseen templates {s['text_template_auc']:.3f}", "#14B8A6"),
            ("Telemetry alone", f"{s['telemetry_auc']:.3f}", "AUC on ticket root cause", "#0EA5E9"),
            ("Signal overlap", f"{s['spearman']:.2f}", "rank correlation (low = complementary)", "#8B5CF6"),
        ])
        st.write("")
        lb = pd.DataFrame(fz["leaderboard"])
        chosen = fz["decision"]["method"]
        lb["role"] = lb["method"].map(lambda m: "Chosen" if m == chosen else
                                      "Previous rule" if m == "AUC-proportional weights" else "Other")
        with st.container(border=True):
            ui.section("All 16 fusion methods", "Mean ROC-AUC over 25 device-grouped folds, ± one standard deviation.")
            lb["lo"], lb["hi"] = lb["auc"] - lb["auc_std"], lb["auc"] + lb["auc_std"]
            tel_only = lb[lb["method"] == "Telemetry only"]
            lb_c = lb[lb["method"] != "Telemetry only"].sort_values("auc", ascending=False)
            color = alt.Color("role:N", title=None, scale=alt.Scale(domain=["Chosen", "Previous rule", "Other"],
                                                                    range=[ui.TIER_COLORS["Normal"], ui.TIER_COLORS["High"], "#3B82F6"]))
            ysort = alt.Y("method:N", sort=lb_c["method"].tolist(), title=None, axis=alt.Axis(labelLimit=260))
            xq = alt.X("auc:Q", title="Mean ROC-AUC (25 folds)", scale=alt.Scale(zero=False))
            err = alt.Chart(lb_c).mark_rule(strokeWidth=2, opacity=0.5).encode(
                y=ysort, x=alt.X("lo:Q", scale=alt.Scale(zero=False)), x2="hi:Q", color=color)
            dots = alt.Chart(lb_c).mark_circle(size=140, opacity=1).encode(
                y=ysort, x=xq, color=color,
                tooltip=["method", "family", "source", alt.Tooltip("auc:Q", format=".4f"), alt.Tooltip("auc_std:Q", format=".4f"),
                         alt.Tooltip("ap:Q", format=".4f"), "wins_vs_previous"])
            ui.show(alt.layer(err, dots), 440)
            if len(tel_only):
                st.caption(f"Not shown (off the scale): Telemetry only, AUC {tel_only['auc'].iat[0]:.4f}. "
                           "Dots = mean AUC, lines = ± one standard deviation across folds.")
        c1, c2 = st.columns(2, gap="medium")
        with c1, st.container(border=True):
            ui.section("Weight curve", "Fused = w × text + (1 − w) × telemetry. Solid = production-like text score; "
                                       "dashed = text on unseen templates.")
            cv = pd.DataFrame(fz["weight_curve"])
            base = alt.Chart(cv).encode(x=alt.X("w_text:Q", title="Text weight w"))
            band = base.mark_area(opacity=0.12, color=ui.BLUE).encode(
                y=alt.Y("lo:Q", title="Mean ROC-AUC", scale=alt.Scale(zero=False)), y2="hi:Q").transform_calculate(
                lo="datum.auc - datum.auc_std", hi="datum.auc + datum.auc_std")
            line = base.mark_line(color=ui.BLUE, strokeWidth=2.6, point=True).encode(
                y="auc:Q", tooltip=[alt.Tooltip("w_text:Q"), alt.Tooltip("auc:Q", format=".4f")])
            stress = base.mark_line(color="#8B5CF6", strokeDash=[5, 4], strokeWidth=2).encode(y="auc_template_text:Q")
            ui.show(alt.layer(band, line, stress), 300)
        with c2, st.container(border=True):
            ui.section("Sensitivity", "AUC when the chosen text weight is moved by ±5 / 10 / 15 %.")
            sn = pd.DataFrame(fz["sensitivity"])
            ui.show(alt.Chart(sn).mark_line(color="#14B8A6", strokeWidth=2.6,
                                            point=alt.OverlayMarkDef(size=90, filled=True, color="#14B8A6")).encode(
                x=alt.X("change:Q", title="Change in text weight", axis=alt.Axis(format="+%")),
                y=alt.Y("auc:Q", title="Mean ROC-AUC", scale=alt.Scale(zero=False)),
                tooltip=[alt.Tooltip("change:Q", format="+.0%"), alt.Tooltip("w_text:Q", format=".3f"),
                         alt.Tooltip("auc:Q", format=".4f")]), 300)
        with st.container(border=True):
            ui.section("Full leaderboard", "Paired against the previous rule on the same 25 folds.")
            st.dataframe(lb[["method", "family", "source", "auc", "auc_std", "ap", "brier", "p50", "vs_previous",
                             "wins_vs_previous", "vs_text", "w_mean"]], hide_index=True, use_container_width=True,
                         column_config={"auc": st.column_config.NumberColumn("AUC", format="%.4f"),
                                        "auc_std": st.column_config.NumberColumn("± std", format="%.4f"),
                                        "ap": st.column_config.NumberColumn("AP", format="%.4f"),
                                        "brier": st.column_config.NumberColumn("Brier", format="%.4f"),
                                        "p50": st.column_config.NumberColumn("P@50", format="%.2f"),
                                        "vs_previous": st.column_config.NumberColumn("Δ vs previous", format="%+.4f"),
                                        "wins_vs_previous": st.column_config.NumberColumn("Wins /25"),
                                        "vs_text": st.column_config.NumberColumn("Δ vs text only", format="%+.4f"),
                                        "w_mean": st.column_config.NumberColumn("Text weight", format="%.2f")})
        ui.callout(f"<b>Decision.</b> {ui.esc(method_text(fz['decision']))}. Chosen with the "
                   "one-standard-error rule: among methods statistically tied with the best, the simplest wins. "
                   f"Stress test (weaker text) picks <b>{ui.esc(fz['stress_test_choice'])}</b>.")

with T_RC:
    if not rc:
        st.info("Root-cause study not run yet.")
    else:
        mode = st.radio("Scenario", list(RC_MODES), format_func=RC_MODES.get, horizontal=True, key="rc_mode")
        rows = rc["boards"][mode]
        fam = {}
        for r in rows:
            fam.setdefault(r["family"], r)
        fb = pd.DataFrame(fam.values())
        best = rc_chosen(rc, mode)
        base = next(r for r in rows if r["label"] == "Baseline (class prior)")
        ui.kpi_row([
            ("Configurations", f"{len(rows):,}", f"{len(fb)} method families", ui.BLUE),
            ("Top-1 correct", ui.pct(best["test_acc1"]), f"baseline {ui.pct(base['test_acc1'])}", "#14B8A6"),
            ("Top-3 correct", ui.pct(best["test_acc3"]), f"baseline {ui.pct(base['test_acc3'])}", "#0EA5E9"),
            ("Macro-F1", f"{best['test_macro_f1']:.3f}", f"baseline {base['test_macro_f1']:.3f}", ui.TIER_COLORS["High"]),
            ("Reference quality", ui.pct(best.get("test_ref_p5") or rc["extra"].get(mode, {}).get("reference_p5")),
             "same-cause share of top-5 references", "#8B5CF6"),
        ])
        st.write("")
        with st.container(border=True):
            ui.section("Best configuration per method family",
                       "Selected on development-week macro-F1 (dots); untouched-week result shown as rings.")
            fb["role"] = fb["label"].map(lambda x: "Chosen" if x == best["label"] else
                                         "Baseline" if x == base["label"] else "Other")
            order = fb.sort_values("dev_macro_f1", ascending=False)["family"].tolist()
            color = alt.Color("role:N", title=None, scale=alt.Scale(domain=["Chosen", "Baseline", "Other"],
                                                                    range=[ui.TIER_COLORS["Normal"], ui.TIER_COLORS["Critical"], ui.BLUE]))
            y = alt.Y("family:N", sort=order, title=None, axis=alt.Axis(labelLimit=320))
            dev_pts = alt.Chart(fb).mark_circle(size=150, opacity=1).encode(
                y=y, x=alt.X("dev_macro_f1:Q", title="Macro-F1", scale=alt.Scale(zero=True)), color=color,
                tooltip=["label", alt.Tooltip("dev_macro_f1:Q", format=".3f"), alt.Tooltip("test_macro_f1:Q", format=".3f"),
                         alt.Tooltip("test_acc1:Q", format=".1%"), alt.Tooltip("test_acc3:Q", format=".1%")])
            test_pts = alt.Chart(fb).mark_point(size=150, filled=False, strokeWidth=2).encode(
                y=y, x="test_macro_f1:Q", color=color)
            ui.show(alt.layer(dev_pts, test_pts), max(260, 30 * len(fb)))
        c1, c2 = st.columns([1, 1.3], gap="medium")
        with c1, st.container(border=True):
            ui.section("Per root cause (winner, untouched week)", "Where the chosen method is reliable and where it is not.")
            pc = pd.DataFrame(rc["extra"][mode]["per_class"])
            st.dataframe(pc, hide_index=True, use_container_width=True, column_config={
                "root_cause": "Root cause", "precision": st.column_config.ProgressColumn("Precision", min_value=0, max_value=1, format="%.2f"),
                "recall": st.column_config.ProgressColumn("Recall", min_value=0, max_value=1, format="%.2f"),
                "f1": st.column_config.NumberColumn("F1", format="%.2f"), "support": "Tickets"})
        with c2, st.container(border=True):
            ui.section("Every configuration", "Ranked by development-week macro-F1.")
            allr = pd.DataFrame(rows)[["label", "family", "dev_macro_f1", "dev_acc1", "test_macro_f1", "test_acc1",
                                       "test_acc3", "test_ref_p5"]]
            st.dataframe(allr, hide_index=True, use_container_width=True, height=380, column_config={
                "label": st.column_config.TextColumn("Configuration", width="large"),
                "dev_macro_f1": st.column_config.NumberColumn("Dev F1", format="%.3f"),
                "dev_acc1": st.column_config.NumberColumn("Dev top-1", format="%.3f"),
                "test_macro_f1": st.column_config.NumberColumn("Test F1", format="%.3f"),
                "test_acc1": st.column_config.NumberColumn("Test top-1", format="%.3f"),
                "test_acc3": st.column_config.NumberColumn("Test top-3", format="%.3f"),
                "test_ref_p5": st.column_config.NumberColumn("Ref P@5", format="%.3f")})
        ui.callout(f"<b>Decision.</b> {ui.esc(best['label'])}. Root cause = what actually fixed past tickets (read from "
                   "close notes). Selection: highest macro-F1 (rare device causes count as much as common ones) among "
                   "configurations whose top-1 and top-3 are at least the class-prior baseline's; if none, the top-3 "
                   "floor alone.")
        rules = rc["extra"][mode].get("rules")
        if rules:
            with st.container(border=True):
                ui.section("Selection rules compared", "Each rule picks on development weeks; results on the untouched week.")
                names = {"previous": "Max macro-F1 (previous rule)", "chosen": "Macro-F1 with top-3 floor (chosen)",
                         "acc3": "Max top-3", "acc1": "Max top-1"}
                rr = [{"Rule": "Baseline (class prior)", **{kk: base[kk] for kk in ("label", "test_macro_f1", "test_acc1", "test_acc3")}}]
                rr += [{"Rule": names[kk], **v} for kk, v in rules.items()]
                st.dataframe(pd.DataFrame(rr)[["Rule", "label", "test_macro_f1", "test_acc1", "test_acc3"]], hide_index=True,
                             use_container_width=True, column_config={
                                 "label": st.column_config.TextColumn("Configuration", width="large"),
                                 "test_macro_f1": st.column_config.NumberColumn("Macro-F1", format="%.3f"),
                                 "test_acc1": st.column_config.NumberColumn("Top-1", format="%.3f"),
                                 "test_acc3": st.column_config.NumberColumn("Top-3", format="%.3f")})
        fs = rc["extra"].get("feature_sets")
        if fs and mode == "Cd":
            with st.container(border=True):
                ui.section("Do the 13 extra Orion tables help?",
                           f"Same {fs['n_cases']:,} incident cases for every feature set (no incident-vs-control leak).")
                fsd = pd.DataFrame([{"Feature set": n, **(v or {})} for n, v in fs["best_per_set"].items()])
                ui.show(alt.Chart(fsd).mark_bar(cornerRadiusEnd=3).encode(
                    y=alt.Y("Feature set:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
                    x=alt.X("dev_macro_f1:Q", title="Development macro-F1 (best method per set)", scale=alt.Scale(zero=False)),
                    color=alt.condition(alt.datum["Feature set"] == "Base (15 metrics, current)",
                                        alt.value(ui.TIER_COLORS["Normal"]), alt.value(ui.BLUE)),
                    tooltip=["Feature set", "label", alt.Tooltip("dev_macro_f1:Q", format=".3f"),
                             alt.Tooltip("test_macro_f1:Q", format=".3f"), alt.Tooltip("test_acc3:Q", format=".1%")]), 340)
                st.caption(f"Decision: {'adopt ' + ', '.join(fs['adopt']) if fs['adopt'] else 'keep base features'} - "
                           f"best with extras {fs['gain']:+.3f} vs base; adoption needs +0.02 and a win on every week.")

with T_CAL:
    if not cb:
        st.info("Calibration study not run yet.")
    else:
        d = cb["decision"]
        cal = pd.DataFrame(cb["calibration"])
        r = cal[cal["key"] == d["method"]].iloc[0]
        raw = cal[cal["key"] == "none"].iloc[0]
        cut = next(x for x in cb["pairs"] if x["cal"] == d["method"] and x["cut"] == d["tiers"])
        ui.kpi_row([
            ("Calibration", r["method"].split(" (")[0], f"of {len(cal)} methods", ui.BLUE),
            ("Brier (unseen)", f"{r['test_brier']:.4f}", f"raw {raw['test_brier']:.4f}", "#14B8A6"),
            ("Calibration error", f"{r['test_ece']:.3f}", f"raw {raw['test_ece']:.3f}", "#0EA5E9"),
            ("Mean risk vs actual", f"{r['test_mean_pred']:.3f} / {r['test_observed']:.3f}",
             f"raw {raw['test_mean_pred']:.3f}", ui.TIER_COLORS["High"]),
            ("Tier rule", cut["cut_name"].split(" (")[0], f"shortfall {cut['test_shortfall']:.3f} unseen", "#8B5CF6"),
        ])
        st.write("")
        c1, c2 = st.columns(2, gap="medium")
        with c1, st.container(border=True):
            ui.section("Reliability on the unseen week", "Predicted risk vs observed ticket rate per score bin. Diagonal = perfect.")
            rel = []
            for key, name in (("none", "Raw score"), (d["method"], "Calibrated")):
                for b in cb["reliability_test"][key]:
                    rel.append({"series": name, **b})
            rel = pd.DataFrame(rel)
            diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(strokeDash=[4, 4], color="#94A3B8").encode(x="x:Q", y="y:Q")
            pts = alt.Chart(rel).mark_line(point=True, strokeWidth=2.4).encode(
                x=alt.X("mean_score:Q", title="Predicted risk"), y=alt.Y("observed_rate:Q", title="Observed rate"),
                color=alt.Color("series:N", title=None, scale=alt.Scale(range=[ui.TIER_COLORS["High"], ui.BLUE])),
                tooltip=["series", "bin", alt.Tooltip("mean_score:Q", format=".3f"),
                         alt.Tooltip("observed_rate:Q", format=".3f"), "n"])
            ui.show(alt.layer(diag, pts), 320)
        with c2, st.container(border=True):
            ui.section("All calibration methods", "Selected on development Brier; within 1% = tie, simplest wins.")
            st.dataframe(cal[["method", "dev_brier", "test_brier", "test_ece", "test_slope", "test_auc"]], hide_index=True,
                         use_container_width=True, column_config={
                             "method": st.column_config.TextColumn("Method", width="large"),
                             "dev_brier": st.column_config.NumberColumn("Dev Brier", format="%.4f"),
                             "test_brier": st.column_config.NumberColumn("Unseen Brier", format="%.4f"),
                             "test_ece": st.column_config.NumberColumn("Unseen ECE", format="%.4f"),
                             "test_slope": st.column_config.NumberColumn("Slope", format="%.2f"),
                             "test_auc": st.column_config.NumberColumn("AUC", format="%.4f")})
        with st.container(border=True):
            ui.section("Tier cut-off rules", "Shortfall = how far a tier's precision falls below its promise (0 = kept).")
            pr = pd.DataFrame([x for x in cb["pairs"] if x["cal"] == d["method"]])
            st.dataframe(pr[["cut_name", "dev_shortfall", "dev_flagged", "test_shortfall", "test_flagged"]], hide_index=True,
                         use_container_width=True, column_config={
                             "cut_name": st.column_config.TextColumn("Rule", width="large"),
                             "dev_shortfall": st.column_config.NumberColumn("Dev shortfall", format="%.3f"),
                             "dev_flagged": st.column_config.NumberColumn("Dev flagged / tier", format="%.0f"),
                             "test_shortfall": st.column_config.NumberColumn("Unseen shortfall", format="%.3f"),
                             "test_flagged": st.column_config.NumberColumn("Unseen flagged / tier", format="%.0f")})
            tiers = pd.DataFrame([{"Tier": n, **v} for n, v in cut["test_tiers"].items()])
            st.dataframe(tiers[["Tier", "target_precision", "threshold", "test_precision", "flagged"]], hide_index=True,
                         use_container_width=True, column_config={
                             "target_precision": st.column_config.NumberColumn("Target", format="%.2f"),
                             "threshold": st.column_config.NumberColumn("Cut-off", format="%.3f"),
                             "test_precision": st.column_config.NumberColumn("Unseen precision", format="%.2f"),
                             "flagged": "Flagged"})
        ui.callout("<b>What the risk means.</b> Calibrated to the training mix (all incident devices + a random fleet "
                   "sample), so it is richer in incidents than the whole fleet. Ranking is unchanged; a fleet-wide "
                   "probability needs a prior-shift correction once fleet size and weekly ticket rate are known.")

with T_PRED:
    if not p:
        st.info("Predictor study not run yet.")
    else:
        fam = pd.DataFrame([{"algorithm": n, **{kk: v for kk, v in f.items() if kk != "all_combos"}}
                            for n, f in p["families"].items()])
        with st.container(border=True):
            ui.section("Best combination per algorithm",
                       f"CV on {', '.join(p['dev_weeks'])} (used to choose) vs untouched {p['test_week']} (reported only).")
            long = fam.melt(id_vars="algorithm", value_vars=["cv_auc", "test_auc"], var_name="split", value_name="auc")
            long["split"] = long["split"].map({"cv_auc": "CV (selection)", "test_auc": "Untouched week"})
            ui.show(alt.Chart(long).mark_bar(cornerRadiusEnd=3).encode(
                y=alt.Y("algorithm:N", sort=alt.EncodingSortField("auc", op="max", order="descending"), title=None),
                x=alt.X("auc:Q", title="ROC-AUC", scale=alt.Scale(domain=[0.45, 0.8])),
                yOffset="split:N", color=alt.Color("split:N", title=None, scale=alt.Scale(range=[ui.BLUE, "#14B8A6"])),
                tooltip=["algorithm", "split", alt.Tooltip("auc:Q", format=".4f")]), 420)
        with st.container(border=True):
            ui.section("Every hyperparameter combination", "Each dot is one combination's CV AUC.")
            combos = pd.DataFrame([{"algorithm": n, "cv_auc": c["cv_auc"], "params": ", ".join(f"{kk.split('__')[-1]}={v}"
                                   for kk, v in c["params"].items())} for n, f in p["families"].items() for c in f["all_combos"]])
            ui.show(alt.Chart(combos.dropna()).mark_circle(size=46, opacity=0.6).encode(
                y=alt.Y("algorithm:N", title=None, sort=alt.EncodingSortField("cv_auc", op="max", order="descending")),
                x=alt.X("cv_auc:Q", title="CV ROC-AUC", scale=alt.Scale(zero=False)),
                color=alt.Color("algorithm:N", legend=None, scale=alt.Scale(range=ui.PALETTE)),
                tooltip=["algorithm", alt.Tooltip("cv_auc:Q", format=".4f"), "params"]), 380)

with T_TEXT:
    if not t:
        st.info("Text study not run yet.")
    else:
        fam = pd.DataFrame([{"algorithm": n, **{kk: v for kk, v in f.items() if kk != "all_combos"}}
                            for n, f in t["families"].items()]).sort_values("cv_auc", ascending=False)
        with st.container(border=True):
            ui.section("Text model leaderboard", f"Template-held-out CV · {t['n_templates']:,} distinct ticket templates.")
            st.dataframe(fam[["algorithm", "combinations", "cv_auc", "cv_auc_std", "cv_f1", "unseen_template_auc",
                              "unseen_template_f1"]], hide_index=True, use_container_width=True, column_config={
                "cv_auc": st.column_config.NumberColumn("CV AUC", format="%.4f"),
                "cv_auc_std": st.column_config.NumberColumn("± std", format="%.4f"),
                "cv_f1": st.column_config.NumberColumn("CV macro-F1", format="%.4f"),
                "unseen_template_auc": st.column_config.NumberColumn("Held-out AUC", format="%.4f"),
                "unseen_template_f1": st.column_config.NumberColumn("Held-out F1", format="%.4f")})
        best = t["families"][t["decision"]["algorithm"]]
        ui.callout(f"<b>Memorisation check.</b> Random-split AUC {t['random_split_auc']:.4f} vs unseen-template AUC "
                   f"{best['unseen_template_auc']:.4f}. The small gap means the text model generalises to new ticket "
                   "wording rather than memorising catalog templates.")

with T_KG:
    if not k:
        st.info("Knowledge Graph study not run yet.")
    else:
        rows = pd.DataFrame(k["rows"])
        rows["setting"] = rows.apply(lambda r: f"{r['method']} · p{r['symptom_pct']} · "
                                     + (f"s{r['min_support']} · {r['scoring']}" if r["method"] == "pattern" else f"k={r['k']}"), axis=1)
        with st.container(border=True):
            ui.section("Accuracy of 'likely issue' and 'usual fix' on the untouched week",
                       "Useful accuracy = correct answers ÷ all device-health tickets (abstaining counts as wrong).")
            top = rows.head(15).melt(id_vars="setting", value_vars=["issue_useful", "fix_useful"], var_name="what",
                                     value_name="acc")
            top["what"] = top["what"].map({"issue_useful": "Likely issue", "fix_useful": "Usual fix"})
            base = pd.DataFrame({"what": ["Likely issue", "Usual fix"],
                                 "acc": [k["baseline"]["issue_useful"], k["baseline"]["fix_useful"]]})
            bars = alt.Chart(top).mark_bar(cornerRadiusEnd=3).encode(
                y=alt.Y("setting:N", sort=None, title=None, axis=alt.Axis(labelLimit=280)), yOffset="what:N",
                x=alt.X("acc:Q", title="Useful accuracy", axis=alt.Axis(format="%")),
                color=alt.Color("what:N", title=None, scale=alt.Scale(range=[ui.BLUE, "#14B8A6"])),
                tooltip=["setting", "what", alt.Tooltip("acc:Q", format=".1%")])
            rule = alt.Chart(base).mark_rule(strokeDash=[5, 4], strokeWidth=2).encode(
                x="acc:Q", color=alt.Color("what:N", legend=None, scale=alt.Scale(range=[ui.BLUE, "#14B8A6"])))
            ui.show(alt.layer(bars, rule), 520)
            st.caption(f"Dashed lines = naive baselines: always '{k['baseline']['majority_issue']}' / "
                       f"always '{k['baseline']['majority_fix']}'.")
        st.dataframe(rows[["setting", "patterns", "issue_useful", "issue_coverage", "fix_useful", "combined", "kg_auc"]],
                     hide_index=True, use_container_width=True, column_config={
                         "issue_useful": st.column_config.NumberColumn("Issue acc", format="%.3f"),
                         "issue_coverage": st.column_config.NumberColumn("Coverage", format="%.2f"),
                         "fix_useful": st.column_config.NumberColumn("Fix acc", format="%.3f"),
                         "combined": st.column_config.NumberColumn("Combined", format="%.3f"),
                         "kg_auc": st.column_config.NumberColumn("KG-only AUC", format="%.3f")})

with T_WIN:
    if not w:
        st.info("Window study not run yet.")
    else:
        with st.container(border=True):
            ui.section("Lookback × minimum coverage", "CV ROC-AUC for every window setting (darker = better).")
            wd = pd.DataFrame(w["rows"])
            heat = alt.Chart(wd).mark_rect(cornerRadius=4, stroke="white", strokeWidth=2).encode(
                x=alt.X("lookback:O", title="Lookback (days)"), y=alt.Y("min_coverage:O", title="Min coverage (days)"),
                color=alt.Color("cv_auc:Q", title="CV AUC", scale=alt.Scale(scheme="blues")),
                tooltip=["lookback", "min_coverage", "devices", alt.Tooltip("cv_auc:Q", format=".4f")])
            txt = heat.mark_text(fontWeight=700, fontSize=13).encode(text=alt.Text("cv_auc:Q", format=".4f"),
                                                                     color=alt.value("#0F172A"))
            ui.show(alt.layer(heat, txt), 260)
