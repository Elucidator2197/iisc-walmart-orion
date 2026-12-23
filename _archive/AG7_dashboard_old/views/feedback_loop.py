import subprocess
import sys

import altair as alt
import streamlit as st

import common as ui
from orion_ew.common import config as C
from orion_ew.serving import feedback as FB

ui.require_data()
fb = FB.load()
card = ui.model_card()

ui.page_header("Govern", "Feedback & Learning",
               "Engineer verdicts close the loop. New confirmed issues become training positives; false alarms "
               "are tracked as field precision. The next run retrains the model and re-mines Knowledge Graph "
               "patterns.",
               [f"{len(fb):,} verdicts logged", f"{card['data']['feedback_rows']} already in training"])

learnable = fb[fb["verdict"].isin(FB.LEARNABLE)] if len(fb) else fb
confirmed = int((fb["verdict"] == "Confirmed issue").sum()) if len(fb) else 0
false_alarm = int((fb["verdict"] == "False alarm").sum()) if len(fb) else 0
rate = confirmed / (confirmed + false_alarm) if confirmed + false_alarm else None
pending = learnable["host"].nunique() - card["data"]["feedback_rows"] if len(learnable) else 0

ui.kpi_row([
    ("Verdicts logged", f"{len(fb):,}", "from Device 360", ui.BLUE),
    ("Confirmed issues", f"{confirmed:,}", "become positive labels", ui.TIER_COLORS["Normal"]),
    ("False alarms", f"{false_alarm:,}", "tracked, not trained on", ui.TIER_COLORS["Critical"]),
    ("Field precision", ui.pct(rate), "confirmed ÷ (confirmed + false alarm)", "#14B8A6"),
    ("Pending for retrain", f"{max(pending, 0):,}", "devices not yet in the model", ui.TIER_COLORS["High"]),
])
st.write("")

left, right = st.columns([1.5, 1], gap="medium")
with left, st.container(border=True):
    ui.section("Verdicts by risk tier", "Are higher tiers confirmed more often? This is the live precision check.")
    if len(fb):
        mix = fb.groupby(["tier", "verdict"]).size().reset_index(name="n")
        ui.show(alt.Chart(mix).mark_bar(cornerRadiusEnd=4, height=24).encode(
            y=alt.Y("tier:N", sort=C.TIER_ORDER, title=None), x=alt.X("n:Q", title="Verdicts", stack="normalize",
                                                                       axis=alt.Axis(format="%")),
            color=alt.Color("verdict:N", title=None, scale=alt.Scale(
                domain=FB.VERDICTS, range=[ui.TIER_COLORS["Normal"], ui.TIER_COLORS["Critical"], "#64748B",
                                           ui.TIER_COLORS["Elevated"]])),
            tooltip=["tier", "verdict", "n"]), 230)
    else:
        st.markdown('<span class="muted">No feedback yet. Open a device in Device 360 and record a verdict.</span>',
                    unsafe_allow_html=True)
with right, st.container(border=True):
    ui.section("Apply feedback", "Rebuild training data, retrain, re-mine the graph and re-score the fleet.")
    st.markdown('<div class="muted" style="margin-bottom:.8rem">Runs <code>run_pipeline.py --from features</code>. '
                'Raw data is not re-ingested.</div>', unsafe_allow_html=True)
    if st.button("Retrain with feedback", type="primary", icon=":material/model_training:",
                 use_container_width=True, disabled=not len(learnable)):
        with st.status("Retraining...", expanded=True) as status:
            proc = subprocess.run([sys.executable, str(ui.ROOT / "run_pipeline.py"), "--from", "features"],
                                  cwd=str(ui.ROOT), capture_output=True, text=True)
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip() and "Warning" not in ln]
            st.code("\n".join(lines[-18:]) or proc.stderr[-2000:], language=None)
            if proc.returncode == 0:
                status.update(label="Model, graph and alerts updated", state="complete")
                ui.clear_caches()
            else:
                status.update(label="Retraining failed", state="error")
    st.markdown('<div class="callout" style="margin-top:.8rem"><b>Confirmed issue</b> on a device with no ticket '
                'becomes a training positive (the latest verdict per device wins). <b>False alarm</b> is counted in '
                'field precision but not trained on: adding the riskiest-looking devices as negatives would bias '
                'the random healthy sample the model is calibrated on.</div>', unsafe_allow_html=True)

with st.container(border=True):
    ui.section("Feedback log", "Most recent first.")
    if len(fb):
        st.dataframe(fb.sort_values("ts", ascending=False)[["ts", "host", "verdict", "tier", "risk", "likely_issue",
                                                             "pattern", "note", "user"]],
                     hide_index=True, use_container_width=True, column_config={
                         "ts": st.column_config.DatetimeColumn("When", format="MMM DD, HH:mm"),
                         "host": "Device", "risk": st.column_config.NumberColumn("Risk", format="%.2f"),
                         "likely_issue": "Predicted issue", "pattern": st.column_config.TextColumn("Pattern",
                                                                                                   width="large"),
                         "note": st.column_config.TextColumn("Note", width="large")})
    else:
        st.markdown('<span class="muted">Empty.</span>', unsafe_allow_html=True)
