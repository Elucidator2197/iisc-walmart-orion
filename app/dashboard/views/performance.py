"""Model performance: the leaderboard of any contest (mean of its metric over the folds), the winner and the fold scores."""

import pandas as pd
import streamlit as st

import common as ui

ui.page_header("Govern", "Model performance", "Pick a contest. Numbers come from stored rows; dev and smoke scales are labelled and never reported.")
contest = st.selectbox("Contest", ui.run_order(), index=ui.run_order().index("predictor") if "predictor" in ui.run_order() else 0)
t, scale = ui.contest_table(contest)
if t.empty:
    ui.not_computed(f"{contest} has no ok rows")
else:
    st.caption(f"scale {scale}" + (" (not for the thesis)" if scale != "full" else ""))
    st.dataframe(t.head(60), use_container_width=True, hide_index=True)
    w = ui.winner(contest)
    if w and "numbers" in w:
        ui.section("Winner", f"{w['setting']['candidate']} - rule: {w.get('rule')}")
        st.dataframe(pd.DataFrame([w["numbers"]["fold_scores"]]), use_container_width=True, hide_index=True)
