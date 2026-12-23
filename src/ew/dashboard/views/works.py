"""Page 4, HOW WELL IT WORKS: tab RESULTS (headline numbers, direct against mixed, model against the best simple rule, per issue) and tab MODEL LAB (every run of the registry)."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import streamlit as st

from ew.dashboard import data as D
from ew.dashboard import settings as S
from ew.dashboard import ui

MEASURES = [("top3_tickets", "Top-3 tickets", 0), ("top3_hours", "Top-3 hours", 0), ("top1_tickets", "Top-1 tickets", 0), ("top1_hours", "Top-1 hours", 0),
            ("alerts_1pct_tickets", "Caught at 1%", 0), ("alerts_1pct_hours", "Hours at 1%", 0), ("alerts_5pct_tickets", "Caught at 5%", 0), ("alerts_5pct_hours", "Hours at 5%", 0),
            ("median_days_warning_1pct", "Median days of warning (1%)", 1), ("roc_auc_mean", "ROC-AUC (mean)", 3), ("average_precision_mean", "Average precision (mean)", 4),
            ("brier_mean", "Brier score", 6), ("right_fix_top3", "Right fix in top 3", 0), ("right_fix_top1", "Right fix first", 0), ("fit_seconds", "Fit seconds", 0), ("n_inputs", "Inputs", 0)]
PARTS = ["classifier", "detector", "kg", "explainer", "tier_policy"]


# ------------------------------------------------------------------------------------------------------------------------- RESULTS
def na(msg: str = "") -> str:
    return f'<span class="na">{ui.NA}</span>' + (f' <span class="muted">({msg})</span>' if msg else "")


def headline() -> None:
    nm = D.rep("explain_v1/part1_naming_vs_rules.csv")
    ref = D.rep("tiers_v1/part1_reference.csv")
    e2e = D.rep("kg_v2/b_end_to_end.csv")
    ctx = D.json_file("reports/direct_daily_v1/context.json")
    items = []
    t3 = nm[(nm.architecture == "direct") & (nm.issue == "TOTAL") & (nm.named_in_top == 3)] if not nm.empty else pd.DataFrame()
    t1 = nm[(nm.architecture == "direct") & (nm.issue == "TOTAL") & (nm.named_in_top == 1)] if not nm.empty else pd.DataFrame()
    if len(t3):
        r, r1 = t3.iloc[0], t1.iloc[0]
        items.append(ui.tile("Right issue in the top 3", ui.pct(r.model_share), f'{r.model_tickets:,.0f} of {r.scorable_tickets:,.0f} tickets ({ui.pct(r.model_tickets_lo / r.scorable_tickets)}-{ui.pct(r.model_tickets_hi / r.scorable_tickets)}); first place: {ui.pct(r1.model_share)}'))
    else:
        items.append(ui.tile("Right issue in the top 3", na(), "reports/explain_v1/part1_naming_vs_rules.csv"))
    u7h = ctx.get("u7_hours")
    for pct_, lab in ((1, "1%"), (5, "5%")):
        x = ref[(ref.architecture == "direct") & (ref.setup == f"fleet list {pct_}%")] if not ref.empty else pd.DataFrame()
        if len(x) and ctx.get("u7"):
            r = x.iloc[0]
            items.append(ui.tile(f"Caught at {lab} of PCs", ui.pct(r.tickets_caught / ctx["u7"]), f'{r.tickets_caught:,.0f} of {ctx["u7"]:,} tickets · {r.hours_caught:,.0f} of {u7h:,.0f} h ({ui.pct(r.hours_caught / u7h)}) · {r.median_days_of_warning:.0f} days ahead'))
        else:
            items.append(ui.tile(f"Caught at {lab} of PCs", na(), "reports/tiers_v1/part1_reference.csv"))
    for tg, lab in (("fixtype", "Right fix type first try"), ("team", "Right team first try")):
        x = e2e[(e2e.architecture == "direct") & (e2e.target == tg) & (e2e.method == "B3")] if not e2e.empty else pd.DataFrame()
        if len(x):
            r = x.iloc[0]
            items.append(ui.tile(lab, ui.pct(r.right1_top3_tickets / r.scorable_tickets_with_a_known_label), f'{r.right1_top3_tickets:,.0f} of {r.scorable_tickets_with_a_known_label:,.0f} named tickets with a known label (method B3); in the top 3: {ui.pct(r.right3_top3_tickets / r.scorable_tickets_with_a_known_label)}'))
        else:
            items.append(ui.tile(lab, na(), "reports/kg_v2/b_end_to_end.csv"))
    st.markdown(ui.tiles(items), unsafe_allow_html=True)
    st.markdown('<div class="note">Slow carries the headline: 637 of the 1,359 tickets are Slow and every simple rule names 99% of them. Look at the table "model against the best simple rule outside Slow" below for what the model adds. Validation weeks W32-W36 only; the model setting was chosen on these weeks, so these numbers are not independent of that choice (the test weeks stay unread).</div>', unsafe_allow_html=True)


def direct_vs_mixed() -> None:
    x = D.runs()
    names = [("direct_v1_A3r", "direct · A3r (readings + profile)"), ("direct_v1_A4", "direct · A4 (+ ticket history)"),
             ("mixed_v2_F1", "mixed v2 · F1"), ("mixed_v2_F2", "mixed v2 · F2"), ("mixed_v2_F3", "mixed v2 · F3")]
    rows = []
    for exp, lab in names:
        y = x[(x["experiment"] == exp) & (x["kind"] == "experiment")] if not x.empty else pd.DataFrame()
        if y.empty:
            rows.append([ui.esc(lab)] + [f'<span class="na">{ui.NA}</span>'] * 7)
            continue
        r = y.sort_values("date").iloc[-1]
        f = lambda v, d=0: f'<span class="num">{v:,.{d}f}</span>' if pd.notna(v) else f'<span class="na">{ui.NA}</span>'
        rows.append([ui.esc(lab), f(r.top3_tickets), f(r.top1_tickets), f'{f(r.alerts_1pct_tickets)} <span class="muted num">/ {r.alerts_1pct_hours:,.0f} h</span>' if pd.notna(r.alerts_1pct_hours) else f(r.alerts_1pct_tickets),
                     f'{f(r.alerts_5pct_tickets)} <span class="muted num">/ {r.alerts_5pct_hours:,.0f} h</span>' if pd.notna(r.alerts_5pct_hours) else f(r.alerts_5pct_tickets), f(r.median_days_warning_1pct, 1), f(r.roc_auc_mean, 3), f(r.average_precision_mean, 4)])
    st.markdown(ui.card("Direct against mixed", ui.table(["Run", "Top-3 tickets", "Top-1 tickets", "Caught at 1% / hours", "Caught at 5% / hours", "Days ahead (1%)", "ROC-AUC", "Avg precision"], rows, right=(1, 2, 3, 4, 5, 6, 7)),
                        "Registered frame runs on the 1,359 scorable validation tickets (top-3 / top-1 counts) and the 5-Saturday alert lists (the registry values; the fleet-list tiles above are the weekly scores of the whole fleet). Direct = one classifier per issue on the inputs; mixed = detectors then a fusion classifier."), unsafe_allow_html=True)


def vs_rules() -> None:
    nm = D.rep("explain_v1/part1_naming_vs_rules.csv")
    if nm.empty:
        st.markdown(f'<div class="card">{na("reports/explain_v1/part1_naming_vs_rules.csv")}</div>', unsafe_allow_html=True)
        return
    rows = []
    for arch in ("direct", "mixed"):
        for top in (3, 1):
            y = nm[(nm.architecture == arch) & (nm.named_in_top == top) & (nm.issue != "TOTAL") & (~nm.issue.str.startswith("Slow"))]
            if y.empty:
                continue
            n, m = y["scorable_tickets"].sum(), y["model_tickets"].sum()
            ra, rb, rc = y["rule_a_tickets"].sum(), y["rule_b_tickets"].sum(), y["rule_c_tickets"].sum()
            best = max(ra, rb, rc)
            win = m > best
            rows.append([f'{arch} · top {top}', f'<span class="num">{n:,.0f}</span>', f'<b class="num">{m:,.0f}</b> <span class="muted num">({m / n:.1%})</span>', f'<span class="num">{ra:,.0f}</span> <span class="muted num">({ra / n:.1%})</span>',
                         f'<span class="num">{rb:,.0f}</span> <span class="muted num">({rb / n:.1%})</span>', f'<span class="num">{rc:,.0f}</span> <span class="muted num">({rc / n:.1%})</span>',
                         f'<span class="num">{m - best:+,.0f}</span> ' + ('<span class="pill">model ahead</span>' if win else '<span class="pill flag">not ahead</span>')])
    st.markdown(ui.card("Model against the best simple rule, outside Slow", ui.table(["Run", "Tickets outside Slow", "Model names", "Rule a: 3 most common", "Rule b: own last 3", "Rule c: 3 at random (expected)", "Model minus best rule"], rows, right=(1, 2, 3, 4, 5, 6)),
                        "Tickets named correctly (the ticket's first issue is in the model's top 3 / first place). Rule a = the 3 issues most common in training for every PC; rule b = the PC's own last 3 issues; rule c = 3 of 8 at random."), unsafe_allow_html=True)


def per_issue() -> None:
    s = D.rep("explain_v1/part1_summary_by_hours_per_ticket.csv")
    if s.empty:
        st.markdown(f'<div class="card">{na("reports/explain_v1/part1_summary_by_hours_per_ticket.csv")}</div>', unsafe_allow_html=True)
        return
    s = s[s.architecture == "direct"]
    order = {n: i for i, n in enumerate(S.ISSUES)}
    s = s.assign(o=s["issue"].map(order)).sort_values("o")
    rows = []
    for r in s.itertuples():
        verdict = {"adds": '<span class="pill">adds</span>', "worse": '<span class="pill flag">worse than a rule</span>'}.get(str(r.top3_verdict), f'<span class="pill grey">{ui.esc(r.top3_verdict)}</span>')
        i = order[r.issue]
        rows.append([ui.chip(i, S.SHORT), f'<span class="num">{r.scorable_tickets:,.0f}</span>', f'<span class="num">{r.mean_hours_per_ticket:,.0f}</span>',
                     f'<span class="num">{r.model_top3_share:.0%}</span> <span class="muted num">vs {r.best_rule_top3_share:.0%}</span>', f'<span class="num">{r.top3_minus_best_rule:+.1f}</span> <span class="muted num">({r.top3_minus_best_rule_lo:+.1f} to {r.top3_minus_best_rule_hi:+.1f})</span>', verdict,
                     f'<span class="num">{r.model_top1_share:.0%}</span>', f'<span class="num">{r.roc_auc:.3f}</span> <span class="muted num">({r.roc_auc_lo:.3f}-{r.roc_auc_hi:.3f})</span>', f'<span class="num">{r.watchlist_1pct_lift:.1f}×</span> <span class="muted num">({ui.pct(r.watchlist_1pct_share_of_tickets)} of tickets)</span>'])
    st.markdown(ui.card("Per issue", ui.table(["Issue", "Tickets", "Mean hours / ticket", "Top 3: model vs best rule", "Tickets gained (95%)", "Verdict", "First place", "ROC-AUC", "Watch list 1%: lift"], rows, right=(1, 2)),
                        "Direct A4, validation W32-W36. Mean hours per ticket is resolved minus opened. A rule that names Slow, Driver and Wi-Fi beats the model on the two issues that were most common in training."), unsafe_allow_html=True)


def results() -> None:
    headline()
    direct_vs_mixed()
    vs_rules()
    per_issue()


# ------------------------------------------------------------------------------------------------------------------------- MODEL LAB
def registry_frame() -> pd.DataFrame:
    x = D.runs()
    if x.empty:
        return x
    x = x.copy()
    alg = x["algorithm_json"].map(D.parse_json)
    for p in PARTS:
        x[p] = alg.map(lambda d, p=p: d.get(p) if isinstance(d, dict) else None)
    x["parts"] = alg.map(lambda d: ", ".join(k for k in PARTS if isinstance(d, dict) and d.get(k)))
    x["params_flat"] = x["params_json"].map(lambda s: D.flat(D.parse_json(s)))
    x["alert_flat"] = x["alert_setup_json"].map(lambda s: D.flat(D.parse_json(s)))
    x["short"] = x["experiment"].astype(str) + " · " + x["run_id"].astype(str).str[-6:]
    return x


def lab_table(x: pd.DataFrame) -> pd.DataFrame:
    st.markdown("##### Filter")
    c = st.columns(5)
    arch = c[0].multiselect("Architecture", sorted(x["architecture"].dropna().unique()))
    part = c[1].multiselect("Part (used by the run)", PARTS)
    algs = sorted({str(v) for p in PARTS for v in x[p].dropna().unique()})
    alg = c[2].multiselect("Algorithm", algs)
    ins = c[3].multiselect("Input set", sorted(x["input_set"].dropna().unique()))
    kind = c[4].multiselect("Kind", sorted(x["kind"].dropna().unique()))
    c2 = st.columns([2, 2, 1, 4])
    ptxt = c2[0].text_input("Parameters contain (text)", "")
    sortby = c2[1].selectbox("Sort by", ["date"] + [m[0] for m in MEASURES], format_func=lambda k: "Date" if k == "date" else dict((m[0], m[1]) for m in MEASURES)[k])
    asc = c2[2].checkbox("Ascending", value=False)
    y = x
    if arch:
        y = y[y["architecture"].isin(arch)]
    if part:
        y = y[y["parts"].map(lambda s: all(p in str(s).split(", ") for p in part))]
    if alg:
        y = y[y.apply(lambda r: any(str(r[p]) in alg for p in PARTS), axis=1)]
    if ins:
        y = y[y["input_set"].isin(ins)]
    if kind:
        y = y[y["kind"].isin(kind)]
    if ptxt.strip():
        t = ptxt.strip().lower()
        y = y[(y["params_json"].astype(str) + y["alert_setup_json"].astype(str)).str.lower().str.contains(t, regex=False)]
    y = y.sort_values(sortby, ascending=asc, na_position="last")
    return y


def lab_compare(x: pd.DataFrame, sel: pd.DataFrame) -> None:
    st.markdown(f"#### Comparison of {len(sel)} runs")
    names = list(sel["short"])
    dup = {n: (names.count(n) > 1) for n in names}
    cols = {r.run_id: r.short for r in sel.itertuples()}
    # 1. main table: measures as rows
    rows = []
    for k, lab, d in [("architecture", "Architecture", 0), ("input_set", "Input set", 0), ("parts", "Parts", 0), ("classifier", "Classifier", 0), ("detector", "Detector", 0), ("kg", "Fix recommender", 0)] + MEASURES:
        vals = []
        for r in sel.itertuples():
            v = getattr(r, k)
            vals.append(f'<span class="na">{ui.NA}</span>' if v is None or (isinstance(v, float) and np.isnan(v)) or v == "" else (f'<span class="num">{v:,.{d}f}</span>' if isinstance(v, (int, float, np.floating, np.integer)) else ui.esc(v)))
        rows.append([f'<b>{ui.esc(lab)}</b>'] + vals)
    st.markdown(ui.card("Main measures", ui.table(["Measure"] + [c for c in cols.values()], rows, right=tuple(range(1, len(cols) + 1))),
                        "Top-3 / top-1 = validation tickets (1,359 scorable) whose first issue is named; caught = tickets caught by the weekly alert list of 1% / 5% of the PCs; empty = the run does not produce that measure."), unsafe_allow_html=True)
    # 2. per issue bars
    pi = []
    for r in sel.itertuples():
        t = D.run_per_issue(r.run_id)
        if not t.empty:
            t = t.assign(run=r.short)
            pi.append(t)
    st.markdown('<div class="card"><h4>Per issue</h4>', unsafe_allow_html=True)
    if not pi:
        st.markdown(f'{na("the chosen runs have no per_issue.csv, for example the knowledge-graph runs, which re-use the scores of their classifier run")}', unsafe_allow_html=True)
    else:
        import altair as alt
        allp = pd.concat(pi, ignore_index=True)
        metric = st.radio("Measure", ["roc_auc", "average_precision", "brier_calibrated"], horizontal=True, format_func=lambda m: {"roc_auc": "ROC-AUC", "average_precision": "Average precision", "brier_calibrated": "Brier score"}[m])
        d = allp[["issue", "run", metric]].dropna()
        ch = alt.Chart(d).mark_bar().encode(x=alt.X("issue:N", sort=S.ISSUES, title=None, axis=alt.Axis(labelAngle=-30)), xOffset="run:N", y=alt.Y(f"{metric}:Q", title=metric.replace("_", " ")),
                                           color=alt.Color("run:N", legend=alt.Legend(orient="bottom", title=None)), tooltip=["issue", "run", metric]).properties(height=300)
        st.altair_chart(ch, use_container_width=True)
        miss = [r.short for r in sel.itertuples() if r.short not in set(allp["run"])]
        if miss:
            st.caption("No per-issue file for: " + "; ".join(miss))
    st.markdown("</div>", unsafe_allow_html=True)
    # 3. parameters that differ
    flats = {r.short: {**{f"algorithm.{p}": getattr(r, p) for p in PARTS}, "input_set": r.input_set, "architecture": r.architecture, "scaling": r.scaling, "seed": r.seed,
                       **{f"param.{k}": v for k, v in r.params_flat.items()}, **{f"alert.{k}": v for k, v in r.alert_flat.items()}} for r in sel.itertuples()}
    keys = sorted({k for f in flats.values() for k in f})
    drows = []
    for k in keys:
        vals = [flats[n].get(k) for n in flats]
        sv = [json.dumps(v, default=str) for v in vals]
        if len(set(sv)) > 1:
            drows.append([f'<span class="mono">{ui.esc(k)}</span>'] + [f'<span class="num">{ui.esc("—" if v is None else v)}</span>' for v in vals])
    body = ui.table(["Setting"] + list(flats), drows) if drows else '<span class="muted">The chosen runs have identical settings.</span>'
    st.markdown(ui.card("Parameters that differ", body, "Algorithm of each part, input set, scaling, seed, every parameter, and the alert setup. Only rows where at least one run differs."), unsafe_allow_html=True)


def lab_picker(x: pd.DataFrame) -> None:
    st.markdown("#### Setup picker")
    names = D.algo_names()
    cls = sorted(set(names.get("classifier", [])) | {str(v) for v in x["classifier"].dropna().unique()})
    det = sorted(set(names.get("detector", [])) | {str(v) for v in x["detector"].dropna().unique()})
    kgs = sorted(set(names.get("kg", [])) | {str(v) for v in x["kg"].dropna().unique()})
    c = st.columns(5)
    arch = c[0].selectbox("Architecture", ["direct", "mixed"], key="pk_arch")
    ins_opts = sorted(x.loc[x["architecture"] == arch, "input_set"].dropna().unique()) or ["A4"]
    clf = c[1].selectbox("Classifier", cls, index=cls.index("xgboost") if "xgboost" in cls else 0, key="pk_clf")
    dets = ["none"] + det
    dt = c[2].selectbox("Detector", dets, index=(dets.index("robust_zscore") if arch == "mixed" and "robust_zscore" in dets else 0), key="pk_det")
    kg = c[3].selectbox("Fix recommender", ["none"] + kgs, key="pk_kg")
    ins = c[4].selectbox("Input set", ins_opts, index=(ins_opts.index("A4") if "A4" in ins_opts else (ins_opts.index("F3") if "F3" in ins_opts else 0)), key="pk_ins")
    setting = st.text_input("Setting: parameter overrides of the classifier (key=value, space separated; empty = the default setting)", "", key="pk_set", placeholder="learning_rate=0.05 max_depth=4")
    ov: Dict[str, str] = {}
    for tok in setting.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            ov[k] = v
    m = x[(x["architecture"] == arch) & (x["classifier"].astype(str) == clf) & (x["input_set"] == ins) & (x["kind"] != "search")]
    m = m[(m["detector"].isna() if dt == "none" else m["detector"].astype(str) == dt)]
    m = m[(m["kg"].isna() if kg == "none" else m["kg"].astype(str) == kg)]
    if ov:
        def has(r):
            p = r.params_flat
            return all(str(p.get(f"classifier.{k}")) == v or (str(p.get(f"classifier.{k}")).replace(".0", "") == v) for k, v in ov.items())
        m = m[[has(r) for r in m.itertuples()]]
    if len(m):
        rows = [[f'<span class="mono">{ui.esc(r.run_id)}</span>', ui.esc(r.date), f'<span class="num">{r.top3_tickets:,.0f}</span>' if pd.notna(r.top3_tickets) else f'<span class="na">{ui.NA}</span>',
                 f'<span class="num">{r.alerts_1pct_tickets:,.0f}</span>' if pd.notna(r.alerts_1pct_tickets) else f'<span class="na">{ui.NA}</span>',
                 f'<span class="num">{r.roc_auc_mean:.3f}</span>' if pd.notna(r.roc_auc_mean) else f'<span class="na">{ui.NA}</span>'] for r in m.itertuples()]
        st.markdown(ui.card(f"{len(m)} matching run{'s' if len(m) != 1 else ''} in the registry", ui.table(["Run", "Date", "Top-3 tickets", "Caught at 1%", "ROC-AUC"], rows, right=(2, 3, 4)),
                            "Tick it in the table above to compare it."), unsafe_allow_html=True)
        return
    # not run: the exact command
    exps = D.experiment_names()
    base = next((e for e in (f"direct_v1_{ins}", f"mixed_v2_{ins}", f"{arch}_v1_{ins}") if e in exps), "direct_v1_A4" if arch == "direct" else "mixed_v2_F3")
    base_parts = {}
    try:
        import yaml
        base_parts = (yaml.safe_load((S.ROOT / "configs" / "experiments" / f"{base}.yaml").read_text()) or {}).get("parts", {})
    except Exception:
        pass
    want = {"classifier": clf, "detector": None if dt == "none" else dt, "kg": None if kg == "none" else kg}
    have = {p: (base_parts.get(p) or {}).get("algo") for p in want}
    diff = [p for p in want if want[p] != have[p]]
    ptxt = (" --params " + " ".join(f"{k}={v}" for k, v in ov.items())) if ov else ""
    if len(diff) <= 1 and all(want[p] is not None for p in diff):
        part = diff[0] if diff else "classifier"
        cmd = f"python -m ew.run --experiment {base}" + (f" --part {part} --algo {want[part]}" if diff else "") + ptxt
        lines = [cmd]
        note = f"One command: it takes the experiment <span class='mono'>{ui.esc(base)}</span> and replaces what you changed (the overrides apply to the part named by --part, the classifier by default)."
    else:
        ynew = f"{arch}_{ins}_{clf}" + (f"_{dt}" if dt != "none" else "") + (f"_{kg}" if kg != "none" else "")
        parts_txt = "; ".join(f"{p}: {{algo: {want[p]}, setting: default}}" for p in want if want[p])
        lines = [f"cp configs/experiments/{base}.yaml configs/experiments/{ynew}.yaml",
                 f"# in {ynew}.yaml set experiment: {ynew} and parts: {parts_txt}",
                 f"python -m ew.run --experiment {ynew}" + ptxt]
        note = "More than one part differs from the nearest experiment (or a part is removed), so a new experiment file is needed (docs/build_log/PLUGIN_GUIDE.md); the command line replaces one part at a time."
    st.markdown(ui.card("Not run yet: this setup is not in the registry", '<pre style="background:#0B1F3A;color:#E2E8F0;padding:0.8rem 1rem;border-radius:8px;overflow-x:auto;margin:0">' + ui.esc("\n".join(lines)) + "</pre>",
                        note + " A heavy run is not started from here: the dashboard only reads. When the run finishes it appears in the table above by itself."), unsafe_allow_html=True)


def lab() -> None:
    x = registry_frame()
    if x.empty:
        st.markdown(f'<div class="card">{na("results/runs/index.csv cannot be read")}</div>', unsafe_allow_html=True)
        return
    p = S.RES / "runs" / "index.csv"
    import datetime
    st.markdown(f'<div class="info"><b>{len(x)}</b> runs in the registry (results/runs/index.csv, read only, refreshed every 20 s; last changed {datetime.datetime.fromtimestamp(p.stat().st_mtime):%d %b %H:%M}). New runs, including those of step 21, appear here by themselves. Tick 2-6 runs to compare them.</div>', unsafe_allow_html=True)
    y = lab_table(x)
    show = y[["run_id", "experiment", "architecture", "parts", "classifier", "detector", "kg", "input_set", "kind", "date"] + [m[0] for m in MEASURES]].copy()
    show.insert(0, "compare", False)
    cfg = {"compare": st.column_config.CheckboxColumn("Compare", default=False)}
    for k, lab_, d in MEASURES:
        cfg[k] = st.column_config.NumberColumn(lab_, format=f"%.{d}f")
    ed = st.data_editor(show, hide_index=True, use_container_width=True, height=min(520, 60 + 35 * len(show)), column_config=cfg, disabled=[c for c in show.columns if c != "compare"], key="lab_editor")
    pick = ed[ed["compare"]]["run_id"].tolist()
    if len(pick) == 1:
        st.caption("Tick one more run to compare.")
    elif len(pick) > 6:
        st.warning("Tick at most 6 runs; the first 6 are compared.")
    if len(pick) >= 2:
        lab_compare(x, x[x["run_id"].isin(pick[:6])].drop_duplicates("run_id"))
    lab_picker(x)


def render(qp) -> str:
    t1, t2 = st.tabs(["RESULTS", "MODEL LAB"])
    with t1:
        results()
    with t2:
        lab()
    return qp.get("sat", "")
