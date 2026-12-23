"""Step 25-B: the dashboard as its own small static website, dashboard_site/ (project root). New file; build_v6.py and the earlier builds are imported, not changed.

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_site            # writes dashboard_site/ and reports/p_25b/{per_week.csv, site_build_info.json}

Reads only saved files: the saved-ranker scores of reports/p_25b/scores/ (written by docs/build_log/P_25B_scripts/s1_score.py after its three controls passed), the saved lists, explanations and daily tables as v6,
the saved test-week lists and per-ticket tables of reports/e2e_24e/_work/. The builder refuses to run when reports/p_25b/controls.json does not say that all controls passed. Nothing is trained, tuned or scored here.

Site layout: index.html (the one entry page), assets/ (style.css, app.js, fonts/), data/ (common.js, week_<n>.js for weeks 11-18, fleet.js, results.js), README.md, serve.py. Every data file is a script that sets a variable,
so double-clicking index.html works (no fetch). All numbers are written into data/ from the saved files; index.html and assets/ hold none.

What a week file holds: the 1% list (rows), the per-row data of the One PC page (reasons, the 43 daily values of the reading behind the alert, chances, the ranker's fixes and teams) for every clickable row, and the
PC chosen by the thesis rule. A row is clickable only when its saved data has what the page needs: the three reasons (saved for validation weeks 11-15 only), a daily reading among them with at least one value, and the
ranker's top 10 (scored for every week). Nothing is computed to fill a gap.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from dashboard import build as B
from dashboard import build_v6 as V6

ROOT = B.ROOT
SITE = ROOT / "dashboard_site"
REP = ROOT / "reports" / "p_25b"
SCORES = REP / "scores"
E2E = ROOT / "reports" / "e2e_24e" / "_work"
VAL_NO = {11: 32, 12: 33, 13: 34, 14: 35, 15: 36}
TEST_NO = {16: 0, 17: 1, 18: 2}
KIND = {**{n: "Validation" for n in VAL_NO}, **{n: "Test" for n in TEST_NO}}
DEFAULT_WEEK = 15
V6.LAYOUT.update({})


def log(m: str) -> None:
    print(m, flush=True)


# ------------------------------------------------------------------------------------------------ the test-week lists (saved 5% lists of the 24-E chain and the saved direct scores)
def lists_test(ctx: V6.Ctx) -> Dict[int, dict]:
    z = np.load(E2E / "test_lists5.npz")
    sc_all = pd.concat([pd.read_parquet(p) for p in sorted((ROOT / "results" / "final_v1" / "scores" / "test_v2").glob("chunk*.parquet"))], ignore_index=True)
    sc_all["day"] = pd.to_datetime(sc_all["day"]).astype("datetime64[ns]")
    tt = pd.read_parquet(E2E / "test_tickets.parquet")
    out = {}
    for no, i in TEST_NO.items():
        day = pd.Timestamp(str(z[f"sat_{i}"][0]))
        n1 = int(round(V6.LAYOUT["kept_list_pct"] / 100.0 * int(z[f"n_{i}"][0])))
        keys, rank, top3 = z[f"keys_{i}"][:n1].astype(object), z[f"rank_{i}"][:n1], z[f"top3_{i}"][:n1]
        sc = sc_all[sc_all["day"] == day].set_index("pc_key").loc[keys]
        iss = top3[:, 0].astype(int)
        chance = sc[[f"p7d_issue{k}" for k in range(8)]].to_numpy(np.float64)[np.arange(n1), iss]
        raw = sc[[f"raw_{k}" for k in range(8)]].to_numpy(np.float64)[np.arange(n1), iss]
        o = np.lexsort((rank, -raw, -chance))
        keys, iss, top3, chance = keys[o], iss[o], top3[o], chance[o]
        # what happened: a ticket of the 8 issues on the PC opened day 1-7 after the Saturday; "followed" when one of its issues is in the PC's top three
        t = tt[tt["s"] == day]
        tflags = {}
        for pc, f in zip(t["pc"].to_numpy(), t[[f"t{j}" for j in range(8)]].to_numpy(bool)):
            tflags[pc] = tflags.get(pc, np.zeros(8, bool)) | f
        status = []
        for k_, tp in zip(keys, top3):
            f = tflags.get(k_)
            status.append(("none", "No ticket") if f is None else (("good", "Ticket followed") if f[tp].any() else ("info", "Other issue")))
        reg = ctx.registry.reindex(keys)
        out[no] = {"pc_key": keys, "issue": iss, "day": day, "n": n1, "chance": chance, "status": status, "model": reg["model"].to_numpy(dtype=object), "chassis_reg": reg["chassis_type"].to_numpy(dtype=object),
                   "n_scored": int(z[f"n_{i}"][0])}
    return out


def mask_with_test(ctx: V6.Ctx, lists_val: Dict[int, pd.DataFrame], tests: Dict[int, dict]):
    """The v6 masks (the five thesis models keep their letters), then the models that only the test lists hold, in order of their alerts."""
    mask = V6.mask_models(ctx, lists_val)
    cnt = pd.concat([pd.Series(t["model"]) for t in tests.values()]).value_counts()
    extra = [m for m in cnt.index if isinstance(m, str) and m.strip() and m not in mask]
    used = {v.replace("Model ", "") for v in mask.values() if v.startswith("Model ")}

    def gen():
        for c in V6.LETTERS:
            if c not in used:
                yield c
        i = 26
        while True:
            if B.letters(i) not in used:
                yield B.letters(i)
            i += 1
    g = gen()
    for m in extra:
        mask[m] = f"Model {next(g)}"
    assert len(set(mask.values())) == len(mask)
    return mask


class SiteWeek(V6.WeekRows):
    """One week with the saved ranker's fixes and teams for every alert (all eight weeks)."""

    def __init__(self, ctx: V6.Ctx, no: int, frame, mask, chassis_of, fix: np.ndarray, team: np.ndarray, team_names: List[str], teams_masked: Dict[str, str]):
        self.no, self.iso = no, VAL_NO.get(no)
        self.D, self.L, self.status = frame
        self.ranker, self.src_word, self.mask, self.chassis_of = True, "ranker's", mask, chassis_of
        self.n_hist = int(round((self.D.day - ctx.first_ticket) / pd.Timedelta(days=1)))
        order = np.argsort(-fix, axis=1, kind="stable")[:, :10]
        self.codes = [[ctx.cls[o] for o in r] for r in order]
        t3 = np.argsort(-team, axis=1, kind="stable")[:, :3]
        self.teams = [[teams_masked[team_names[j]] for j in r] for r in t3]
        self.first_fix = [(V6.shown_fix(ctx, c, i) or [(None, None)])[0] for c, i in zip(self.codes, self.L["issue"])]


    def row_no_reason(self, ctx: V6.Ctx, i: int) -> dict:
        """A test-week alert: the list, chance, issue, fix, team and outcome; no reasons are saved for test weeks."""
        r = self.L.iloc[i]
        code, place = self.first_fix[i]
        mdl, st = r["model"], self.status[int(r["rank"])]
        known = isinstance(mdl, str) and mdl in self.mask
        return {"rank": int(r["rank"]), "issue_index": int(r["issue"]), "issue": B.ISSUES[int(r["issue"])], "chassis": self.chassis_of[mdl] if known else (r["chassis"] if isinstance(r["chassis"], str) else "PC"),
                "model_mask": self.mask[mdl] if known else "Unknown model", "chance_txt": V6.chance2(r["score"]), "reason": None, "reading": None, "fix_code": code, "fix_place": place, "fix_txt": self.fix_txt(code, place),
                "team": self.teams[i][0], "status": st[1], "status_kind": st[0]}


# ------------------------------------------------------------------------------------------------ rows and per-PC records
def reading_choice(ctx: V6.Ctx, r) -> List[int]:
    return [k for k in (1, 2, 3) if pd.notna(r[f"r{k}_meaning"]) and ctx.daily(r[f"r{k}_input"])]


def load_series(ctx: V6.Ctx, W: SiteWeek):
    """For every alert with a reason table: the 43 daily values of the reading behind the alert (the first daily reading among its three reasons with a clear change, else the first daily reading) and the days with a
    reading. Read from the saved daily tables, as the example PC of v6. Returns {row index: (k, series, reporting mask)}."""
    import duckdb
    L, day, plan, F = W.L, W.D.day, ctx.plan, ctx.F
    con = duckdb.connect()
    con.execute("SET memory_limit='2GB'; SET threads=1")
    out = {}
    cand = [i for i in range(len(L)) if reading_choice(ctx, L.iloc[i])]
    step = 100
    for a0 in range(0, len(cand), step):
        idx = cand[a0:a0 + step]
        chunk = L.iloc[idx].reset_index(drop=True)
        Arr = F.load_arrays(con, plan, chunk["pc_key"].to_numpy(dtype=object), day - pd.Timedelta(days=V6.LAYOUT["chart_days"]), day - pd.Timedelta(days=1))
        for j, ri in enumerate(idx):
            rr = chunk.iloc[j]
            rep = np.isfinite(Arr["telemetry"][j, :, 0])
            first_any, pick = None, None
            for k in reading_choice(ctx, rr):
                sn, col, _ = plan.src[rr[f"r{k}_input"]]
                v = np.where(rep, Arr[sn][j, :, plan.cols[sn].index(col)].astype(float), np.nan)
                if first_any is None and np.isfinite(v).any():
                    first_any = (k, v)
                if np.isfinite(v).any() and B.clear_change(Arr[sn][j, :, plan.cols[sn].index(col)].astype(float)):
                    pick = (k, v)
                    break
            pick = pick or first_any
            if pick is not None:
                out[ri] = (pick[0], pick[1], rep)
    return out


def s7(x: float) -> float:
    return float(f"{x:.7g}")


def pc_record(ctx: V6.Ctx, W: SiteWeek, ri: int, k: int, series: np.ndarray, rep: np.ndarray, it) -> dict:
    r = W.L.iloc[ri]
    i_issue = int(r["issue"])
    fixes = V6.shown_fix(ctx, W.codes[ri], i_issue, 10, 3)
    pushes = np.array([abs(float(r[f"r{kk}_push"])) if pd.notna(r[f"r{kk}_push"]) else 0.0 for kk in (1, 2, 3)])
    mx = pushes.max() or 1.0
    why = []
    for j, kk in enumerate((1, 2, 3)):
        if pd.isna(r[f"r{kk}_meaning"]):
            continue
        h, v_, tl = V6.reason_parts(ctx, W.n_hist, r, kk)
        why.append([it(h), it(v_ + (f" · {tl}" if tl else "")), f"{100 * float(pushes[j] / mx):.0f}"])
    ch = {B.ISSUES[i]: float(r[f"p{i}"]) for i in range(8)}
    order = sorted(ch, key=lambda q: -ch[q])
    axis = max(V6.LAYOUT["chance_bar_axis_min"], max(ch.values()))
    chances = [[B.ISSUES.index(q), it(V6.pct2(100 * ch[q])), f"{min(100, ch[q] / axis * 100):.1f}"] for q in order]
    top, step = V6.nice_axis(float(np.nanmax(series)))
    ticks, g = [], 0.0
    while g <= top + 1e-9:
        ticks.append([g, V6.sig2(g)])
        g += step
    vals = [None if not np.isfinite(x) else s7(float(x)) for x in series]
    return {"r": int(r["rank"]), "c": it(W.chassis_of[r["model"]]), "m": it(W.mask[r["model"]]), "i": i_issue, "ch": it(V6.chance2(r["score"])), "st": it(W.status[int(r["rank"])][1]), "sg": 1 if W.status[int(r["rank"])][0] == "good" else 0,
            "dr": int(rep.sum()), "nd": int(len(rep)), "t90": int(r["tickets_90d"]), "v": vals, "rep": "".join("1" if x else "0" for x in rep), "tt": it(B.reading_title(r[f"r{k}_meaning"])),
            "pk": it(V6.sig2(float(np.nanmax(series)))), "top": top, "ticks": ticks, "why": why, "chn": chances,
            "fx": [[it(ctx.label(c)), p] for c, p in fixes], "tm": [it(t) for t in W.teams[ri][:3]]}


def row_arrays(ctx: V6.Ctx, W: SiteWeek, it, pcref: Dict[int, int], has_reasons: bool) -> list:
    rows = []
    for i in range(len(W.L)):
        x = W.row(ctx, i) if has_reasons else W.row_no_reason(ctx, i)
        step = B.FIX_NAMES.get(x["fix_code"], x["fix_code"]) if x["fix_code"] else None
        rows.append([x["rank"], it(x["chassis"]), it(x["model_mask"]), it(x["issue"]), it(x["chance_txt"]), it(x["reason"]) if x["reason"] is not None else -1, it(x["reading"]), it(x["fix_txt"]), it(x["team"]), it(x["status"]),
                     1 if x["status_kind"] == "good" else 0, x["issue_index"], it(step), pcref.get(i, -1)])
    return rows


def write_js(path: Path, var: str, payload) -> None:
    path.write_text(f"window.{var}=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")


# ------------------------------------------------------------------------------------------------ static files
def region_html(page_html: str, rid: str) -> str:
    m = re.search(rf'<div class="wrap" id="{rid}" style="width:\d+px">(.*)</div></main>', page_html, re.S)
    assert m, rid
    return m.group(1)


STYLE_EXTRA = """
tr[data-pc]{cursor:pointer}
.pager .mid{display:flex;align-items:center;gap:14px}
.pager input{font:inherit;width:84px;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:2px 8px}
.top select{max-width:220px}
"""

INDEX_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Orion Early Warning</title><link rel="icon" href="data:,"><link rel="stylesheet" href="assets/style.css"></head>
<body><header class="top"><span class="brand">Orion Early Warning</span><nav id="tabs"><a data-route="alerts">This week's alerts</a><a data-route="pc">One PC</a><a data-route="fleet">Fleet health</a><a data-route="results">How well it works</a></nav>
<select id="wk" aria-label="Week"></select></header>
<main class="col" id="app"></main>
<script src="data/common.js" charset="utf-8"></script><script src="assets/app.js" charset="utf-8"></script></body></html>
"""

APP_JS = r"""
(function(){
'use strict';
var C=window.ORION_COMMON, app=document.getElementById('app'), sel=document.getElementById('wk'), tabs=document.getElementById('tabs');
var cache={}, ALERTS_W=960, FLEET_W=1300;
function fmt(n){return Number(n).toLocaleString('en-US')}
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function f1(x){return x.toFixed(1)}
// ---------------------------------------------------------------- selector and address
C.weeks.forEach(function(w){var o=document.createElement('option');o.value=w.no;o.textContent=w.kind+' week '+w.no;sel.appendChild(o)});
function state(){
  var h=location.hash.replace(/^#\/?/,''), q=h.split('?'), route=q[0]||'alerts', p=new URLSearchParams(q[1]||'');
  if(['alerts','pc','fleet','results'].indexOf(route)<0) route='alerts';
  var w=parseInt(p.get('week'),10); if(!C.weeks.some(function(x){return x.no===w})) w=C.default_week;
  return {route:route, week:w, rows:parseInt(p.get('rows'),10), pc:parseInt(p.get('pc'),10)};
}
function go(route,week,extra){var s='#/'+route+'?week='+week; if(extra) s+='&'+extra; location.hash=s}
sel.addEventListener('change',function(){go(state().route,parseInt(sel.value,10))});
function chrome(st){
  sel.value=String(st.week);
  Array.prototype.forEach.call(tabs.children,function(a){var r=a.getAttribute('data-route');a.href='#/'+r+'?week='+st.week;a.className=(r===st.route)?'on':''});
}
function snap(){var r=document.querySelectorAll('.wrap');r.forEach(function(e){e.style.minHeight=''});r.forEach(function(e){e.style.minHeight=Math.ceil(e.getBoundingClientRect().height)+'px'})}
function ready(){snap();document.body.setAttribute('data-ready',String(Date.now()))}
// ---------------------------------------------------------------- data files (scripts that set a variable; no fetch)
function load(url,cb){
  if(cache[url]){cb();return}
  var s=document.createElement('script');s.src=url;s.charset='utf-8';
  s.onload=function(){cache[url]=1;cb()};s.onerror=function(){app.innerHTML='<div class="wrap" style="width:960px"><section class="card"><h2>Data file missing</h2><p class="sub">'+esc(url)+'</p></section></div>'};
  document.head.appendChild(s);
}
function region(id,inner,w){return '<div class="wrap" id="'+id+'" style="width:'+w+'px">'+inner+'</div>'}
// ---------------------------------------------------------------- page 1
function rowHtml(W,r){
  var S=W.S, s=function(i){return esc(S[i])};
  var rd=r[6]>=0?'<div style="margin-top:4px" class="mut">Reading: '+s(r[6])+'</div>':'';
  var reason=r[5]>=0?s(r[5]):'–';
  return '<tr'+(r[13]>=0?' data-pc="'+r[0]+'"':'')+'><td class="num mut" style="padding-left:4px">'+fmt(r[0])+'</td><td><b>PC '+fmt(r[0])+'</b><div class="mut">'+s(r[1])+' · '+s(r[2])+'</div></td><td><span class="pill">'+s(r[3])+'</span></td>'
    +'<td class="num"><b>'+s(r[4])+'</b></td><td>'+reason+rd+'</td><td>'+s(r[7])+'</td><td>'+s(r[8])+'</td><td><span class="st'+(r[10]?' good':'')+'">'+s(r[9])+'</span></td></tr>';
}
function renderAlerts(st,W){
  var PER=C.rows_per_page, n=W.rows.length, start=st.rows>=1?st.rows:1; if(start>n) start=n;
  start=Math.floor((start-1)/PER)*PER+1;
  var end=Math.min(start+PER-1,n), rows=W.rows.slice(start-1,end);
  var colg=C.col_widths.map(function(w){return '<col style="width:'+w+'px">'}).join(''), ths=C.cols.map(function(c){return '<th>'+c+'</th>'}).join('');
  var card='<section class="card" style="padding:14px 10px"><div style="padding:0 8px 8px"><h2>Alert list</h2><p class="sub">Top '+C.list_pct+'% list of '+W.kind.toLowerCase()+' week '+W.no+' ('+fmt(n)+' PCs), rows '+fmt(start)+'–'+fmt(end)+', ranked by the chance of a ticket in the next 7 days</p></div>'
    +'<table style="table-layout:fixed"><colgroup>'+colg+'</colgroup><thead><tr>'+ths+'</tr></thead><tbody id="rows">'+rows.map(function(r){return rowHtml(W,r)}).join('')+'</tbody></table></section>';
  var r0=rows[0], m=C.message[r0[11]];
  var step=r0[12]>=0?esc(W.S[r0[12]])+'.':C.no_step;
  var msg='<section class="card"><h2>Example alert message</h2><p class="sub">Alert for PC '+fmt(r0[0])+' (example wording)</p><div class="alertbox" style="margin-top:12px"><div style="font-weight:700;letter-spacing:.05em;color:var(--deep)">PC HEALTH ALERT</div>'
    +'<div style="font-size:19px;font-weight:700;margin:4px 0 6px">'+esc(m[0])+'</div><div>'+esc(m[1])+'</div><div style="margin-top:8px"><b>Suggested step:</b> <span>'+step+'</span></div>'
    +'<div style="margin-top:12px"><span class="btn">Show me how</span><span class="btn o">See why</span></div></div><p class="sub" style="margin-top:10px">'+esc(C.msg_footer)+'</p></section>';
  var pager='<div class="pager" id="pager"><button id="prev"'+(start<=1?' disabled':'')+'>Previous</button><span class="mid"><span id="rng">Rows '+fmt(start)+'–'+fmt(end)+' of '+fmt(n)+'</span>'
    +'<label>Go to row <input id="jump" type="number" min="1" max="'+n+'" aria-label="Row number"></label><button id="go">Go</button></span><button id="next"'+(end>=n?' disabled':'')+'>Next</button></div>';
  app.style.width=ALERTS_W+'px';
  app.innerHTML=region('r-4-7a',C.tiles+card,ALERTS_W)+pager+region('r-4-7b',msg,ALERTS_W);
  document.getElementById('prev').onclick=function(){go('alerts',st.week,'rows='+Math.max(1,start-PER))};
  document.getElementById('next').onclick=function(){go('alerts',st.week,'rows='+(start+PER))};
  var jump=document.getElementById('jump');
  function doJump(){var v=parseInt(jump.value,10); if(v>=1) go('alerts',st.week,'rows='+Math.min(v,n))}
  document.getElementById('go').onclick=doJump; jump.onkeydown=function(e){if(e.key==='Enter') doJump()};
  document.getElementById('rows').onclick=function(e){var tr=e.target.closest('tr[data-pc]'); if(tr) go('pc',st.week,'pc='+tr.getAttribute('data-pc'))};
}
// ---------------------------------------------------------------- page 2 (markup of v6 region_48a / region_48b, from the per-PC record)
function chartSvg(P,W){
  var S=W.S, vals=P.v, rep=P.rep, n=vals.length, Wd=890,H=300,L=44,R=878,T=14,Bt=52, top=P.top;
  var X=function(i){return L+i*(R-L)/(n-1)}, Y=function(v){return T+(1-v/top)*(H-T-Bt)};
  var o=['<svg viewBox="0 0 '+Wd+' '+H+'" width="100%" role="img" aria-label="'+esc(S[P.tt])+' over the last '+P.nd+' days" style="display:block;font-family:inherit">'];
  P.ticks.forEach(function(t){o.push('<line x1="'+L+'" x2="'+R+'" y1="'+f1(Y(t[0]))+'" y2="'+f1(Y(t[0]))+'" stroke="#E2E8F0"/><text x="'+(L-8)+'" y="'+f1(Y(t[0])+5)+'" text-anchor="end" font-size="15" fill="#475569">'+t[1]+'</text>')});
  var segs=[],seg=[],i;
  for(i=0;i<n;i++){if(vals[i]!==null) seg.push(i); else if(seg.length){segs.push(seg);seg=[]}}
  if(seg.length) segs.push(seg);
  segs.forEach(function(s){if(s.length>1) o.push('<polyline points="'+s.map(function(i){return f1(X(i))+','+f1(Y(vals[i]))}).join(' ')+'" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-linejoin="round"/>')});
  for(i=0;i<n;i++) if(vals[i]!==null) o.push('<circle cx="'+f1(X(i))+'" cy="'+f1(Y(vals[i]))+'" r="3" fill="#1D4ED8"/>');
  for(i=0;i<n;i++) if(rep.charAt(i)==='0') o.push('<line x1="'+f1(X(i))+'" x2="'+f1(X(i))+'" y1="'+T+'" y2="'+(H-Bt)+'" stroke="#CBD5E1" stroke-dasharray="3 4"/>');
  var pk=0; for(i=1;i<n;i++) if(vals[i]!==null && (vals[pk]===null || vals[i]>vals[pk])) pk=i;
  var ax=Math.min(Math.max(X(pk),L+45),R-45);
  o.push('<circle cx="'+f1(X(pk))+'" cy="'+f1(Y(vals[pk]))+'" r="6" fill="#fff" stroke="#B91C1C" stroke-width="2.2"/><text x="'+f1(ax)+'" y="'+f1(Math.max(Y(vals[pk])-12,16))+'" text-anchor="middle" font-size="15" font-weight="700" fill="#B91C1C">peak '+S[P.pk]+'</text>');
  o.push('<text x="'+L+'" y="'+(H-28)+'" font-size="15" fill="#475569">'+P.nd+' days ago</text><text x="'+R+'" y="'+(H-28)+'" text-anchor="end" font-size="15" fill="#475569">Friday</text>');
  o.push('<line x1="'+L+'" x2="'+(L+22)+'" y1="'+(H-8)+'" y2="'+(H-8)+'" stroke="#1D4ED8" stroke-width="2.5"/><circle cx="'+(L+11)+'" cy="'+(H-8)+'" r="3" fill="#1D4ED8"/><text x="'+(L+30)+'" y="'+(H-3)+'" font-size="15" fill="#475569">a day with a reading</text>');
  o.push('<line x1="'+(L+230)+'" x2="'+(L+230)+'" y1="'+(H-17)+'" y2="'+H+'" stroke="#94A3B8" stroke-dasharray="3 3"/><text x="'+(L+240)+'" y="'+(H-3)+'" font-size="15" fill="#475569">a day with no reading (the line is broken)</text></svg>');
  return o.join('');
}
function region48a(P,W,example){
  var S=W.S, s=function(i){return esc(S[i])}, issue=C.issues[P.i];
  var head='<section class="card" style="display:flex;justify-content:space-between;gap:12px;align-items:center"><div><h1>'+(example?'Example PC':'PC '+fmt(P.r))+'</h1><p class="sub">'+s(P.c)+' · '+s(P.m)+' · reporting on '+P.dr+' of the last '+P.nd+' days · '+P.t90+' past tickets in 90 days</p></div>'
    +'<div style="display:flex;gap:16px;align-items:center"><div><div class="mut">Likely issue</div><span style="white-space:nowrap"><span class="pill">'+esc(issue)+'</span></span></div><div><div class="mut">Chance (ranking score)</div><div style="font-size:26px;font-weight:700;color:var(--blue)">'+s(P.ch)+'</div></div>'
    +'<div><div class="mut">What happened</div><span class="st'+(P.sg?' good':'')+'" style="white-space:nowrap">'+s(P.st)+'</span></div></div></section>';
  var chart='<section class="card"><h2>'+s(P.tt)+', last '+P.nd+' days</h2><p class="sub">The reading behind the alert, one value a day; the red ring marks the highest day</p><div style="margin-top:8px">'+chartSvg(P,W)+'</div></section>';
  var why=P.why.map(function(w,i){return '<div style="padding:9px 0;border-top:'+(i===0?'0':'1px solid var(--line)')+'"><div style="font-weight:700">'+s(w[0])+'</div><div class="mut">'+s(w[1])+'</div><div class="bar" style="margin-top:5px"><i style="width:'+w[2]+'%"></i></div></div>'}).join('');
  var whyC='<section class="card"><h2>Why this PC is on the list</h2><p class="sub" style="margin-bottom:4px">Inputs that raised its chance the most</p>'+why+'</section>';
  var rows=P.chn.map(function(c){var b=(c[0]===P.i);return '<div class="row" style="grid-template-columns:118px 1fr 62px;padding:4px 0"><span'+(b?' style=font-weight:700':'')+'>'+esc(C.issues[c[0]])+'</span><div class="bar"><i style="width:'+c[2]+'%"></i></div><span class="num" style="text-align:right'+(b?';font-weight:700':'')+'">'+s(c[1])+'</span></div>'}).join('');
  var chC='<section class="card"><h2>Chance (ranking score), by issue</h2><p class="sub" style="margin-bottom:6px">Calibrated, for each of the eight issues</p>'+rows+'</section>';
  return head+chart+'<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">'+whyC+chC+'</div>';
}
function wrapText(t,n){var out=[],cur='';t.split(/\s+/).forEach(function(w){if(cur.length+w.length+1>n&&cur){out.push(cur);cur=w}else cur=(cur+' '+w).trim()});out.push(cur);return out}
function num(x){return String(x)}
function graphSvg(P,W){
  var S=W.S, f1l=P.fx.length?S[P.fx[0][0]]:C.no_fix, fl=wrapText(f1l,20), nh=Math.max(54,21*fl.length+14), mm=esc(S[P.m]), is=esc(C.issues[P.i]);
  var texts=fl.map(function(t,j){return '<text x="743" y="'+num(145-10.5*(fl.length-1)+21*j+5)+'" text-anchor="middle" font-size="15" font-weight="600" fill="#1E40AF">'+esc(t)+'</text>'}).join('');
  return '<svg viewBox="0 0 890 290" width="100%" role="img" aria-label="Graph path from this PC to the likely fix" style="display:block;font-family:inherit"><defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#64748B"/></marker></defs>'
    +'<g fill="none" stroke="#64748B" stroke-width="1.8"><path d="M150 145H290" marker-end="url(#pa)"/><path d="M80 118V70" marker-end="url(#pa)"/><path d="M80 172V220" marker-end="url(#pa)"/><path d="M510 145H600" marker-end="url(#pa)"/><path d="M168 42H400V114" marker-end="url(#pa)"/></g>'
    +'<rect x="10" y="118" width="140" height="54" rx="9" fill="#1D4ED8"/><text x="80" y="151" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">This PC</text>'
    +'<rect x="10" y="14" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="48" text-anchor="middle" font-size="15" fill="currentColor">'+mm+'</text>'
    +'<rect x="10" y="220" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="254" text-anchor="middle" font-size="15" fill="currentColor">'+is+'</text>'
    +'<rect x="290" y="114" width="220" height="62" rx="9" fill="none" stroke="#94A3B8"/><text x="400" y="141" text-anchor="middle" font-size="15" font-weight="600" fill="currentColor">Past tickets</text><text x="400" y="162" text-anchor="middle" font-size="15" fill="#64748B">this PC and model</text>'
    +'<rect x="600" y="'+num(145-nh/2)+'" width="286" height="'+nh+'" rx="9" fill="#EFF4FF" stroke="#1D4ED8"/>'+texts+'</svg>';
}
function region48b(P,W){
  var S=W.S, ords=['first choice','second','third'], steps=C.steps[P.i].map(function(t,i){return '<div class="step" style="margin-top:8px"><span class="n">'+(i+1)+'</span><div>'+esc(t)+'</div></div>'}).join('');
  var stepsC='<section class="card"><h2>Standard steps</h2><p class="sub">For the alert\'s top issue: '+esc(C.issues_full[P.i])+'</p>'+steps+'</section>';
  var fx=P.fx.map(function(f,j){return '<div class="step'+(j===0?' f':'')+'" style="margin-top:8px"><span class="n">'+(j+1)+'</span><div><b>'+esc(S[f[0]])+' (ranker\'s #'+f[1]+')</b><div class="mut">'+ords[j]+'</div></div></div>'}).join('');
  if(!P.fx.length) fx='<div class="step" style="margin-top:8px"><div>'+esc(C.no_fix_long)+'</div></div>';
  var fxC='<section class="card"><h2>Likely fix from past tickets</h2><p class="sub">Fixes from the ranker\'s top 10 that fit this issue, in the ranker\'s order</p>'+fx+'</section>';
  var tm=P.tm.map(function(t,j){return '<div style="display:flex;justify-content:space-between;padding:8px 0;border-top:'+(j===0?'0':'1px solid var(--line)')+'"><span style="font-weight:'+(j===0?700:400)+'">'+esc(S[t])+'</span><span class="mut">'+ords[j]+'</span></div>'}).join('');
  var tmC='<section class="card"><h2>Team if a ticket opens</h2><div style="margin-top:6px">'+tm+'</div></section>';
  var grC='<section class="card"><h2>How the graph found it</h2><p class="sub">Strongest path from this PC to the first fix</p><div style="margin-top:8px">'+graphSvg(P,W)+'</div></section>';
  return '<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start"><div style="display:flex;flex-direction:column;gap:14px">'+stepsC+'</div><div style="display:flex;flex-direction:column;gap:14px">'+fxC+tmC+'</div></div>'+grC;
}
function renderPC(st,W){
  var P=null, example=false, row;
  if(st.pc>=1 && W.rows[st.pc-1] && W.rows[st.pc-1][13]>=0){P=W.pcs[W.rows[st.pc-1][13]]}
  if(!P && W.example>=1){P=W.pcs[W.rows[W.example-1][13]]; example=true}
  app.style.width=ALERTS_W+'px';
  if(!P){app.innerHTML=region('r-4-8a','<section class="card"><h1>Example PC</h1><p class="sub">'+esc(W.kind==='Test'?C.no_example_test:C.no_example)+'</p></section>',ALERTS_W);return}
  app.innerHTML=region('r-4-8a',region48a(P,W,example),ALERTS_W)+region('r-4-8b',region48b(P,W),ALERTS_W);
}
// ---------------------------------------------------------------- pages 3 and 4
function renderStatic(st,which){
  app.style.width=FLEET_W+'px';
  app.innerHTML=region(which==='fleet'?'r-4-9':'r-4-10',(which==='fleet'?window.ORION_FLEET:window.ORION_RESULTS).html,FLEET_W);
}
// ---------------------------------------------------------------- router
function render(){
  var st=state(); chrome(st);
  var done=function(){chrome(st);ready()};
  document.body.removeAttribute('data-ready');
  if(st.route==='fleet'||st.route==='results'){load('data/'+st.route+'.js',function(){renderStatic(st,st.route);done()});return}
  load('data/week_'+st.week+'.js',function(){
    var W=window.ORION_WEEKS[st.week];
    if(st.route==='alerts') renderAlerts(st,W); else renderPC(st,W);
    done();
  });
}
window.addEventListener('hashchange',render);
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(render)}else render();
})();
"""

SERVE_PY = '''"""Serves this folder on http://127.0.0.1:8765/ (python serve.py [port]). Opening index.html by double-click works too; this is only for a local server."""
import http.server
import os
import socketserver
import sys

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
os.chdir(os.path.dirname(os.path.abspath(__file__)))
handler = http.server.SimpleHTTPRequestHandler
with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
    print(f"Orion Early Warning: http://127.0.0.1:{port}/   (Ctrl-C to stop)", flush=True)
    httpd.serve_forever()
'''

README = """# Orion Early Warning: dashboard site

One small static website: the four pages of the thesis dashboard (This week's alerts, One PC, Fleet health, How well it works) with a week selector for the validation weeks 11-15 and the test weeks 16-18.
Masked names only. Nothing in the folder talks to the network.

## Open it

- **Double-click `index.html`** (any current browser). The data files are scripts that set a variable, so no server is needed.
- Or run `python serve.py` in this folder (Python 3 standard library only) and open the address it prints (default http://127.0.0.1:8765/).

The folder can be copied to another machine and still works: the stylesheet, the script and all data are inside it.

## Use it

- The tabs and the week selector are at the top. The address holds the state, for example `#/alerts?week=15&rows=1971` or `#/pc?week=15&pc=1971`, so Back, Reload and links work.
- This week's alerts: Previous / Next and a box to jump to a row sit in the slim bar under the list. Click a row to open that PC on the One PC page.
- One PC with no PC chosen shows the PC picked by the thesis rule for the week (header "Example PC"). A week with no such PC says so in one line. A row whose saved data lacks the reasons or the daily readings cannot be opened (test weeks 16-18 have no saved reasons).

## Files

- `index.html`: the entry page. `assets/style.css`, `assets/app.js`: the stylesheet and the script (no numbers in it); `assets/fonts/` holds a note only (see Font).
- `data/common.js` (texts, steps, the page-1 tiles), `data/week_11.js` ... `data/week_18.js` (one list each, with the per-PC data), `data/fleet.js`, `data/results.js` (pages 3 and 4).

## Rebuild

From the project folder (reads saved files only; needs the scores of `reports/p_25b/scores/`, written by `docs/build_log/P_25B_scripts/s1_score.py`, and refuses to run when its controls did not pass):

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_site

## Font

The pages use the same font stack as the v6 dashboard and the thesis images: `Inter, system-ui, -apple-system, "Segoe UI", sans-serif`. v6 never loaded a font file: Inter is not installed on the machine that made the thesis images, so
the browser used its system UI font. No font file is copied here (the system UI font may not be redistributed, and a copy renders differently from the original), and nothing is fetched from the internet. A viewer without
Inter sees its own system font. To pin a font, put a licensed font file in `assets/fonts/` and add an `@font-face` rule to `assets/style.css`.
"""


def write_common() -> None:
    """data/common.js (texts, steps, the page-1 tiles), data/fleet.js and data/results.js (pages 3 and 4), from the saved files through the v6 code."""
    sv = V6.Saved()
    tmp = REP / "_tmp_pages"
    tmp.mkdir(exist_ok=True)
    shown: list = []
    tiles = V6.tiles_47a(sv, shown)
    V6.build_fleet_page(sv, tmp, shown)
    V6.build_results_page(sv, tmp, shown)
    fleet = region_html((tmp / "Fleet_v6.html").read_text(encoding="utf-8"), "r-4-9")
    results = region_html((tmp / "Results_v6.html").read_text(encoding="utf-8"), "r-4-10")
    shutil.rmtree(tmp)
    common = {"weeks": [{"no": n, "kind": KIND[n]} for n in sorted(KIND)], "default_week": DEFAULT_WEEK, "rows_per_page": V6.LAYOUT["rows_per_page"], "list_pct": f"{V6.LAYOUT['kept_list_pct']:g}", "tiles": tiles,
              "cols": V6.ROW_COLS, "col_widths": V6.ROW_WIDTHS, "message": {str(i): list(V6.MESSAGE[B.ISSUES[i]]) for i in range(8)}, "no_step": "Follow the standard steps for this issue.",
              "msg_footer": "If a ticket is raised anyway, the likely fix and team are already attached to it.", "issues": B.ISSUES, "issues_full": B.FULL_SHOWN, "steps": [V6.STEPS[f] for f in B.FULL_SHOWN],
              "no_fix": "No matching past fix", "no_fix_long": "No matching past fix; see the standard steps",
              "no_example": "No alert of this week meets the rule for the example PC. Click a row on This week's alerts to open a PC.",
              "no_example_test": "No example PC for this week: the rule needs the reasons of the alerts, which are saved for the validation weeks only."}
    write_js(SITE / "data" / "common.js", "ORION_COMMON", common)
    write_js(SITE / "data" / "fleet.js", "ORION_FLEET", {"html": fleet})
    write_js(SITE / "data" / "results.js", "ORION_RESULTS", {"html": results})


def write_static() -> None:
    for sub in ("assets", "assets/fonts", "data"):
        (SITE / sub).mkdir(parents=True, exist_ok=True)
    (SITE / "assets" / "style.css").write_text(V6.CSS + STYLE_EXTRA, encoding="utf-8")
    (SITE / "assets" / "app.js").write_text(APP_JS, encoding="utf-8")
    (SITE / "assets" / "fonts" / "README.txt").write_text("No font file is shipped. The pages use the font stack of the v6 dashboard (Inter, then the system UI font); see ../../README.md, section Font.\n", encoding="utf-8")
    (SITE / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (SITE / "serve.py").write_text(SERVE_PY, encoding="utf-8")
    (SITE / "README.md").write_text(README, encoding="utf-8")


# ------------------------------------------------------------------------------------------------ main
def main(argv: Optional[List[str]] = None) -> int:
    t0 = time.time()
    if argv and "--static-only" in argv:                      # rewrite index.html, assets/, serve.py and README.md only (the data files stay)
        write_static()
        write_common()
        log("static files and common data rewritten")
        return 0
    ctl = json.loads((REP / "controls.json").read_text())
    if not ctl.get("all_passed"):
        log("STOP: reports/p_25b/controls.json says a control did not pass")
        return 3
    if shutil.disk_usage(ROOT).free / 1e9 < B.MIN_FREE_GB:
        log("STOP: free disk under the floor")
        return 2
    SITE.mkdir(exist_ok=True)
    for sub in ("assets", "assets/fonts", "data"):
        (SITE / sub).mkdir(exist_ok=True)
    ctx = V6.Ctx()
    sv = V6.Saved()
    args = SimpleNamespace(cache=str(ROOT / "results" / "dashboard"), numbers=str(ROOT / "reports" / "reconcile_v1"), figures=str(ROOT / "reports" / "figures_data" / "val"))
    frames = {no: V6.week_frame(iso, args) for no, iso in VAL_NO.items()}
    lists_val = {iso: frames[no][1] for no, iso in VAL_NO.items()}
    tests = lists_test(ctx)
    mask = mask_with_test(ctx, lists_val, tests)
    chassis_of = {m: ctx.registry.loc[ctx.registry["model"] == m, "chassis_type"].value_counts().index[0] for m in mask}
    D0 = frames[15][0]
    cls_json = json.loads((SCORES / "classes.json").read_text())
    assert cls_json["fixtype"] == ctx.cls
    team_names = cls_json["team"]
    t_ix = {t: i for i, t in enumerate(D0.labels["teams"])}
    assert set(team_names) == set(D0.labels["teams"])
    teams_masked = {t: D0.teams[t_ix[t]] for t in team_names}
    from ew.dashboard import build_cache as BC
    P, _ = BC.load_population()
    P = P[P["opened"] < pd.Timestamp("2026-09-13")]
    weeks_out, per_week, info = {}, [], {}
    for no in sorted(KIND):
        tw = time.time()
        z = np.load(SCORES / f"week_{no}.npz", allow_pickle=False)
        it = V6.Interner()
        if no in VAL_NO:
            W = SiteWeek(ctx, no, frames[no], mask, chassis_of, z["fix"], z["team"], team_names, teams_masked)
            assert (z["pc_key"] == W.L["pc_key"].to_numpy(dtype=str)).all() and (z["issue"] == W.L["issue"].to_numpy()).all(), f"score file of week {no} is not in the order of the list"
            ser = load_series(ctx, W)
            recs, pcref = [], {}
            for ri, (k, series, rep) in ser.items():
                pcref[ri] = len(recs)
                recs.append(pc_record(ctx, W, ri, k, series, rep, it))
            order_refs = sorted(pcref.items())
            # the PC of the thesis rule
            ex_ri, ex_k, ex_series, ex_rep, ex_stats = V6.pick_example(ctx, W, P)
            example = None
            if ex_ri is not None:
                assert ex_ri in pcref and np.array_equal(np.nan_to_num(ser[ex_ri][1], nan=-1), np.nan_to_num(ex_series, nan=-1)) and ser[ex_ri][0] == ex_k, "the example PC's chart differs from the rule's pick"
                example = int(W.L["rank"].iloc[ex_ri])
            rows = row_arrays(ctx, W, it, pcref, True)
            n_none_reading = int(len(W.L) - len(ser))
            why_unclickable = {"no daily reading among the three saved reasons (no 43 daily values)": n_none_reading}
            week_info = {"example_rank": example, "example_stats": ex_stats}
        else:
            t = tests[no]
            L = pd.DataFrame({"pc_key": t["pc_key"], "issue": t["issue"], "rank": np.arange(1, t["n"] + 1)})
            assert (z["pc_key"] == L["pc_key"].to_numpy(dtype=str)).all() and (z["issue"] == t["issue"]).all(), f"score file of week {no} is not in the order of the list"
            L["score"] = t["chance"]
            L["model"] = t["model"]
            L["chassis"] = t["chassis_reg"]
            status = {int(rk): s for rk, s in zip(L["rank"], t["status"])}
            W = SiteWeek.__new__(SiteWeek)
            W.no, W.iso, W.D, W.L, W.status = no, None, D0, L, status
            W.ranker, W.src_word, W.mask, W.chassis_of = True, "ranker's", mask, chassis_of
            order = np.argsort(-z["fix"], axis=1, kind="stable")[:, :10]
            W.codes = [[ctx.cls[o] for o in r] for r in order]
            t3 = np.argsort(-z["team"], axis=1, kind="stable")[:, :3]
            W.teams = [[teams_masked[team_names[j]] for j in r] for r in t3]
            W.first_fix = [(V6.shown_fix(ctx, c, i) or [(None, None)])[0] for c, i in zip(W.codes, L["issue"])]
            pcref, recs, example = {}, [], None
            rows = row_arrays(ctx, W, it, pcref, False)
            why_unclickable = {"no reasons saved for test weeks (the explanation file holds validation weeks only)": int(len(L))}
            week_info = {"example_rank": None}
        w = {"no": no, "kind": KIND[no], "S": it.items, "rows": rows, "pcs": recs, "example": example if example else 0}
        # one variable per week file, collected by app.js
        p = SITE / "data" / f"week_{no}.js"
        p.write_text(f"(window.ORION_WEEKS=window.ORION_WEEKS||{{}})[{no}]=" + json.dumps(w, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
        n = len(W.L)
        typical = sum(1 for c, _ in W.first_fix if c)
        per_week.append({"week": no, "kind": KIND[no], "list_size": n, "alerts_with_a_typical_fix_shown": typical, "share_typical_fix_pct": round(100 * typical / n, 1), "alerts_pointing_to_standard_steps": n - typical,
                         "share_standard_steps_pct": round(100 * (n - typical) / n, 1), "clickable_rows": len(recs), "share_clickable_pct": round(100 * len(recs) / n, 1), "example_pc_masked": (f"PC {example:,}" if example else "none met the rule"),
                         "scoring_seconds": json.loads((REP / "scoring_info.json").read_text())["weeks"][str(no)]["scoring_seconds"], "why_rows_unclickable": json.dumps(why_unclickable), "data_file_bytes": p.stat().st_size})
        info[str(no)] = {**week_info, "build_seconds": round(time.time() - tw, 1)}
        log(f"week {no}: {n:,} rows, clickable {len(recs):,}, example {per_week[-1]['example_pc_masked']}, file {p.stat().st_size / 1e6:.2f} MB, {time.time() - tw:.0f} s")
    write_common()
    write_static()
    pd.DataFrame(per_week).to_csv(REP / "per_week.csv", index=False)
    (REP / "site_build_info.json").write_text(json.dumps({"weeks": info, "seconds": round(time.time() - t0, 1)}, indent=1, default=str))
    log(f"site written to {SITE} in {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
