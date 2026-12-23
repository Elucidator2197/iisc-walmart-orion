"""Page 1, THIS SATURDAY: the lists of one validation Saturday (technician, automatic fix, watch list) with the tiles of the week."""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from ew.dashboard import data as D
from ew.dashboard import settings as S
from ew.dashboard import ui

PAGE_ROWS = 100
TABS = [("T", "Technician", "in_T", "Top 0.25% of the fleet list, any issue: a technician looks at the PC."),
        ("A", "Automatic fix", "in_A", "In the top 5% with an automatic issue (Disk space, Driver reinstall), not in the technician list: a cheap scripted or remote action."),
        ("W", "Watch list (top 1%)", "in_W", "The top 1% of the fleet list: PCs to keep an eye on (it contains the technician list).")]


def hf_share(day: pd.Timestamp):
    w = D.rep("link_v2/hf_hard_failure_weekly_rate.csv")
    if w.empty:
        return None
    w = w[pd.to_datetime(w["saturday"]) == day]
    return float(w["weekly_rate_fleet_weighted"].iloc[0]) if len(w) else None


def outcome_cell(r) -> str:
    if r.o_n <= 0:
        return '<span class="muted">no ticket</span>'
    h = f' · {r.o_hours:,.0f} h' if pd.notna(r.o_hours) else " · hours not available"
    tag = '<span class="pill">same issue</span>' if r.o_caught else '<span class="pill grey">other issue</span>'
    return f'{ui.chip(int(r.o_issue), S.SHORT)}<span class="num muted">{h}</span> {tag}'


def render_rows(L: pd.DataFrame, day: pd.Timestamp) -> str:
    rows = []
    wk = D.week_label(day)
    for r in L.itertuples():
        reason = ui.plain_reason(r.r1_meaning, r.r1_value, r.r1_fleet, bool(r.r1_is_yes_no), r.r1_input)
        fix = D.fix_text(int(r.fx_b3_1))
        team = D.team_text(int(r.tm_b3_1))
        tier = {"T": '<span class="pill">Technician</span>', "A": '<span class="pill grey">Automatic</span>'}.get(r.tier, '<span class="pill grey">Watch</span>' if r.in_W else "")
        rows.append([
            f'<span class="num">{r.rank:,}</span>',
            f'<b>PC {r.rank:,}</b><div class="muted" style="font-size:0.76rem">{ui.esc(r.model)} · {ui.esc(r.chassis)}</div>',
            ui.chip(int(r.issue), S.SHORT),
            f'{ui.bar(r.score)}<span class="num">{ui.pct(r.score)}</span>',
            f'<span title="{ui.esc(ui.GROUP_WORDS.get(r.r1_group, r.r1_group))}" style="display:inline-block;max-width:430px;overflow:hidden;text-overflow:ellipsis;vertical-align:bottom">{reason}</span>',
            f'<span style="display:inline-block;max-width:260px;overflow:hidden;text-overflow:ellipsis;vertical-align:bottom">{ui.esc(fix)}</span>' if fix else f'<span class="na">{ui.NA}</span>',
            f'<span style="display:inline-block;max-width:240px;overflow:hidden;text-overflow:ellipsis;vertical-align:bottom">{ui.esc(team)}</span>' if team else f'<span class="na">{ui.NA}</span>',
            outcome_cell(r),
            ui.link("Open", page="pc", sat=wk, rank=int(r.rank)),
        ])
    return ui.table(["Rank", "PC and model", "Likely issue", "Chance (7 days)", "Main reason", "Suggested fix type", "Team", "What happened", ""], rows, right=())


def render(qp) -> str:
    sats = list(reversed(S.SATURDAYS))
    cur = D.day_of(qp.get("sat")) or sats[0]
    left, right = st.columns([2, 5])
    with left:
        pick = st.selectbox("Saturday", [D.pick_label(s) for s in sats], index=sats.index(cur))
    day = sats[[D.pick_label(s) for s in sats].index(pick)]
    wk = D.week_label(day)
    st.query_params["sat"] = wk
    sat = D.saturdays()
    row = sat[sat["day"] == day].iloc[0]
    L = D.lists(day)
    with right:
        days = int(row.study_days)
        st.markdown(f'<div class="info" style="margin-top:1.55rem">The scores of {pick} use readings up to the day before. Tickets are counted as in the step reports: tickets of the 8 issues opened 9 Aug - 6 Sep, {days} day{"s" if days != 1 else ""} counted for this Saturday{" (the saved evaluation stops on 6 Sep)" if days < 7 else ""}.</div>', unsafe_allow_html=True)

    unk = int(row.caught_hours_unknown_TA)
    st.markdown(ui.tiles([
        ui.tile("PCs scored", f'{int(row.scored_pcs):,}', "PCs with 7+ days of readings in the 43 days before"),
        ui.tile("Technician list", f'{int(row.list_T):,}', "top 0.25% of the fleet list"),
        ui.tile("Automatic list", f'{int(row.list_A):,}', "top 5% with an AUTO issue, not in technician"),
        ui.tile("Tickets that followed", f'{int(row.caught_TA):,}', f'on the two lists, of {int(row.study_tickets):,} tickets of the week (same PC, same issue, within 7 days)'),
        ui.tile("Ticket hours on the lists", f'{row.caught_TA_hours:,.0f}', f'resolved minus opened, summed{f"; {unk} ticket(s) with no resolved time" if unk else ""}'),
        ui.tile("Right issue in top 3", ui.pct(row.naming_top3 / row.naming_tickets) if row.naming_tickets else ui.NA, f'{int(row.naming_top3):,} of {int(row.naming_tickets):,} tickets of the week (every PC scored)'),
    ]), unsafe_allow_html=True)

    main, side = st.columns([3.6, 1.15])
    with main:
        issues = ["All issues"] + [S.ISSUES[i] for i in range(S.K)]
        f1, f2 = st.columns([2, 5])
        with f1:
            flt = st.selectbox("Issue filter", issues)
        tabs = st.tabs([t[1] for t in TABS])
        for (key, title, col, note), tab in zip(TABS, tabs):
            with tab:
                m = L[L[col]]
                if flt != "All issues":
                    m = m[m["issue"] == S.ISSUES.index(flt)]
                n = len(m)
                st.markdown(f'<div class="muted" style="font-size:0.82rem;margin:0.2rem 0 0.5rem">{ui.esc(note)} <b>{n:,}</b> PCs{" with this issue" if flt != "All issues" else ""}. Fix type and team: method B3 of step 19e (own last label, then issue + hardware model).</div>', unsafe_allow_html=True)
                if n == 0:
                    st.markdown(f'<div class="card"><span class="na">no PC on this list for the filter</span></div>', unsafe_allow_html=True)
                    continue
                pages = max(1, int(np.ceil(n / PAGE_ROWS)))
                pg = st.number_input(f"Page (of {pages}, {PAGE_ROWS} PCs each)", 1, pages, 1, key=f"pg_{key}_{wk}_{flt}") if pages > 1 else 1
                sl = m.iloc[(pg - 1) * PAGE_ROWS: pg * PAGE_ROWS]
                st.markdown(ui.card("", render_rows(sl, day)), unsafe_allow_html=True)
    with side:
        bi = D.by_issue()
        bi = bi[bi["day"] == day].sort_values("issue")
        rows = []
        for r in bi.itertuples():
            mean_h = f'{r.hours / r.tickets_with_hours:,.0f} h' if r.tickets_with_hours else ui.NA
            rows.append([ui.chip(int(r.issue), S.SHORT), f'<span class="num">{int(r.tickets):,}</span>', f'<span class="num">{mean_h}</span>', f'<span class="num">{int(r.caught_TA):,}</span>'])
        st.markdown(ui.card("Tickets by issue this week", ui.table(["Issue", "Tickets", "Mean hours", "On lists"], rows, right=(1, 2, 3)),
                            "Each ticket once, under its first issue (training order). Mean hours over tickets with a resolved time. On lists = technician or automatic."), unsafe_allow_html=True)
        sc = hf_share(day)
        if sc is None:
            body = f'<div class="num" style="font-size:1.5rem"><span class="na">{ui.NA}</span></div><div class="sub">The hard-failure label of 5 Sep needs readings after 6 Sep, which the project never reads (step 20 left that week out).</div>'
        else:
            body = f'<div class="num" style="font-size:1.8rem;font-weight:600;color:{ui.ORANGE}">{sc:.1%}</div><div class="sub">of PC-weeks had an unclean shutdown (event 41 or an Orion crash record) in the 7 days from this Saturday. Almost none reach the service desk.</div>'
        st.markdown(ui.card("Silent crashes this week", body + f'<div style="margin-top:0.6rem">{ui.link("See fleet health", page="fleet", sat=wk)}</div>'), unsafe_allow_html=True)
    return wk
