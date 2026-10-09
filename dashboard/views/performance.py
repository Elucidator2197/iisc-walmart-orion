import altair as alt
import pandas as pd
import streamlit as st

import common as ui
from orion_ew import config as C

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

ui.kpi_row([
    ("ROC-AUC · unseen week", f"{t['auc']:.3f}", f"train {', '.join(t['train_weeks'])} → test {t['test_week']}",
     ui.BLUE),
    ("Average precision", f"{t['avg_precision']:.3f}", f"base rate <b>{ui.pct(t['base_rate'], 1)}</b>", "#0EA5E9"),
    ("Precision @ top 25", ui.pct(p25.get("precision")), f"<b>{p25.get('lift', 0):.1f}×</b> lift over random",
     "#14B8A6"),
    ("Warning horizon", f"{horizon} days", "AUC stays ≥ 0.70 this far ahead", ui.TIER_COLORS["High"]),
    ("Signal A text model", f"{card['text_model'].get('unseen_template_auc', card['text_model']['test_auc']):.3f}",
     f"AUC on <b>unseen ticket templates</b> · {ui.esc(card['text_model'].get('algorithm', ''))}", "#8B5CF6"),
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
with c2, st.container(border=True):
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
    ltd = pd.DataFrame(lt)
    line = alt.Chart(ltd).mark_line(color=ui.TIER_COLORS["High"], strokeWidth=2.6,
                                    point=alt.OverlayMarkDef(size=90, filled=True)).encode(
        x=alt.X("days_ahead:Q", title="Days before the ticket", scale=alt.Scale(domain=[0, max(C.LEAD_TIME_GAPS) + 1])),
        y=alt.Y("auc:Q", title="ROC-AUC", scale=alt.Scale(domain=[0.5, 0.85])),
        tooltip=["days_ahead", alt.Tooltip("auc:Q", format=".3f"), alt.Tooltip("p_at_25:Q", format=".0%")])
    lbl = line.mark_text(dy=-14, fontWeight=700, color=ui.INK).encode(text=alt.Text("auc:Q", format=".3f"))
    chance = alt.Chart(pd.DataFrame({"y": [0.7]})).mark_rule(color="#94A3B8", strokeDash=[4, 4]).encode(y="y:Q")
    ui.show(alt.layer(chance, line, lbl), 280)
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

c7, c8 = st.columns([1, 1.2], gap="medium")
with c7, st.container(border=True):
    ui.section("Risk tiers", "Cut-offs set on training-week out-of-fold scores, then applied to the unseen week.")
    tiers = pd.DataFrame([{"Tier": k, "Score ≥": v["threshold"], "Target": v["target_precision"],
                           "Train-week precision": v["validated_precision"],
                           "Unseen-week precision": v.get("test_precision"), "Flagged": v.get("test_flagged")}
                          for k, v in t["tiers"].items()])
    st.dataframe(tiers, hide_index=True, use_container_width=True, column_config={
        "Score ≥": st.column_config.NumberColumn(format="%.3f"),
        "Target": st.column_config.NumberColumn(format="%.2f"),
        "Train-week precision": st.column_config.NumberColumn(format="%.2f"),
        "Unseen-week precision": st.column_config.NumberColumn(format="%.2f")})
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
