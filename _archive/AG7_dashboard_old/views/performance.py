import json

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.metrics import precision_recall_curve

import common as ui
from orion_ew.common import config as C

ui.require_data()
card = ui.model_card()

ui.page_header("Govern", "Model Performance",
               "Every number here is measured on the latest week of data, which the model never saw "
               "during training. That is a forecast test, not a fit test.",
               [f"Model card {card['generated_at'][:10]}", card["algorithm"]])

target = st.radio("Prediction target", ["Device-health ticket (primary)", "Any ticket"], horizontal=True,
                  label_visibility="collapsed")
t = card["targets"]["hw" if target.startswith("Device") else "any"]
p25 = t["precision_at_k"].get("25", {})
lt = t.get("lead_time") or card["targets"]["hw"].get("lead_time", [])
horizon = max([r["days_ahead"] for r in lt if r["auc"] >= 0.70] or [C.GAP])

RES = C.THESIS_OUT / "results"
fleet_ok = target.startswith("Device") and all((RES / f).exists() for f in ("rq1_core.json", "capacity.csv",
                                                                              "rq1_tiers.csv"))
fleet = fleet_ok and st.radio(
    "Scale", ["Sample · test set (all ticket devices + healthy sample)", "Fleet · all Orion devices"],
    horizontal=True, label_visibility="collapsed").startswith("Fleet")
if fleet_ok:
    rq1 = json.loads((RES / "rq1_core.json").read_text())
    cap = pd.read_csv(RES / "capacity.csv")
    fi, ap = rq1["fleet"], rq1["pr_auc"]
if fleet:
    c10 = cap[(cap["scale"] == "fleet") & (cap["alerts_per_day"] == 10)].iloc[0]
    ui.callout(f"<b>Fleet scale.</b> The test set holds every ticket device but only a sample of healthy ones. "
               f"Across the real fleet ({fi['fleet_orion_devices']:,} Orion devices, about "
               f"{fi['eligible_fleet']:,.0f} healthy and scored each week) each sampled healthy device stands for "
               f"<b>{1 / fi['neg_fraction']:,.0f}</b> real ones, so tickets are about 1 in "
               f"{1 / ap['fleet_base_rate']:,.0f} devices. Devices with other (not device-health) tickets are all "
               "in the test set and count once each. Ranking (ROC-AUC) does not change; precision does.")
    st.write("")

tm = card["text_model"]
ap_kpi = (("Average precision · fleet", f"{ap['fleet_value']:.3f}",
           f"<b>{ap['fleet_value'] / ap['fleet_base_rate']:.0f}×</b> random (base rate {ui.pct(ap['fleet_base_rate'], 2)})",
           "#0EA5E9") if fleet else
          ("Average precision", f"{t['avg_precision']:.3f}", f"base rate <b>{ui.pct(t['base_rate'], 1)}</b>", "#0EA5E9"))
prec_kpi = (("Precision @ 10 alerts/day · fleet", ui.pct(c10["precision"], 1),
             f"95% CI {ui.pct(c10['ci_low'], 1)}–{ui.pct(c10['ci_high'], 1)} · "
             f"<b>{c10['precision'] / ap['fleet_base_rate']:.0f}×</b> random", "#14B8A6") if fleet else
            ("Precision @ top 25", ui.pct(p25.get("precision")), f"<b>{p25.get('lift', 0):.1f}×</b> lift over random",
             "#14B8A6"))

ui.kpi_row([
    ("ROC-AUC · unseen week", f"{t['auc']:.3f}", f"train {', '.join(t['train_weeks'])} → test {t['test_week']}",
     ui.BLUE),
    ap_kpi,
    prec_kpi,
    ("Warning horizon", f"{horizon} days", "AUC stays ≥ 0.70 this far ahead", ui.TIER_COLORS["High"]),
    ("Signal A text model", f"{tm.get('strict_template_auc', tm.get('unseen_template_auc', tm['test_auc'])):.3f}",
     f"AUC on <b>unseen ticket topics</b> (near-duplicates merged) · {tm.get('unseen_template_auc', 0):.3f} on "
     f"unseen templates", "#8B5CF6"),
])
st.write("")

c1, c2 = st.columns(2, gap="medium")
with c1, st.container(border=True):
    ui.section("ROC curve", "True-positive rate against false-positive rate on the unseen week.")
    roc = pd.DataFrame(t["roc"])
    area = alt.Chart(roc).mark_area(color=ui.BLUE, opacity=0.12, line={"color": ui.BLUE, "strokeWidth": 2.4},
                                    interpolate="step-after").encode(
        x=alt.X("fpr:Q", title="False-positive rate", axis=alt.Axis(format="%")),
        y=alt.Y("tpr:Q", title="True-positive rate", axis=alt.Axis(format="%")))
    diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(color="#94A3B8", strokeDash=[5, 4]).encode(
        x="x:Q", y="y:Q")
    label = alt.Chart(pd.DataFrame({"x": [0.62], "y": [0.2], "t": [f"AUC {t['auc']:.3f}"]})).mark_text(
        fontSize=15, fontWeight=800, color=ui.BLUE, align="left").encode(x="x:Q", y="y:Q", text="t:N")
    ui.show(alt.layer(area, diag, label), 300)
def capacity_chart(cap):
    cd = cap.assign(Scale=cap["scale"].map({"sample": "Sample", "fleet": "Fleet"}),
                    N=cap["alerts_per_day"].astype(str) + "/day")
    enc = dict(x=alt.X("N:N", sort=alt.SortField("alerts_per_day"), title="Alerts per day",
                       axis=alt.Axis(labelAngle=0)), xOffset=alt.XOffset("Scale:N", sort=["Sample", "Fleet"]))
    bars = alt.Chart(cd).mark_bar(cornerRadiusEnd=4, size=22).encode(
        **enc, y=alt.Y("precision:Q", title="Precision", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Scale:N", sort=["Sample", "Fleet"], scale=alt.Scale(range=["#94A3B8", "#14B8A6"]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Scale", "N", alt.Tooltip("precision:Q", format=".1%"), alt.Tooltip("ci_low:Q", format=".1%"),
                 alt.Tooltip("ci_high:Q", format=".1%"), alt.Tooltip("true_alerts_per_day:Q", format=".1f")])
    err = alt.Chart(cd).mark_rule(color=ui.INK, strokeWidth=1.4).encode(**enc, y="ci_low:Q", y2="ci_high:Q")
    txt = bars.mark_text(dy=-9, fontWeight=700, color=ui.INK, fontSize=11).encode(
        text=alt.Text("precision:Q", format=".0%"))
    return alt.layer(bars, err, txt)


with c2, st.container(border=True):
    if fleet:
        ui.section("Precision at team capacity", "If engineers work N alerts a day for a week, how many are real. "
                                                 "Sample against fleet; lines show the 95% CI.")
        ui.show(capacity_chart(cap), 300)
    else:
        ui.section("Precision at the top of the list", "If engineers work the top K devices, how many were real.")
        pk = pd.DataFrame([{"K": f"Top {k}", "k": int(k), "precision": v["precision"], "lift": v["lift"]}
                           for k, v in t["precision_at_k"].items()])
        bars = alt.Chart(pk).mark_bar(cornerRadiusEnd=5, color="#14B8A6", size=38).encode(
            x=alt.X("K:N", sort=alt.SortField("k"), title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("precision:Q", title="Precision", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
            tooltip=["K", alt.Tooltip("precision:Q", format=".0%"), alt.Tooltip("lift:Q", format=".1f")])
        txt = bars.mark_text(dy=-9, fontWeight=700, color=ui.INK).encode(text=alt.Text("precision:Q", format=".0%"))
        base = alt.Chart(pd.DataFrame({"y": [t["base_rate"]]})).mark_rule(color=ui.TIER_COLORS["Critical"],
                                                                           strokeDash=[5, 4]).encode(y="y:Q")
        ui.show(alt.layer(bars, txt, base), 300)

c3, c4 = st.columns(2, gap="medium")
with c3, st.container(border=True):
    ui.section("How early can we warn?", f"{C.LEAD_TIME_WIDTH}-day telemetry window ending N days before the "
                                         "ticket. A flat line means a real early-warning signal.")
    lt_csv = RES / "lead_time.csv"
    ltd = (pd.read_csv(lt_csv).rename(columns={"roc_auc": "auc"}) if target.startswith("Device") and lt_csv.exists()
           else pd.DataFrame(lt))
    xs = alt.X("days_ahead:Q", title="Days before the ticket", scale=alt.Scale(domain=[0, ltd["days_ahead"].max() + 1]))
    line = alt.Chart(ltd).mark_line(color=ui.TIER_COLORS["High"], strokeWidth=2.6,
                                    point=alt.OverlayMarkDef(size=60, filled=True)).encode(
        x=xs, y=alt.Y("auc:Q", title="ROC-AUC", scale=alt.Scale(domain=[0.5, 0.85])),
        tooltip=["days_ahead", alt.Tooltip("auc:Q", format=".3f")] +
                ([alt.Tooltip("roc_ci_low:Q", format=".3f"), alt.Tooltip("roc_ci_high:Q", format=".3f")]
                 if "roc_ci_low" in ltd else []))
    layers = [alt.Chart(pd.DataFrame({"y": [0.7]})).mark_rule(color="#94A3B8", strokeDash=[4, 4]).encode(y="y:Q")]
    if "roc_ci_low" in ltd:
        layers.append(alt.Chart(ltd).mark_area(color=ui.TIER_COLORS["High"], opacity=0.15).encode(
            x=xs, y="roc_ci_low:Q", y2="roc_ci_high:Q"))
    else:
        layers.append(line.mark_text(dy=-14, fontWeight=700, color=ui.INK).encode(text=alt.Text("auc:Q", format=".3f")))
    ui.show(alt.layer(*layers, line), 280)
with c4, st.container(border=True):
    ui.section("Is it degradation or just device state?",
               "AUC when the model may only use level features (where the device is) or trend features "
               "(how it is changing).")
    ab = pd.DataFrame([{"family": k, "auc": v} for k, v in t["ablation"].items()])
    ui.show(alt.layer(
        alt.Chart(ab).mark_bar(cornerRadiusEnd=5, size=34).encode(
            y=alt.Y("family:N", title=None, sort=["All features", "Levels only", "Trends only"]),
            x=alt.X("auc:Q", title="ROC-AUC", scale=alt.Scale(domain=[0.5, 0.8])),
            color=alt.Color("family:N", legend=None, scale=alt.Scale(range=[ui.BLUE, "#0EA5E9", "#14B8A6"]))),
        alt.Chart(ab).mark_text(align="left", dx=6, fontWeight=700, color=ui.INK).encode(
            y=alt.Y("family:N", sort=["All features", "Levels only", "Trends only"]), x="auc:Q",
            text=alt.Text("auc:Q", format=".3f"))), 280)

c5, c6 = st.columns(2, gap="medium")
with c5, st.container(border=True):
    ci = t.get("importance_ci")
    if ci:
        ui.section("What the model relies on", "How much ROC-AUC on the unseen week drops when a signal is "
                                               "scrambled (30 shuffles; line = 95% range). Bigger = more relied on.")
        imp = pd.DataFrame([{"signal": C.METRIC_LABELS.get(k, (k, ""))[0], "importance": v, "lo": ci[k][0],
                             "hi": ci[k][1]} for k, v in t["importance_by_metric"].items()])
        ys = alt.Y("signal:N", sort=alt.EncodingSortField("importance", order="descending"), title=None)
        bars = alt.Chart(imp).mark_bar(cornerRadiusEnd=4, color=ui.BLUE).encode(
            y=ys, x=alt.X("importance:Q", title="ROC-AUC drop when scrambled"),
            tooltip=["signal", alt.Tooltip("importance:Q", format=".4f"), alt.Tooltip("lo:Q", format=".4f"),
                     alt.Tooltip("hi:Q", format=".4f")])
        ui.show(alt.layer(bars, alt.Chart(imp).mark_rule(color=ui.INK).encode(y=ys, x="lo:Q", x2="hi:Q")), 380)
    else:
        ui.section("What the model relies on", "Feature importance summed per telemetry signal.")
        imp = pd.DataFrame([{"signal": C.METRIC_LABELS.get(k, (k, ""))[0], "importance": v}
                            for k, v in t["importance_by_metric"].items()])
        ui.show(alt.Chart(imp).mark_bar(cornerRadiusEnd=4, color=ui.BLUE).encode(
            y=alt.Y("signal:N", sort="-x", title=None), x=alt.X("importance:Q", title="Share of importance",
                                                                axis=alt.Axis(format="%")),
            tooltip=["signal", alt.Tooltip("importance:Q", format=".1%")]), 380)
with c6, st.container(border=True):
    ui.section("Calibration", "Predicted risk against the observed ticket rate on the unseen week.")
    cal = pd.DataFrame(t["calibration"])
    pts = alt.Chart(cal).mark_line(color="#8B5CF6", strokeWidth=2.4,
                                   point=alt.OverlayMarkDef(filled=True)).encode(
        x=alt.X("mean_score:Q", title="Mean predicted risk", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")),
        y=alt.Y("observed_rate:Q", title="Observed ticket rate", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format="%")),
        size=alt.Size("n:Q", legend=None, scale=alt.Scale(range=[30, 400])),
        tooltip=["bin", "n", alt.Tooltip("mean_score:Q", format=".0%"), alt.Tooltip("observed_rate:Q", format=".0%")])
    ui.show(alt.layer(diag, pts), 380)

pred_file = sorted(C.EVAL.glob("w*_predictions.parquet"))
if target.startswith("Device") and pred_file and (RES / "rq1_model_vs_baselines.csv").exists():
    c9, c10 = st.columns(2, gap="medium")
    with c9, st.container(border=True):
        ui.section("Precision-recall curve", "Precision at every recall on the unseen week (sample scale). "
                                             "The dashed line is the share of devices with a device-health ticket.")
        pr = pd.read_parquet(pred_file[-1], columns=["y", "score"])
        p_, r_, _ = precision_recall_curve(pr["y"], pr["score"])
        keep = np.unique(np.linspace(0, len(p_) - 1, min(400, len(p_))).astype(int))
        prc = pd.DataFrame({"recall": r_[keep], "precision": p_[keep]})
        ui.show(alt.layer(
            alt.Chart(prc).mark_line(color="#0EA5E9", strokeWidth=2.4, interpolate="step-after").encode(
                x=alt.X("recall:Q", title="Recall", axis=alt.Axis(format="%")),
                y=alt.Y("precision:Q", title="Precision", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
                tooltip=[alt.Tooltip("recall:Q", format=".0%"), alt.Tooltip("precision:Q", format=".0%")]),
            alt.Chart(pd.DataFrame({"y": [pr["y"].mean()]})).mark_rule(color="#94A3B8", strokeDash=[5, 4]).encode(
                y="y:Q")), 300)
    with c10, st.container(border=True):
        ui.section("Model against simple baselines", "ROC-AUC on the unseen week with 95% CI. A baseline whose "
                                                     "range overlaps the model's is not clearly worse.")
        mb = pd.read_csv(RES / "rq1_model_vs_baselines.csv")
        ys = alt.Y("model:N", sort=alt.EncodingSortField("roc_auc", order="descending"), title=None)
        ui.show(alt.layer(
            alt.Chart(mb).mark_bar(cornerRadiusEnd=4, size=18).encode(
                y=ys, x=alt.X("roc_auc:Q", title="ROC-AUC", scale=alt.Scale(domain=[0.4, 0.9])),
                color=alt.condition(alt.datum.model == mb["model"].iat[0], alt.value(ui.BLUE), alt.value("#94A3B8")),
                tooltip=["model", alt.Tooltip("roc_auc:Q", format=".3f"), alt.Tooltip("pr_auc:Q", format=".3f")]),
            alt.Chart(mb).mark_rule(color=ui.INK).encode(y=ys, x="roc_ci_low:Q", x2="roc_ci_high:Q")), 300)

if target.startswith("Device") and (RES / "backtest_summary.csv").exists():
    with st.container(border=True):
        ui.section("Backtest: the product as it would have run", "Train only on what was known on the as-of day, "
                                                                 "score every device, then check who filed a "
                                                                 "device-health ticket in the next days. New "
                                                                 "warnings only (no recent ticket).")
        bs = pd.read_csv(RES / "backtest_summary.csv")
        bs = bs[bs["group"] == "new"]
        view = bs.pivot_table(index=["backtest", "as_of", "horizon_days", "positives"], columns="scale",
                              values=["roc_auc", "pr_auc"]).reset_index()
        view.columns = [" ".join(str(x) for x in c if x).strip() for c in view.columns]
        view = view.rename(columns={"backtest": "Backtest", "as_of": "As of", "horizon_days": "Days ahead",
                                    "positives": "Tickets", "roc_auc fleet": "ROC-AUC (fleet)",
                                    "roc_auc sample": "ROC-AUC (sample)", "pr_auc fleet": "PR-AUC (fleet)",
                                    "pr_auc sample": "PR-AUC (sample)"})
        st.dataframe(view, hide_index=True, use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.3f") for c in view.columns
                                    if "AUC" in c})

c7, c8 = st.columns([1, 1.2], gap="medium")
with c7, st.container(border=True):
    ui.section("Alert budget tiers", "Tiers are the top N new warnings a day the team can review (no probability "
                                     "cut-offs). Precision of each budget on the unseen week, sample and fleet scale.")
    bt = t.get("budget_tiers", {})
    tiers = pd.DataFrame([{"Tier": k, "Alerts / day": v["alerts_per_day"],
                           "Sample precision": v["sample"]["precision"],
                           "Sample 95% CI": f"{v['sample']['ci'][0]:.2f}-{v['sample']['ci'][1]:.2f}",
                           "Recall": v["sample"]["recall"], "Fleet precision": v["fleet"]["precision"],
                           "Fleet 95% CI": f"{v['fleet']['ci'][0]:.3f}-{v['fleet']['ci'][1]:.3f}"}
                          for k, v in bt.items()])
    st.dataframe(tiers, hide_index=True, use_container_width=True, column_config={
        "Sample precision": st.column_config.NumberColumn(format="%.2f"),
        "Recall": st.column_config.NumberColumn(format="%.2f"),
        "Fleet precision": st.column_config.NumberColumn(format="%.3f")})
    st.caption("Cumulative: Elevated includes the High devices. Fleet = each sampled healthy device weighted to the "
               "whole no-ticket Orion fleet; the fleet budget competes with ~365k devices, hence the low precision.")
    d = card["data"]
    st.markdown(f"""<div class="muted" style="line-height:1.7">
Training devices <b>{d['devices_in_training']:,}</b> · with a ticket <b>{d['devices_with_ticket']:,}</b> ·
device-health <b>{d['device_health_tickets']:,}</b> · feedback rows <b>{d['feedback_rows']}</b><br>
Window: {card['window']['lookback_days']}-day lookback, ends {card['window']['gap_days']} days before the ticket,
≥ {card['window']['min_coverage_days']} days of telemetry required<br>
Params: {ui.esc(', '.join(f'{k}={v}' for k, v in card['params'].items()))}</div>""", unsafe_allow_html=True)
with c8, st.container(border=True):
    ui.section("Known limitations", "Stated so these results are read correctly.")
    st.markdown("".join(f'<div class="insight" style="padding:.6rem .85rem;margin-bottom:.45rem">'
                        f'<div class="insight-s" style="margin:0">{ui.esc(x)}</div></div>'
                        for x in card["limitations"]), unsafe_allow_html=True)

ui.callout("<b>Validation history.</b> Time-split validation (train on earlier weeks, test on the next) matched "
           "the random-split score, so the model is forecasting rather than memorising. A processing-fingerprint "
           "leak and a telemetry-density confound were found and removed. Labels were cleaned so peripheral, "
           "access and software tickets are not treated as device-health signals.")
