from collections import Counter

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import common as ui
from orion_ew.common import config as C

ui.require_data()
pat, edges = ui.patterns(), ui.kg_edges()
g = ui.knowledge_graph()

node_types = Counter(d["type"] for _, d in g.nodes(data=True))
rel_types = Counter(d["rel"] for _, _, d in g.edges(data=True))
if C.KG_REPLICATION.exists():   # P5: lift > 1 on the selection weeks AND on the unseen week (>= 30 devices there)
    rep = pd.read_csv(C.KG_REPLICATION)
    held = set(rep.loc[(rep["test_support"] >= 30) & (rep["dev_lift"] > 1) & (rep["test_lift"] > 1), "pattern"])
    pat = pat.assign(replicated=pat["pattern"].isin(held))
else:
    pat = pat.assign(replicated=True)
strong = pat[pat["replicated"] & (pat["lift_hw"] > 1)]

ui.page_header("Investigate", "Knowledge Graph",
               "Device ↔ incident ↔ symptom ↔ issue type ↔ resolution. Mined into reusable rules: "
               "\"when these symptoms appear, this kind of incident follows, and it is usually fixed this way.\"",
               [f"{g.number_of_nodes():,} nodes", f"{g.number_of_edges():,} edges"])

ui.kpi_row([
    ("Devices", f"{node_types.get('device', 0):,}", f"{node_types.get('hwmodel', 0):,} hardware models", ui.BLUE),
    ("Incidents linked", f"{node_types.get('incident', 0):,}",
     f"{rel_types.get('PRECEDED_BY', 0):,} symptom links", "#0EA5E9"),
    ("Symptom patterns", f"{len(pat):,}", f"support ≥ {C.MIN_PATTERN_SUPPORT} devices", "#14B8A6"),
    ("Replicating patterns", f"{len(strong):,}", "lift > 1 held on an unseen week", ui.TIER_COLORS["High"]),
    ("Top pattern lift", f"{pat['lift_hw'].max():.1f}×", ui.esc(pat.iloc[0]["pattern"])[:48], "#8B5CF6"),
])
st.write("")

t_pat, t_flow, t_heat, t_schema = st.tabs(["Pattern explorer", "Symptom → Issue → Fix map",
                                           "Symptom × issue heatmap", "Graph schema"])

with t_pat:
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4, gap="small")
        min_sup = c1.slider("Min support (devices)", C.MIN_PATTERN_SUPPORT, int(min(500, pat["support"].max())),
                            C.MIN_PATTERN_SUPPORT)
        min_lift = c2.slider("Min lift", 0.0, float(np.ceil(pat["lift_hw"].max())), 1.0, 0.1, format="%.1f×")
        size = c3.selectbox("Pattern size", ["All", "Single symptom", "Symptom pair"])
        issue = c4.selectbox("Likely issue", ["All"] + sorted(pat["likely_issue"].unique()))
        only_held = st.toggle("Only patterns that held on an unseen week", value=True,
                              help="Mined patterns are weak (max lift ~1.6) and many do not repeat on a new week. "
                                   "Alerts only use the ones that held; treat them as context, not evidence.")
    f = pat[(pat["support"] >= min_sup) & (pat["lift_hw"] >= min_lift)]
    if only_held:
        f = f[f["replicated"]]
    if size != "All":
        f = f[f["size"] == (1 if size == "Single symptom" else 2)]
    if issue != "All":
        f = f[f["likely_issue"] == issue]

    with st.container(border=True):
        ui.section("Pattern landscape", "Each bubble is a mined pattern. Up = stronger signal, right = seen more "
                                        "often, size = device-health tickets that followed.")
        bubble = alt.Chart(f).mark_circle(opacity=0.8, stroke="white", strokeWidth=0.8).encode(
            x=alt.X("support:Q", title="Devices showing the pattern (log)", scale=alt.Scale(type="log")),
            y=alt.Y("lift_hw:Q", title="Lift vs. baseline device-health ticket rate"),
            size=alt.Size("tickets_hw:Q", title="Tickets followed", scale=alt.Scale(range=[30, 900])),
            color=alt.Color("likely_issue:N", title=None, scale=alt.Scale(range=ui.PALETTE)),
            tooltip=["pattern", "support", "tickets_hw", alt.Tooltip("rate_hw:Q", format=".1%"),
                     alt.Tooltip("lift_hw:Q", format=".2f"), "likely_issue", "likely_fix"])
        base = alt.Chart(pd.DataFrame({"y": [1.0]})).mark_rule(color="#94A3B8", strokeDash=[4, 4]).encode(y="y:Q")
        ui.show(alt.layer(base, bubble), 380)

    with st.container(border=True):
        ui.section(f"Patterns · {len(f):,}", "Ranked by lift. 'Examples' are past incidents that followed the pattern.")
        st.dataframe(
            f[["pattern", "support", "tickets_hw", "rate_hw", "lift_hw", "likely_issue", "issue_share",
               "likely_fix", "fix_share", "examples"]].assign(rate_hw=lambda d: d["rate_hw"] * 100,
                                                              issue_share=lambda d: d["issue_share"] * 100,
                                                              fix_share=lambda d: d["fix_share"] * 100),
            hide_index=True, use_container_width=True, height=440, column_config={
                "pattern": st.column_config.TextColumn("Pattern", width="large"),
                "support": st.column_config.NumberColumn("Devices", format="%d"),
                "tickets_hw": st.column_config.NumberColumn("Tickets followed", format="%d"),
                "rate_hw": st.column_config.ProgressColumn("Ticket rate", min_value=0, max_value=30, format="%.1f%%"),
                "lift_hw": st.column_config.NumberColumn("Lift", format="%.2f×"),
                "likely_issue": "Likely issue",
                "issue_share": st.column_config.NumberColumn("Issue share", format="%.0f%%"),
                "likely_fix": "Usual fix",
                "fix_share": st.column_config.NumberColumn("Fix share", format="%.0f%%"),
                "examples": st.column_config.TextColumn("Examples", width="medium")})

with t_flow:
    with st.container(border=True):
        ui.section("How symptoms flow into incidents and fixes",
                   "Device-health tickets only. Line width = number of tickets on that path.")
        n_sym = st.slider("Symptoms shown", 5, 20, 10)
        se = edges[edges["source_type"] == "symptom"]
        ir = edges[(edges["source_type"] == "issue") & (edges["target"] != "Unresolved / other")]
        top_sym = se.groupby("source")["weight"].sum().nlargest(n_sym).index
        se = se[se["source"].isin(top_sym)]
        issues = se.groupby("target")["weight"].sum().sort_values(ascending=False).index
        ir = ir[ir["source"].isin(issues)]
        fixes = ir.groupby("target")["weight"].sum().nlargest(8).index
        ir = ir[ir["target"].isin(fixes)]

        def column(names, x):
            n = len(names)
            return {name: (x, 1 - (i + 0.5) / n) for i, name in enumerate(names)}

        pos = {}
        pos.update({("symptom", k): v for k, v in column(list(top_sym), 0).items()})
        pos.update({("issue", k): v for k, v in column(list(issues), 1).items()})
        pos.update({("resolution", k): v for k, v in column(list(fixes), 2).items()})
        lines = []
        for i, e in enumerate(pd.concat([se, ir]).itertuples(index=False)):
            s = pos.get((e.source_type, e.source))
            t = pos.get(("resolution" if e.target_type == "resolution" else "issue", e.target))
            if s and t:
                stage = "Symptom → Issue" if e.source_type == "symptom" else "Issue → Fix"
                for end, (x, y) in enumerate((s, t)):
                    lines.append({"edge": i, "end": end, "x": x, "y": y, "weight": e.weight, "stage": stage,
                                  "path": f"{e.source} → {e.target}"})
        lines = pd.DataFrame(lines)
        nodes = pd.DataFrame([{"x": x, "y": y, "name": k[1], "kind": k[0]} for k, (x, y) in pos.items()])
        weight_of = pd.concat([se.groupby("source")["weight"].sum(), se.groupby("target")["weight"].sum(),
                               ir.groupby("target")["weight"].sum()])
        nodes["weight"] = nodes["name"].map(weight_of.groupby(level=0).max()).fillna(1)

        ax = alt.Axis(labels=False, ticks=False, grid=False, domain=False, title=None)
        xs = alt.Scale(domain=[-0.85, 2.85])
        ys = alt.Scale(domain=[0, 1.07])
        link = alt.Chart(lines).mark_line(opacity=0.32, strokeCap="round").encode(
            x=alt.X("x:Q", axis=ax, scale=xs), y=alt.Y("y:Q", axis=ax, scale=ys),
            detail="edge:N", order="end:Q",
            strokeWidth=alt.StrokeWidth("weight:Q", legend=None, scale=alt.Scale(range=[0.8, 16])),
            color=alt.Color("stage:N", title=None, scale=alt.Scale(domain=["Symptom → Issue", "Issue → Fix"],
                                                                   range=[ui.BLUE, "#14B8A6"])),
            tooltip=["path", "weight"])
        kind_scale = alt.Scale(domain=["symptom", "issue", "resolution"], range=[ui.BLUE, "#8B5CF6", "#14B8A6"])
        dots = alt.Chart(nodes).mark_circle(opacity=1, stroke="white", strokeWidth=1.5).encode(
            x=alt.X("x:Q", axis=ax, scale=xs), y=alt.Y("y:Q", axis=ax, scale=ys),
            size=alt.Size("weight:Q", legend=None, scale=alt.Scale(range=[60, 700])),
            color=alt.Color("kind:N", scale=kind_scale, legend=None), tooltip=["kind", "name", "weight"])

        def labels(kind, align, dx, dy=0):
            return alt.Chart(nodes[nodes["kind"] == kind]).mark_text(
                align=align, dx=dx, dy=dy, fontSize=11.5, fontWeight=600, color=ui.INK).encode(
                x=alt.X("x:Q", axis=ax, scale=xs), y=alt.Y("y:Q", axis=ax, scale=ys), text="name:N")

        heads = alt.Chart(pd.DataFrame({"x": [0, 1, 2], "y": [1.04, 1.04, 1.04],
                                        "t": ["SYMPTOMS", "ISSUE TYPES", "USUAL FIXES"]})).mark_text(
            fontSize=10.5, fontWeight=800, color=ui.SLATE).encode(
            x=alt.X("x:Q", axis=ax, scale=xs), y=alt.Y("y:Q", axis=ax, scale=ys), text="t:N")
        ui.show(alt.layer(link, dots, labels("symptom", "right", -14), labels("issue", "center", 0, -18),
                          labels("resolution", "left", 14), heads).resolve_scale(color="independent"), 560)

with t_heat:
    with st.container(border=True):
        ui.section("Which symptoms precede which incident types",
                   "Share of each issue type's device-health tickets that showed the symptom beforehand.")
        se = edges[edges["source_type"] == "symptom"].copy()
        per_issue = se.groupby("target")["weight"].transform("sum")
        se["share"] = se["weight"] / per_issue
        keep = se.groupby("source")["weight"].sum().nlargest(16).index
        se = se[se["source"].isin(keep)]
        ui.show(alt.Chart(se).mark_rect(cornerRadius=3, stroke="white", strokeWidth=1.5).encode(
            x=alt.X("target:N", title=None, axis=alt.Axis(labelAngle=-20, labelLimit=180)),
            y=alt.Y("source:N", title=None, sort=list(keep)),
            color=alt.Color("share:Q", title="Share", scale=alt.Scale(scheme="blues"),
                            legend=alt.Legend(format="%")),
            tooltip=["source", "target", "weight", alt.Tooltip("share:Q", format=".1%")]), 520)

with t_schema:
    c1, c2 = st.columns([1, 1.2], gap="medium")
    with c1, st.container(border=True):
        ui.section("Node types", "What the graph stores.")
        desc = {"device": "A monitored endpoint", "incident": "A SNOW ticket on a monitored device",
                "symptom": "A named telemetry state (level or trend)", "issue": "Ticket issue type",
                "resolution": "How the ticket was fixed", "hwmodel": "Hardware model"}
        st.dataframe(pd.DataFrame([{"Node type": k, "Count": v, "Meaning": desc.get(k, "")}
                                   for k, v in node_types.most_common()]),
                     hide_index=True, use_container_width=True)
    with c2, st.container(border=True):
        ui.section("Relationships", "How nodes connect.")
        rdesc = {"HAD": "device → incident", "IS_TYPE": "incident → issue type",
                 "RESOLVED_BY": "incident → resolution", "PRECEDED_BY": "incident → symptoms seen before it",
                 "IS_MODEL": "device → hardware model", "INDICATES": "symptom → issue type (with lift)"}
        st.dataframe(pd.DataFrame([{"Relationship": k, "Edges": v, "Path": rdesc.get(k, "")}
                                   for k, v in rel_types.most_common()]),
                     hide_index=True, use_container_width=True)
    ui.callout("<b>How the graph is used.</b> Every alert is matched to the strongest pattern among its active "
               "symptoms (single symptoms and pairs) to explain <i>why</i> and suggest the <i>usual fix</i>. "
               "Device 360 also walks the graph to find past incidents whose pre-incident symptoms best match "
               "the device. Engineer feedback rows join the mined data on the next run, so patterns adapt.")
