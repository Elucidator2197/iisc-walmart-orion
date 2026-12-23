"""Duplicate groups: the groups of the duplicates contest winner (ticket keys only)."""

import pandas as pd
import streamlit as st

import common as ui

ui.page_header("Investigate", "Duplicate groups", "Tickets that the duplicate-group method puts together (leader clustering, parent and problem links as truth).")
p = ui.predictions("duplicates")
if p.empty or "group" not in p.columns:
    ui.not_computed("no duplicate-group predictions yet")
else:
    sizes = p.groupby(["fold", "group"]).size().rename("tickets").reset_index()
    big = sizes[sizes["tickets"] > 1].sort_values("tickets", ascending=False)
    ui.kpi_row([("Tickets", f"{len(p):,}", "", ui.BLUE), ("In groups of 2 or more", f"{int(big['tickets'].sum()):,}", "", ui.SLATE), ("Groups", f"{len(big):,}", "", "#7C3AED")])
    st.dataframe(big.head(100), use_container_width=True, hide_index=True)
