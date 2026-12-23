"""Early-warning alerts: the weekly list of the served variant, from the predictions saved by its contest."""

import altair as alt
import pandas as pd
import streamlit as st

import common as ui

variant = ui.served_variant()
ui.page_header("Monitor", "Early-warning alerts", f"The weekly list of variant {variant}: High = the top of the list, Elevated = the next ones (tiers from the contest's thresholds).")
p = ui.predictions(ui.PL.version.contest_of(variant))
if p.empty:
    ui.not_computed(f"no predictions of the served variant ({variant}) yet")
else:
    folds = sorted(p["fold"].unique())
    fold = st.selectbox("Validation week", folds, index=len(folds) - 1)
    a = ui.alerts(fold)
    st.caption(f"scale of these results: {a['scale'].iloc[0] if len(a) else '-'}; {len(a)} PCs on the list")
    tiers = st.multiselect("Tiers", ui.TIER_ORDER, default=["High", "Elevated"])
    view = a[a["tier"].isin(tiers)]
    st.dataframe(view[["rank", "pc_key", "ref_day", "score", "tier"]], use_container_width=True, hide_index=True)
    if len(view):
        st.altair_chart(alt.Chart(view).mark_bar().encode(x=alt.X("rank:O", title="rank"), y=alt.Y("score:Q"), color=alt.Color("tier:N", scale=ui.tier_scale())), use_container_width=True)
