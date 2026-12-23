"""Page 3, FLEET HEALTH: silent crashes (step 20) and the risk by hardware model, chassis and age band (tiers_v1). Saved tables only."""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from ew.dashboard import data as D
from ew.dashboard import settings as S
from ew.dashboard import ui


def silent_crashes() -> None:
    rate = D.rep("link_v2/hf_hard_failure_rate_summary.csv")
    weekly = D.rep("link_v2/hf_hard_failure_weekly_rate.csv")
    vs = D.rep("link_v2/hf_hard_failure_vs_8_issue_tickets_same_week.csv")
    flag = D.rep("link_v2/hf_flag.csv")
    after = D.rep("link_v2/hf_tickets_after_a_hard_failure.csv")
    if rate.empty or weekly.empty:
        st.markdown(f'<div class="card"><span class="na">{ui.NA}</span> — the step-20 tables (reports/link_v2/hf_*.csv) are missing.</div>', unsafe_allow_html=True)
        return
    allw = rate[rate["block"] == "all complete weeks"].iloc[0]
    val = rate[rate["block"] == "validation"].iloc[0]
    tiles = [ui.tile("PC-weeks with a silent crash", ui.pct(allw["rate_fleet_weighted"]), f'validation weeks {ui.pct(val["rate_fleet_weighted"])}; an unclean shutdown (event 41, or an Orion crash record) in the 7 days', flag=True)]
    if not vs.empty:
        v = vs[(vs.iloc[:, 0] == "validation")].iloc[0]
        a = vs[(vs.iloc[:, 0] == "all complete weeks")].iloc[0]
        tiles.append(ui.tile("Reported as a ticket", f'{a.iloc[4]:.2%}', f'of silent-crash PC-weeks have a ticket of the 8 issues in the same week (validation {v.iloc[4]:.2%})', flag=True))
        tiles.append(ui.tile("Ticket weeks with a silent crash", ui.pct(a.iloc[6]), f'{a.iloc[7]:.1f}× the rate of weeks without one; a ticket often follows a restart'))
    if not flag.empty:
        f1 = flag[flag["flag_share_pct"] == 1.0].iloc[0]
        f5 = flag[flag["flag_share_pct"] == 5.0].iloc[0]
        tiles.append(ui.tile("Top 1% flagged: precision", ui.pct(f1["precision_among_flagged"]), f'lift {f1["lift_over_random"]:.1f}× over random ({ui.pct(f1["base_rate"])}); top 5%: {ui.pct(f5["precision_among_flagged"])}, lift {f5["lift_over_random"]:.1f}×'))
    st.markdown(ui.tiles(tiles), unsafe_allow_html=True)
    c1, c2 = st.columns([1.5, 1])
    with c1:
        w = weekly.copy()
        w["Saturday"] = pd.to_datetime(w["saturday"])
        w["Share of PC-weeks"] = w["weekly_rate_fleet_weighted"]
        st.markdown('<h4 style="font-size:0.95rem;margin:0.2rem 0">Silent crashes by week (share of PCs)</h4>', unsafe_allow_html=True)
        st.line_chart(w.set_index("Saturday")[["Share of PC-weeks"]], color=ui.ORANGE, height=230)
        st.markdown(f'<div class="muted" style="font-size:0.8rem">Weeks W{int(w["week"].min())}-W{int(w["week"].max())}, fleet-weighted. W36 (5 Sep) is left out: its label window runs past 6 Sep, the last day the project reads.</div>', unsafe_allow_html=True)
    with c2:
        rows = []
        for r in after.itertuples(index=False):
            nm = str(r[0])
            rows.append([ui.esc(nm), f'<span class="num">{int(r[1]):,}</span>', f'<span class="num">{int(r[2]):,}</span>', ui.pct(r[3]), f'<span class="num">{r[9]:.2f}×</span>'])
        st.markdown(ui.card("Tickets that follow a silent crash", ui.table(["Issue", "Tickets", "After a crash", "Share", "Lift"], rows, right=(1, 2, 3, 4)),
                            "Validation tickets by 6 Sep with a silent crash on the same PC in the 14 days before; a typical 14-day window has 28%. No lift overall (1.05×); only Disk space stands out."), unsafe_allow_html=True)


def group_table(t: pd.DataFrame, fleet: pd.Series, what: str, top: int = 40, flagged_only: bool = False, sort: str = "rate") -> str:
    flagcol = "flag_more_than_twice_the_fleet_rate_with_interval_above_1_5x"
    x = t.copy()
    x["top_issue"] = x[[f"rate_issue{i}" for i in range(S.K)]].to_numpy().argmax(1)
    if flagged_only:
        x = x[x[flagcol].astype(bool)]
    key = {"rate": "tickets_per_1000_pc_weeks", "hours": "hours", "tickets": "tickets", "PCs": "scorable_pcs"}[sort]
    x = x.sort_values(key, ascending=False).head(top)
    hi = float(max(x["rate_hi"].max() if len(x) else 1, fleet["rate_hi"]))
    rows = [[f'<b>{ui.esc(fleet_name(what))}</b>', '<span class="num">all</span>', f'<span class="num">{fleet["pc_weeks"]:,.0f}</span>', f'<span class="num">{fleet["tickets"]:,.0f}</span>',
             f'{ui.bar(fleet["rate"], hi)}<span class="num">{fleet["rate"]:.2f}</span> <span class="muted num">({fleet["rate_lo"]:.2f}-{fleet["rate_hi"]:.2f})</span>', '<span class="num">1.0×</span>', "", f'<span class="num">{fleet["hours"] / fleet["tickets"]:,.0f}</span>', ""]]
    for r in x.itertuples():
        fl = bool(getattr(r, flagcol))
        rows.append([ui.esc(r.group), f'<span class="num">{int(r.scorable_pcs):,}</span>', f'<span class="num">{r.pc_weeks:,.0f}</span>', f'<span class="num">{r.tickets:,.0f}</span>',
                     f'{ui.bar(r.tickets_per_1000_pc_weeks, hi, flag=fl)}<span class="num">{r.tickets_per_1000_pc_weeks:.2f}</span> <span class="muted num">({r.rate_lo:.2f}-{r.rate_hi:.2f})</span>',
                     f'<span class="num">{r.rate_vs_fleet:.1f}×</span> <span class="muted num">({r.rate_vs_fleet_lo:.1f}-{r.rate_vs_fleet_hi:.1f})</span>', ui.chip(int(r.top_issue), S.SHORT),
                     f'<span class="num">{r.mean_hours_per_ticket:,.{1 if r.mean_hours_per_ticket < 10 else 0}f}</span>', '<span class="pill flag">flagged</span>' if fl else ""])
    return ui.table([what, "PCs", "PC-weeks", "Tickets", "Tickets per 1,000 PC-weeks (95% interval)", "vs fleet", "Top issue", "Mean hours", "Flag"], rows, right=(1, 2, 3))


def fleet_name(what: str) -> str:
    return "Whole fleet"


def render(qp) -> str:
    st.markdown("### Silent crashes")
    silent_crashes()
    tot = D.rep("tiers_v1/part2_fleet_totals.csv")
    hw, ch, ag = D.rep("tiers_v1/part2_hardware_model.csv"), D.rep("tiers_v1/part2_chassis_type.csv"), D.rep("tiers_v1/part2_age_band.csv")
    st.markdown("### Hardware models at risk")
    if tot.empty or hw.empty:
        st.markdown(f'<div class="card"><span class="na">{ui.NA}</span> — reports/tiers_v1/part2_*.csv are missing (python -m ew.tiers_v1 risk).</div>', unsafe_allow_html=True)
        return D.week_label(S.SATURDAYS[-1])
    fleet = tot.iloc[0]
    st.markdown(f'<div class="info">Training and validation Saturdays W22-W36: {fleet["pcs"]:,.0f} PCs, {fleet["pc_weeks"]/1e6:.2f} million PC-weeks, {fleet["tickets"]:,.0f} tickets of the 8 issues, '
                f'<b>{fleet["rate"]:.3f}</b> per 1,000 PC-weeks ({fleet["rate_lo"]:.3f}-{fleet["rate_hi"]:.3f}), {fleet["hours"]:,.0f} hours. A hardware model is <b>flagged</b> when its rate is more than twice the fleet rate and the low end of its interval is above 1.5× the fleet rate; groups need at least 200 scorable PCs.</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1, 1, 1, 3])
    with c1:
        only = st.checkbox("Flagged models only", value=True)
    with c2:
        sort = st.selectbox("Sort by", ["rate", "hours", "tickets", "PCs"])
    with c3:
        top = st.selectbox("Show", [15, 40, 100], index=1)
    st.markdown(ui.card("", group_table(hw, fleet, "Hardware model", top=top, flagged_only=only, sort=sort)), unsafe_allow_html=True)
    nflag = int(hw["flag_more_than_twice_the_fleet_rate_with_interval_above_1_5x"].astype(bool).sum())
    st.caption(f"{len(hw)} hardware models with 200 or more scorable PCs; {nflag} flagged. Two flagged models with a very high rate of short tickets carry 15.7% of all tickets but almost no hours (step 19c); the cause is not in the data used.")
    a, b = st.columns(2)
    with a:
        st.markdown("### By chassis")
        st.markdown(ui.card("", group_table(ch, fleet, "Chassis", top=20, sort="rate")), unsafe_allow_html=True)
    with b:
        st.markdown("### By age band")
        st.markdown(ui.card("", group_table(ag, fleet, "Age band", top=10, sort="rate"),
                            "Age = days since the PC was first seen in the device table on the Saturday. The device table starts in 2025, so no PC is older than about 464 days: the bands 2-3 and 3+ years are empty, and 'age unknown' is a PC with no first-seen date. New PCs mix deployment effects with model mix; no adjustment was made."), unsafe_allow_html=True)
    return D.week_label(S.SATURDAYS[-1])
