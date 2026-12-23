"""Page 2, ONE PC: the card of a PC on a Saturday (chosen on page 1 or by rank). A PC is shown as "PC <rank>", never by name."""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from ew.dashboard import data as D
from ew.dashboard import settings as S
from ew.dashboard import ui

TIER_TEXT = {"T": "Technician", "A": "Automatic fix", "W": "Watch list", "5": "Top 5% only (no action tier)"}


def methods_card(title: str, r, prefix: str, text) -> str:
    rows = []
    for m, name in (("b3", "B3 · own last label, then issue + model"), ("b2", "B2 · issue + hardware model"), ("g1", "G1 · graph (PageRank)")):
        cells = []
        for k in (1, 2, 3):
            v = int(getattr(r, f"{prefix}_{m}_{k}"))
            cells.append(ui.esc(text(v)) if v >= 0 else f'<span class="na">{ui.NA}</span>')
        rows.append([f'<span class="pill{"" if m == "b3" else " grey"}">{ui.esc(name)}</span>'] + cells)
    return ui.table(["Method", "1st", "2nd", "3rd"], rows)


def render(qp) -> str:
    sats = list(reversed(S.SATURDAYS))
    cur = D.day_of(qp.get("sat")) or sats[0]
    c1, c2, c3 = st.columns([2, 1.2, 4])
    with c1:
        pick = st.selectbox("Saturday", [D.pick_label(s) for s in sats], index=sats.index(cur))
    day = sats[[D.pick_label(s) for s in sats].index(pick)]
    wk = D.week_label(day)
    L = D.lists(day)
    try:
        rk0 = int(qp.get("rank", 1))
    except ValueError:
        rk0 = 1
    with c2:
        rk = int(st.number_input(f"Rank (1-{len(L):,})", 1, len(L), min(max(rk0, 1), len(L)), step=1))
    with c3:
        st.markdown('<div class="info" style="margin-top:1.55rem">A PC is shown as "PC &lt;rank&gt;" for that Saturday, with its hardware model and chassis. Ranks run over the top 5% of the weekly fleet list.</div>', unsafe_allow_html=True)
    st.query_params["sat"], st.query_params["rank"] = wk, str(rk)
    r = L[L["rank"] == rk].iloc[0]
    hf = ui.NA if pd.isna(r.hf_score) else f'{r.hf_score:.2f} (raw score 0-1)'
    hf_html = f'<span class="na">{ui.NA}</span>' if pd.isna(r.hf_score) else f'<span class="num">{r.hf_score:.2f}</span> <span class="muted" style="font-size:0.78rem">raw score, 0-1</span>'
    st.markdown(ui.card("", f'<div class="hdr">'
                            f'<div><span class="k">PC</span><span class="v">PC {rk:,}</span></div>'
                            f'<div><span class="k">Hardware model</span><span class="v">{ui.esc(r.model)}</span></div>'
                            f'<div><span class="k">Chassis</span><span class="v">{ui.esc(r.chassis)}</span></div>'
                            f'<div><span class="k">Age band</span><span class="v">{ui.esc(r.age_band)}</span></div>'
                            f'<div><span class="k">Tickets in 90 days</span><span class="v num">{int(r.tickets_90d)}</span> <span class="muted" style="font-size:0.78rem">({int(r.tickets_90d_8)} of the 8 issues)</span></div>'
                            f'<div><span class="k">Likely issue</span><span class="v">{ui.chip(int(r.issue), S.SHORT)}</span></div>'
                            f'<div><span class="k">Chance (7 days)</span><span class="v num">{ui.pct(r.score)}</span></div>'
                            f'<div><span class="k">Tier</span><span class="v"><span class="pill{"" if r.tier in ("T", "A") else " grey"}">{TIER_TEXT[r.tier]}</span></span></div>'
                            f'<div><span class="k">Silent-crash risk</span><span class="v">{hf_html}</span></div>'
                            f'</div>', "Silent-crash risk is the step-20 hard-failure score; it exists only for PCs in the study sample of the frame, and it is a ranking score, not a calibrated chance."
                  if pd.notna(r.hf_score) else "Silent-crash risk (step-20 hard-failure score) exists only for PCs in the study sample of the frame: this PC is not in it."), unsafe_allow_html=True)

    left, right = st.columns(2)
    with left:
        sat = D.saturdays()
        srow = sat[sat["day"] == day].iloc[0]
        items = []
        for i in range(S.K):
            p = float(getattr(r, f"p{i}"))
            avg = float(srow[f"mean_p{i}"])
            is_open = bool(int(r.open_mask) >> i & 1)
            items.append({"name": f'{ui.chip(i, S.SHORT)}{" <span class=muted>(open now)</span>" if is_open else ""}', "value": p, "text": ui.pct(p) + (f' <span class="muted">({p / avg:,.{0 if p / avg >= 10 else 1}f}× avg)</span>' if avg > 0 else ""), "hit": i == int(r.issue)})
        st.markdown(ui.card("Chance per issue", ui.hbars(items, hi=max(float(getattr(r, f"p{i}")) for i in range(S.K))),
                            "Calibrated chance of a ticket of that issue in the 7 days from the Saturday (direct A4, weekly). The teal bar is the issue on the list. (× avg = times the average chance of all scored PCs that Saturday.) Bars are scaled to this PC's largest chance. An issue the PC has open is not offered."), unsafe_allow_html=True)
        reasons = []
        for k in (1, 2, 3):
            grp = getattr(r, f"r{k}_group")
            reasons.append([f'<b>{k}</b>', ui.plain_reason(getattr(r, f"r{k}_meaning"), getattr(r, f"r{k}_value"), getattr(r, f"r{k}_fleet"), bool(getattr(r, f"r{k}_is_yes_no")), getattr(r, f"r{k}_input")),
                            f'<span class="num">{getattr(r, f"r{k}_value"):,.4g}</span>', f'<span class="num">{getattr(r, f"r{k}_fleet"):,.4g}</span>', ui.esc(ui.GROUP_WORDS.get(grp, grp))])
        st.markdown(ui.card("Why this PC", ui.table(["#", "Reason (plain words)", "This PC", "Fleet median", "Reason group"], reasons, right=(2, 3)),
                            f'The three inputs that push the score of {ui.esc(S.SHORT[int(r.issue)])} up the most (TreeSHAP). Yes/no inputs show 1 = yes, and the fleet value is the share of PCs that have it. A reason says what pushes the model, not a cause: installed software and ticket history mostly say which PC this is.'), unsafe_allow_html=True)
    with right:
        src = {0: "none", 1: "B2 and B3 counted from the saved ticket tables (they agree with the saved step-19e scores on 99% of the queries that have them); G1 is only saved for the step-19e queries",
               2: "saved step-19e scores of B3, B2 and G1"}[int(r.fix_source)]
        st.markdown(ui.card("Suggested fix type", methods_card("fix", r, "fx", D.fix_text), f"For the issue on the list ({ui.esc(S.SHORT[int(r.issue)])}). Source: {src}."), unsafe_allow_html=True)
        st.markdown(ui.card("Suggested team", methods_card("team", r, "tm", D.team_text), "Support group that handled the most past tickets of this issue (B2: on this hardware model; B3: this PC's own last one first)."), unsafe_allow_html=True)

    h = D.history(r.pc_key)
    before = h[h["day"] < day].tail(12)
    after = h[(h["day"] >= day) & (h["day"] <= day + pd.Timedelta(days=6))]
    hrows = []
    for x in before.itertuples():
        hrows.append([f'<span class="num">{x.day.strftime("%d %b %Y")}</span>', ui.chip(int(x.issue), S.SHORT), ui.esc(D.fix_text(int(x.fixtype))) if x.fixtype >= 0 else f'<span class="na">no fix type</span>'])
    for x in after.itertuples():
        hrows.append([f'<span class="num">{x.day.strftime("%d %b %Y")}</span> <span class="pill flag">after the Saturday</span>', ui.chip(int(x.issue), S.SHORT), ui.esc(D.fix_text(int(x.fixtype))) if x.fixtype >= 0 else f'<span class="na">no fix type</span>'])
    htab = ui.table(["Opened", "Issue", "Fix type"], hrows) if hrows else '<span class="muted">no ticket of the 8 issues on this PC in the saved weeks</span>'
    a, b = st.columns([1.3, 1])
    with a:
        if D.series_ready():
            ser = D.series(r.pc_key, day)
        else:
            ser = None
        if ser is None or ser.empty:
            msg = "series not built yet" if not D.series_ready() else "no daily series for this PC (its top reasons are not daily readings)"
            body = f'<div class="na" style="font-size:1.1rem">{msg}</div>'
            sub = "Part B of the cache: python -m ew.dashboard.build_cache --series (reads the daily tables; run it when no other heavy job runs)." if not D.series_ready() else "Installed software, ticket history and PC profile have no daily series."
            st.markdown(ui.card("Last 43 days", body, sub), unsafe_allow_html=True)
        else:
            st.markdown(ui.card("Last 43 days", '<span class="muted">The daily values of the readings behind this PC\'s top reasons, 43 days ending the day before the Saturday.</span>'), unsafe_allow_html=True)
            names = {getattr(r, f"r{k}_input"): getattr(r, f"r{k}_meaning") for k in (1, 2, 3)}
            for inp, g in ser.groupby("input"):
                g = g.sort_values("offset")
                st.caption(names.get(inp, inp))
                st.line_chart(pd.DataFrame({"value": g["value"].to_numpy()}, index=g["offset"].to_numpy() - 43), height=110)
    with b:
        st.markdown(ui.card("Tickets on this PC (issue and fix type only)", htab, "Last 12 before the Saturday, and any in the 7 days after it. No ticket numbers, users or text."), unsafe_allow_html=True)
    return wk
