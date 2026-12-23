"""Knowledge graph: fix suggestion against always the most common fix (with the number of tickets), blast-radius results, patterns."""

import pandas as pd
import streamlit as st

import common as ui

ui.page_header("Investigate", "Knowledge graph", "Likely fix from the graph and the blast radius of shared factors. Few tickets have a known fix: read every accuracy with its n.")
w = ui.winner("kg")
if not w:
    ui.not_computed("the knowledge-graph contest has no winner yet")
else:
    st.caption(f"scale {w['_scale']}")
    n = w.get("n_tickets_per_setting")
    if n:
        st.warning(f"These accuracies rest on {n} validation tickets with a known fix in all folds. A method counts as better than the reference only with McNemar p < 0.05; "
                   f"{'none did' if w.get('no_method_beats_reference') else 'see the table'}.")
    s = pd.DataFrame(w.get("settings", []))
    if len(s):
        st.dataframe(s[[c for c in ("candidate", "mean_metric", "top1_pooled", "top3_pooled", "n_tickets", "mcnemar_p", "beats_reference") if c in s.columns]].head(25),
                     use_container_width=True, hide_index=True)
base = ui.paths.get_kg_dir(w["_scale"] if w else "full")
ui.section("Blast radius", "ROC-AUC of the riskiest flagged factor on the validation week")
a = ui.table_file(str(base / "blast_aucs.csv"))
ui.not_computed("blast_aucs.csv") if a.empty else st.dataframe(a, use_container_width=True, hide_index=True)
ui.section("Patterns")
pt = ui.table_file(str(base / "patterns.parquet"))
if pt.empty:
    ui.not_computed("patterns.parquet")
else:
    st.dataframe(pt.sort_values("lift", ascending=False).head(50)[["fold", "percentile", "pattern", "support", "cases", "lift", "wilson", "usual_issue", "usual_fix"]],
                 use_container_width=True, hide_index=True)
