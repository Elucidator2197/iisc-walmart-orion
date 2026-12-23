"""Command Center: what has been computed, which variant is served, and the winners (reads results/ only)."""

import pandas as pd
import streamlit as st

import common as ui

ov = ui.overview()
variant = ui.served_variant()
ui.page_header("Command Center", "Orion Early Warning: status of the run",
               "Every contest of the run order with its winner (or 'not computed yet'). Smoke results are shown only when nothing larger exists and are labelled.",
               [ui.live_chip(f"served variant: {variant}")])

if ov.empty or not ui.results_ready():
    ui.not_computed("no contest has a winner yet (run `make smoke` or `make run`)")
done = ov[ov["winner_scale"].notna()] if not ov.empty else ov
ui.kpi_row([("Contests with a winner", f"{len(done)} of {len(ov)}", "", ui.BLUE), ("Rows stored", f"{int(ov['rows'].sum()):,}" if len(ov) else "0", "", ui.SLATE),
            ("Failed jobs", f"{int(ov['failed'].sum())}" if len(ov) else "0", "", "#DC2626"), ("Skipped jobs", f"{int(ov['skipped'].sum())}" if len(ov) else "0", "", "#D97706")])
ui.section("Contests", "winner scale: full is a thesis number; dev and smoke are never reported")
if len(ov):
    show = ov.assign(winner=[str(w)[:90] if w else "not computed yet" for w in ov["winner"]]).drop(columns=["winner"]).assign(
        winner=[str((w or {}).get("candidate", "")) if isinstance(w, dict) else "not computed yet" for w in ov["winner"]])
    show["winner_scale"] = show["winner_scale"].fillna("-")
    st.dataframe(show, use_container_width=True, hide_index=True)
prog = ui.json_file(str(ui.paths.get_progress_path()))
if prog:
    ui.section("Last run", "from results/_progress.json")
    st.dataframe(pd.DataFrame([{"contest": k, **{f: v.get(f) for f in ("state", "mode", "seconds", "updated")}} for k, v in prog.items()]), use_container_width=True, hide_index=True)
