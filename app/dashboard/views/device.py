"""Device 360: one PC (salted key): its score and rank in every validation week of the served variant."""

import pandas as pd
import streamlit as st

import common as ui

variant = ui.served_variant()
ui.page_header("Monitor", "Device 360", "One PC by its salted key. Host names and serial numbers are never shown.")
p = ui.predictions(ui.PL.version.contest_of(variant))
if p.empty:
    ui.not_computed(f"no predictions of the served variant ({variant}) yet")
else:
    default = ui.alerts().head(1)["pc_key"].tolist()
    key = st.text_input("PC key (pc_ + 12 hex characters)", value=default[0] if default else "")
    d = p[p["pc_key"] == key]
    if key and d.empty:
        st.warning("Unknown device.")
    elif len(d):
        rows = []
        for fold, g in p.groupby("fold"):
            r = g.sort_values("score", ascending=False).reset_index(drop=True)
            hit = r.index[r["pc_key"] == key]
            if len(hit):
                rows.append({"fold": fold, "rank": int(hit[0]) + 1, "of": len(r), "score": round(float(r.loc[hit[0], "score"]), 4), "ref_day": r.loc[hit[0], "ref_day"]})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    ui.section("Reasons")
    ui.not_computed("reasons need the frozen model (models/); they are written at the freeze")
