"""24-L: writes the HTML pages of Figures 3.13, 3.14, 3.15 and 4.5 into reports/dash_24l/ (no network, no dates, no names). Saved results only.
    PYTHONPATH=src .venv/bin/python docs/build_log/DASH_24L_scripts/l4_render.py   (needs l2_data.py and l3_facts.py first)"""
import html, json, math, pickle, re, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path("<project>"); OUT = ROOT / "reports" / "dash_24l"
SCR = Path("<tmp>
PD = pickle.load(open(SCR / "l24_pagedata.pkl", "rb")); rows, pc, F2 = PD["rows"], PD["pc"], PD["facts"]
F3 = json.loads((OUT / "_facts_l3.json").read_text())
esc = lambda x: html.escape(str(x), quote=True)

def sig2(v):
    v = float(v)
    if v == 0: return "0"
    d = 1 - int(math.floor(math.log10(abs(v)))); r = round(v, d)
    if abs(r) >= 100: return f"{int(round(r)):,}"
    s = f"{r:.{max(d, 0)}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s
pct2 = lambda x: "<0.01%" if x < 0.01 else sig2(x) + "%"

CSS = """
:root{--bg:#F5F8FC;--card:#fff;--line:#E2E8F0;--ink:#0F172A;--mut:#475569;--blue:#1D4ED8;--pale:#EFF4FF;--soft:#DBE7FE;--deep:#1E40AF;--green:#15803D;--greenbg:#E7F6EC;--grey:#F1F5F9}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0B1220;--card:#111A2E;--line:#25324B;--ink:#E6EDF7;--mut:#A9B6CC;--blue:#7AA2FF;--pale:#16223D;--soft:#1B2B52;--deep:#A9C2FF;--green:#6EE7A0;--greenbg:#12301F;--grey:#1A2438}}
*{box-sizing:border-box}html{font-size:15px}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.35 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{padding:16px;display:flex;flex-direction:column;gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
h1{margin:0;font-size:28px;line-height:1.15}h2{margin:0;font-size:19px;line-height:1.2}
.sub{margin:3px 0 0;color:var(--mut);font-size:15px}
.tiles{display:grid;gap:12px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;display:flex;flex-direction:column;gap:3px}
.tile.p{background:var(--blue);border-color:var(--blue);color:#fff}.tile.p .l,.tile.p .s{color:#E4ECFF}
.tile .l{color:var(--mut);font-weight:600}.tile .b{font-size:27px;font-weight:700;letter-spacing:-.01em;font-variant-numeric:tabular-nums;line-height:1.1}.tile .s{color:var(--mut)}
table{border-collapse:collapse;width:100%}th{text-align:left;font-weight:700;color:var(--mut);background:var(--grey);padding:9px 8px;vertical-align:bottom;font-size:15px}
td{padding:6px 8px;vertical-align:top;border-top:1px solid var(--line);font-size:15px}
.pill{display:inline-block;padding:2px 9px;border-radius:999px;font-weight:600;background:var(--soft);color:var(--deep);font-size:15px;line-height:1.3}
.st{display:inline-block;padding:2px 9px;border-radius:999px;font-weight:600;background:var(--grey);color:var(--mut);font-size:15px;line-height:1.3}.st.good{background:var(--greenbg);color:var(--green)}
.mut{color:var(--mut)}.num{font-variant-numeric:tabular-nums}
.bar{height:12px;background:var(--pale);border-radius:5px;overflow:hidden}.bar i{display:block;height:12px;background:var(--blue);border-radius:5px}.bar.l i{background:#93B4F5}
.row{display:grid;align-items:center;gap:10px}
.step{display:flex;gap:12px;align-items:flex-start;padding:9px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card)}
.step.f{border-color:#93B4F5;background:var(--pale)}
.n{flex:0 0 auto;width:26px;height:26px;border-radius:999px;background:var(--line);color:var(--mut);font-weight:700;display:flex;align-items:center;justify-content:center}.step.f .n{background:var(--blue);color:#fff}
.alertbox{background:var(--pale);border:1px solid var(--soft);border-radius:12px;padding:14px 16px}
.btn{display:inline-block;padding:7px 14px;border-radius:8px;font-weight:600;background:var(--blue);color:#fff;margin-right:8px}.btn.o{background:var(--card);color:var(--blue);border:1px solid #93B4F5}
"""
def page(title, width, body):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={width}"><title>{esc(title)}</title><style>{CSS}body{{width:{width}px}}</style></head>'
            f'<body><div class="wrap">{body}</div></body></html>')
def tile(label, big, sub, primary=False):
    return f'<div class="tile{" p" if primary else ""}"><span class="l">{label}</span><span class="b">{big}</span><span class="s">{sub}</span></div>'
def pill(t): return f'<span class="pill">{esc(t)}</span>'

# ================================================================= numbers
V = pd.read_parquet(ROOT / "reports/e2e_24e/_work/val_tickets.parquet"); S = V[V["scor"]]
n_sc = len(S); right3 = int(S["h3"].sum()); Fm = S[[f"t{i}" for i in range(8)]].to_numpy(); const3 = int(Fm[:, [0, 5, 4]].any(1).sum())
assert (n_sc, right3, const3) == (1346, 1143, 1021)
PY = pd.read_csv(ROOT / "reports/reconcile_v1/per_year.csv").set_index("pct_pcs")
weeks_cov = float(PY["weeks_covered"].iloc[0]); assert abs(weeks_cov - 34 / 7) < 1e-9
CH = pd.read_csv(ROOT / "reports/e2e_24e/chain_validation.csv")
def chain(pfx, share, who=None):
    r = CH[(CH["list_pct"] == share) & CH["measure"].str.startswith(pfx)]
    if who: r = r[r["method"] == who]
    assert len(r) == 1; return int(r["count"].iloc[0]), int(r["of"].iloc[0]), float(r["hours"].iloc[0])
pred1, pred5 = chain("c predicted", 1.0), chain("c predicted", 5.0)
pred_per_week = pred1[0] / weeks_cov; hours_per_week = pred1[2] / weeks_cov
LST = pd.read_csv(ROOT / "reports/reconcile_v1/lists.csv"); med = float(LST[(LST["model"] == "direct") & (LST["pct_pcs"] == 1.0)]["median_days_warning"].iloc[0])
NUM = {"predicted_per_week": pred_per_week, "hours_per_week": hours_per_week, "median_days": med, "right3": right3, "const3": const3, "right3_pct": 100 * right3 / n_sc, "const3_pct": 100 * const3 / n_sc}

# ================================================================= Figure 3.13
def fig313():
    t = "".join([tile("Tickets predicted ahead", f"About {sig2(round(pred_per_week))}", "a week, at the validation rate"),
                 tile("Ticket hours of predicted tickets", f"About {sig2(hours_per_week)} h", "a week; upper bound"),
                 tile("Median warning", f"{int(med)} days", "before the ticket is raised"),
                 tile("Right issue in top 3", f"{sig2(NUM['right3_pct'])}%", f"of all 1,346 scorable tickets, against {sig2(NUM['const3_pct'])}% for always naming the three most common issues", True)])
    tiles = f'<div class="tiles" style="grid-template-columns:repeat(4,1fr)">{t}</div>'
    trs = ""
    for x in rows:
        stc = " good" if x["status_kind"] == "good" else ""
        rd = f'<div style="margin-top:4px" class="mut">Reading: {esc(x["reading"])}</div>' if x["reading"] else ""
        trs += (f'<tr><td class="num mut" style="padding-left:4px">{x["rank"]:,}</td><td><b>PC {x["rank"]:,}</b><div class="mut">{esc(x["chassis"])} · {esc(x["model_mask"])}</div></td><td>{pill(x["issue"])}</td>'
                f'<td class="num"><b>{x["chance_txt"]}</b></td><td>{esc(x["reason"])}{rd}</td><td>{esc(x["fix_txt"])}</td><td>{esc(x["team"])}</td><td><span class="st{stc}">{esc(x["status"])}</span></td></tr>')
    cols = ["#", "PC", "Likely issue", "Chance (ranking score)", "Main reason", "Likely fix from past tickets", "Likely team", "What happened"]
    widths = [46, 112, 84, 80, 206, 204, 62, 96]
    colg = "".join(f'<col style="width:{w}px">' for w in widths)
    ths = "".join(f"<th>{c}</th>" for c in cols)
    card = (f'<section class="card" style="padding:14px 10px"><div style="padding:0 8px 8px"><h2>Alert list</h2><p class="sub">Top 1% list of validation week 15 (2,890 PCs), rows 1,971–1,980, ranked by the chance of a ticket in the next 7 days</p></div>'
            f'<table style="table-layout:fixed"><colgroup>{colg}</colgroup><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></section>')
    return tiles, card

def user_panel():
    x = rows[0]
    issue_txt = {"Disk space": ("The disk on your PC may be running out of space.", "PCs in this state often slow down or fail to update before a ticket is raised."),
                 "Driver reinstall": ("A driver on your PC may need to be reinstalled.", "PCs in this state often show driver errors before a device stops working."),
                 "Slow": ("Your PC may be getting slow.", "PCs in this state often become unresponsive before a ticket is raised.")}[x["issue"]]
    step = x["fix_txt"].split(" (ranker's")[0] if x["fix_code"] else "Follow the standard steps for this issue."
    return (f'<section class="card"><h2>What the user receives</h2><p class="sub">Alert for PC {x["rank"]:,} (example wording)</p>'
            f'<div class="alertbox" style="margin-top:12px"><div style="font-weight:700;letter-spacing:.05em;color:var(--deep)">PC HEALTH ALERT</div>'
            f'<div style="font-size:19px;font-weight:700;margin:4px 0 6px">{esc(issue_txt[0])}</div><div>{esc(issue_txt[1])}</div>'
            f'<div style="margin-top:8px"><b>Suggested step:</b> {esc(step)}.</div><div style="margin-top:12px"><span class="btn">Show me how</span><span class="btn o">See why</span></div></div>'
            f'<p class="sub" style="margin-top:10px">If a ticket is raised anyway, the likely fix and team are already attached to it.</p></section>')

# ================================================================= Figure 3.14
def chart_svg():
    vals = np.array([np.nan if v is None else v for v in pc["series"]], float); rep = np.array(pc["reporting_mask"])
    W, H, L, R, T, Bt = 890, 300, 44, 878, 14, 52
    top = 20.0 if np.nanmax(vals) > 15 else 15.0
    X = lambda i: L + i * (R - L) / (len(vals) - 1); Y = lambda v: T + (1 - v / top) * (H - T - Bt)
    o = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(pc["chart_title"])} over the last 43 days" style="display:block;font-family:inherit">']
    for g in range(0, int(top) + 1, 5):
        o.append(f'<line x1="{L}" x2="{R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="#E2E8F0"/><text x="{L - 8}" y="{Y(g) + 5:.1f}" text-anchor="end" font-size="15" fill="#475569">{g}</text>')
    seg = []
    segs = []
    for i, v in enumerate(vals):
        if np.isfinite(v): seg.append(i)
        else:
            if seg: segs.append(seg); seg = []
    if seg: segs.append(seg)
    for s in segs:
        if len(s) > 1: o.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(vals[i]):.1f}" for i in s)}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-linejoin="round"/>')
    for i in np.flatnonzero(np.isfinite(vals)): o.append(f'<circle cx="{X(i):.1f}" cy="{Y(vals[i]):.1f}" r="3" fill="#1D4ED8"/>')
    for i in np.flatnonzero(~rep): o.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{T}" y2="{H - Bt}" stroke="#CBD5E1" stroke-dasharray="3 4"/>')
    pk = int(np.nanargmax(vals)); ax = min(max(X(pk), L + 45), R - 45)
    o.append(f'<circle cx="{X(pk):.1f}" cy="{Y(vals[pk]):.1f}" r="6" fill="#fff" stroke="#B91C1C" stroke-width="2.2"/><text x="{ax:.1f}" y="{max(Y(vals[pk]) - 12, 16):.1f}" text-anchor="middle" font-size="15" font-weight="700" fill="#B91C1C">peak {sig2(vals[pk])}</text>')
    o.append(f'<text x="{L}" y="{H - 28}" font-size="15" fill="#475569">43 days ago</text><text x="{R}" y="{H - 28}" text-anchor="end" font-size="15" fill="#475569">Friday</text>')
    o.append(f'<line x1="{L}" x2="{L + 22}" y1="{H - 8}" y2="{H - 8}" stroke="#1D4ED8" stroke-width="2.5"/><circle cx="{L + 11}" cy="{H - 8}" r="3" fill="#1D4ED8"/><text x="{L + 30}" y="{H - 3}" font-size="15" fill="#475569">a day with a reading</text>')
    o.append(f'<line x1="{L + 230}" x2="{L + 230}" y1="{H - 17}" y2="{H}" stroke="#94A3B8" stroke-dasharray="3 3"/><text x="{L + 240}" y="{H - 3}" font-size="15" fill="#475569">a day with no reading (the line is broken)</text></svg>')
    return "".join(o)

def fig314a():
    head = (f'<section class="card" style="display:flex;justify-content:space-between;gap:12px;align-items:center"><div><h1>Example PC</h1><p class="sub">{esc(pc["chassis"])} · {esc(pc["model_mask"])} · reporting on {pc["days_with_reading"]} of the last {pc["n_days"]} days · {pc["tickets_90d"]} past tickets in 90 days</p></div>'
            f'<div style="display:flex;gap:16px;align-items:center"><div><div class="mut">Likely issue</div><span style="white-space:nowrap">{pill(pc["issue"])}</span></div><div><div class="mut">Chance (ranking score)</div><div style="font-size:26px;font-weight:700;color:var(--blue)">{pc["chance_txt"]}</div></div>'
            f'<div><div class="mut">What happened</div><span class="st good" style="white-space:nowrap">{esc(pc["status"])}</span></div></div></section>')
    chart = f'<section class="card"><h2>{esc(pc["chart_title"])}, last 43 days</h2><p class="sub">The reading behind the alert, one value a day; the red ring marks the highest day</p><div style="margin-top:8px">{chart_svg()}</div></section>'
    mx = 1.0
    why = "".join(f'<div style="padding:9px 0;border-top:{"0" if i == 0 else "1px solid var(--line)"}"><div style="font-weight:700">{esc(w["head"])}</div><div class="mut">{esc(w["detail"])}</div><div class="bar" style="margin-top:5px"><i style="width:{100 * w["bar"]:.0f}%"></i></div></div>' for i, w in enumerate(pc["why"]))
    why_c = f'<section class="card"><h2>Why this PC is on the list</h2><p class="sub" style="margin-bottom:4px">Inputs that raised its chance the most</p>{why}</section>'
    ch = pc["issue_chance_raw"]; order = sorted(ch, key=lambda k: -ch[k])
    rows_ = "".join(f'<div class="row" style="grid-template-columns:118px 1fr 62px;padding:4px 0"><span{" style=font-weight:700" if k == pc["issue"] else ""}>{esc(k)}</span><div class="bar"><i style="width:{min(100, ch[k] / 0.04 * 100):.1f}%"></i></div><span class="num" style="text-align:right{";font-weight:700" if k == pc["issue"] else ""}">{pct2(100 * ch[k])}</span></div>' for k in order)
    ch_c = f'<section class="card"><h2>Chance (ranking score), by issue</h2><p class="sub" style="margin-bottom:6px">Calibrated, for each of the eight issues</p>{rows_}</section>'
    return head + chart + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">{why_c}{ch_c}</div>'

def graph_svg():
    f1 = pc["fixes"][0]["label"] if pc["fixes"] else "No matching past fix"
    def wrap(t, n):
        out, cur = [], ""
        for w in t.split():
            if len(cur) + len(w) + 1 > n and cur: out.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        return out + [cur]
    fl = wrap(f1, 20); nh = max(54, 21 * len(fl) + 14)
    o = ['<svg viewBox="0 0 890 290" width="100%" role="img" aria-label="Graph path from this PC to the likely fix" style="display:block;font-family:inherit"><defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#64748B"/></marker></defs>',
         '<g fill="none" stroke="#64748B" stroke-width="1.8"><path d="M150 145H290" marker-end="url(#pa)"/><path d="M80 118V70" marker-end="url(#pa)"/><path d="M80 172V220" marker-end="url(#pa)"/><path d="M510 145H600" marker-end="url(#pa)"/><path d="M168 42H400V114" marker-end="url(#pa)"/></g>',
         '<rect x="10" y="118" width="140" height="54" rx="9" fill="#1D4ED8"/><text x="80" y="151" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">This PC</text>',
         f'<rect x="10" y="14" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="48" text-anchor="middle" font-size="15" fill="currentColor">{esc(pc["model_mask"])}</text>',
         f'<rect x="10" y="220" width="158" height="56" rx="9" fill="none" stroke="#94A3B8"/><text x="89" y="254" text-anchor="middle" font-size="15" fill="currentColor">{esc(pc["issue"])}</text>',
         '<rect x="290" y="114" width="220" height="62" rx="9" fill="none" stroke="#94A3B8"/><text x="400" y="141" text-anchor="middle" font-size="15" font-weight="600" fill="currentColor">Past tickets</text><text x="400" y="162" text-anchor="middle" font-size="15" fill="#64748B">this PC and model</text>',
         f'<rect x="600" y="{145 - nh / 2:g}" width="286" height="{nh}" rx="9" fill="#EFF4FF" stroke="#1D4ED8"/>' + "".join(f'<text x="743" y="{145 - 10.5 * (len(fl) - 1) + 21 * j + 5:g}" text-anchor="middle" font-size="15" font-weight="600" fill="#1E40AF">{esc(t)}</text>' for j, t in enumerate(fl)), '</svg>']
    return "".join(o)

def fig314b():
    steps = "".join(f'<div class="step" style="margin-top:8px"><span class="n">{i}</span><div>{esc(s)}</div></div>' for i, s in enumerate(pc["steps"], 1))
    steps_c = f'<section class="card"><h2>Standard steps</h2><p class="sub">For the alert\'s top issue: {esc(pc["issue_full"])}</p>{steps}</section>'
    ords = ["first choice", "second", "third"]
    fx = "".join(f'<div class="step{" f" if j == 0 else ""}" style="margin-top:8px"><span class="n">{j + 1}</span><div><b>{esc(f["label"])} (ranker\'s #{f["place"]})</b><div class="mut">{ords[j]}</div></div></div>' for j, f in enumerate(pc["fixes"]))
    fx_c = f'<section class="card"><h2>Likely fix from past tickets</h2><p class="sub">Fixes from the ranker\'s top 10 that fit this issue, in the ranker\'s order</p>{fx}</section>'
    tm = "".join(f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-top:{"0" if j == 0 else "1px solid var(--line)"}"><span style="font-weight:{700 if j == 0 else 400}">{esc(t)}</span><span class="mut">{ords[j]}</span></div>' for j, t in enumerate(pc["teams"]))
    tm_c = f'<section class="card"><h2>Team if a ticket opens</h2><div style="margin-top:6px">{tm}</div></section>'
    gr_c = f'<section class="card"><h2>How the graph found it</h2><p class="sub">Strongest path from this PC to the first fix</p><div style="margin-top:8px">{graph_svg()}</div></section>'
    return f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start"><div style="display:flex;flex-direction:column;gap:14px">{steps_c}</div><div style="display:flex;flex-direction:column;gap:14px">{fx_c}{tm_c}</div></div>' + gr_c

# ================================================================= Figure 3.15
def fig315():
    N = ROOT / "reports" / "normals_23t"; T = pd.read_csv(N / "table_3_5_normals_run1.csv").set_index("reading")
    SHOW = [("CPU use", "%"), ("Memory use", "%"), ("Free disk share", "%"), ("Orion performance score", ""), ("Uptime", " days"), ("Application crashes per day", ""), ("Driver error rows per day", ""), ("Battery health", "%")]
    short = {"Slow / unresponsive": "Slow", "Freezing / hanging": "Freezing", "Crash / blue screen / restart": "Crash", "Boot / power": "Boot", "Disk space / storage": "Disk space", "Driver reinstall": "Driver reinstall", "Wi-Fi": "Wi-Fi", "Battery / charger": "Battery"}
    trs = ""
    for key, u in SHOW:
        r = T.loc[key]; iqr = r.p75 - r.p25; ok = r.n_before >= 30; hl = bool(ok and abs(r.before_median - r.no_ticket_median) >= 0.25 * iqr)
        rel = f"{short[r.related_issue]}: {sig2(r.before_median)}{u} vs {sig2(r.no_ticket_median)}{u}" if ok else "too few tickets to compare"
        un = ("above " if r.worse == "higher" else "below ") + sig2(r.unusual) + u
        trs += (f'<tr style="{"background:var(--pale)" if hl else ""}"><td style="font-weight:{700 if hl else 500}">{esc(key)}</td><td class="num">{sig2(r.normal)}{u}</td><td class="num mut">{sig2(r.p25)}–{sig2(r.p75)}{u}</td><td class="num">{un}</td><td class="num" style="font-weight:{700 if hl else 400};color:{"var(--deep)" if hl else "inherit"}">{esc(rel)}</td></tr>')
    ths = "".join(f"<th>{t}</th>" for t in ["Reading", "Normal", "Range", "Unusual when", "Week before a ticket vs none"])
    left = (f'<section class="card" style="padding:14px 10px;flex:1 1 auto;min-width:0"><div style="padding:0 8px 8px"><h2>Normal values of the main readings (a subset of Table 3.5)</h2><p class="sub">Fixed sample of 50,000 PCs, weeks 8–14. Each value is the mean of the 7 days before a Saturday: normal = median, range = 25th–75th percentile, unusual = 95th (5th) percentile. Highlighted rows: the median before a ticket differs from the no-ticket median by at least a quarter of the range.</p></div>'
            f'<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></section>')
    fi = F3["fig315"]; shares = fi["first_issue_counts"]
    bars = "".join(f'<div class="row" style="grid-template-columns:140px 1fr 50px;padding:7px 0"><span>{esc(short.get({"Crash / unexpected restart":"Crash / blue screen / restart"}.get(k, k), k))}</span><div class="bar" style="height:14px"><i style="height:14px;width:{100 * v / 1346 / 0.5 * 100 / 100:.1f}%"></i></div><span class="num" style="text-align:right">{sig2(100 * v / 1346)}%</span></div>'
                   for k, v in sorted(shares.items(), key=lambda kv: -kv[1]))
    by = f'<section class="card" style="flex:0 0 440px"><h2>Tickets by first issue</h2><p class="sub" style="margin-bottom:6px">Share of 1,346 scorable validation tickets</p>{bars}</section>'
    def hw(label, n, d):
        sh = 100 * n / d
        return (f'<div><div style="display:flex;justify-content:space-between;gap:8px"><span>{label}</span><b class="num">{sig2(sh)}%</b></div><div class="bar" style="margin:5px 0 3px"><i style="width:{max(sh, 0.6):.1f}%"></i></div><div class="mut num">{n:,} of {d:,}</div></div>')
    hwc = (f'<section class="card"><h2>Hardware model X</h2><p class="sub" style="margin-bottom:10px">The model with the most Driver reinstall tickets; validation weeks</p><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:28px">'
           + hw("Share of scored PCs", fi["X_pcs"], fi["scored_pcs"]) + hw("Share of the 1,346 scorable tickets", fi["X_scorable"], 1346) + hw("Share of the 225 scorable Driver reinstall tickets (by first issue)", fi["X_driver_first"], fi["driver_first"]) + '</div></section>')
    return f'<div style="display:flex;gap:14px;align-items:stretch">{left}{by}</div>{hwc}', {"X_pcs": fi["X_pcs"], "scored": fi["scored_pcs"]}

# ================================================================= Figure 4.5
def fig45():
    f0 = lambda x: f"{x:,.0f}"
    base_h = float(S["hours"].fillna(0).sum()); assert (len(S), round(base_h)) == (1346, 107866)
    Vv = {s: dict(pred=chain("c predicted", s), fix=chain("e1 right fix in top 3", s, "ranker"), team=chain("f1 right team in top 3", s, "ranker")) for s in (1.0, 5.0)}
    assert [Vv[1.0][k][0] for k in ("pred", "fix", "team")] == [341, 225, 332] and [Vv[5.0][k][0] for k in ("pred", "fix", "team")] == [561, 303, 486]
    def cell(s, key, dark):
        n, of, hr = Vv[s][key]
        return (f'<div class="row" style="grid-template-columns:78px 1fr;gap:8px"><div class="bar{"" if dark else " l"}"><i style="width:{100 * n / 1346:.1f}%"></i></div><span class="num"><b>{n:,}</b> <span class="mut">· {f0(hr)} h</span></span></div>')
    full = f'<div class="row" style="grid-template-columns:78px 1fr;gap:8px"><div class="bar"><i style="width:100%"></i></div><span class="num"><b>1,346</b> <span class="mut">· {f0(base_h)} h</span></span></div>'
    G = "grid-template-columns:130px 1fr 1fr;gap:10px"
    steps = [("Scorable tickets", full, full.replace('class="bar"', 'class="bar l"')), ("Predicted with the right issue", cell(1.0, "pred", True), cell(5.0, "pred", False)), ("Also the right fix", cell(1.0, "fix", True), cell(5.0, "fix", False)), ("Also the right team", cell(1.0, "team", True), cell(5.0, "team", False))]
    body = f'<div class="row mut" style="{G};font-weight:700"><span>Step</span><span>Top 1% list</span><span>Top 5% list</span></div>' + "".join(f'<div class="row" style="{G};padding:8px 0;border-top:1px solid var(--line)"><b>{l}</b>{a}{b}</div>' for l, a, b in steps)
    ch = (f'<section class="card"><h2>From the list to the issue, the fix and the team</h2><p class="sub">Validation weeks · tickets out of 1,346 scorable tickets · hours are an upper bound</p><div style="margin-top:8px">{body}</div>'
          f'<p class="sub" style="margin-top:8px">Hours are the full hours of the tickets, not hours saved. Fix and team are each counted among the tickets predicted on that list; both are named in the top three.</p></section>')
    # per-year panel with the 0.1% list
    dvm = pd.read_csv(ROOT / "reports/reconcile_v1/direct_vs_mixed.csv")
    h01 = float(dvm[(dvm["measure"] == "predicted, 0.1% list") & (dvm["unit"] == "hours")]["direct"].iloc[0])
    per_year = {0.1: h01 / weeks_cov * 52, **{s: float(PY.loc[s, "hours_per_year_52_weeks"]) for s in (0.25, 1.0, 5.0)}}
    r50 = lambda x: round(x / 50) * 50
    py = "".join(f'<div class="row" style="grid-template-columns:1fr auto;padding:8px 0;border-top:{"0" if i == 0 else "1px solid var(--line)"}"><span{" style=font-weight:700" if s == 1.0 else ""}>Top {s:g}%</span><b class="num"{" style=color:var(--blue)" if s == 1.0 else ""}>{f0(r50(per_year[s]))} h</b></div>' for i, s in enumerate((0.1, 0.25, 1.0, 5.0)))
    py_c = f'<section class="card"><h2>Ticket hours predicted ahead, per year</h2><p class="sub">Upper bound at the validation rate (the validation weeks repeated for 52 weeks)</p><div style="margin-top:6px">{py}</div></section>'
    # direct against mixed, paired
    def get(measure, unit):
        r = dvm[(dvm["measure"] == measure) & (dvm["unit"] == unit)].iloc[0]; return float(r["direct"]), float(r["mixed"]), float(r["difference"]), float(r["diff_lo"]), float(r["diff_hi"])
    spec = [("Right issue in top 3", "right issue in top 3", "tickets")] + [(f"Tickets, {s}% list", f"predicted, {s}% list", "tickets") for s in ("0.1", "0.25", "1", "5")] + [(f"Hours, {s}% list", f"predicted, {s}% list", "hours") for s in ("0.1", "0.25", "1", "5")]
    trs, sig_info = "", []
    for lab, m, u in spec:
        d, mx, diff, lo, hi = get(m, u); sig = (lo > 0) or (hi < 0)
        bd, bm = (sig and d > mx), (sig and mx > d)
        cd = f'<b style="color:var(--blue)">{d:,.0f}</b>' if bd else f"{d:,.0f}"; cm = f'<b style="color:var(--blue)">{mx:,.0f}</b>' if bm else f"{mx:,.0f}"
        note = f'{"direct" if d > mx else "mixed"} larger by {abs(diff):,.0f} ({min(abs(lo), abs(hi)):,.0f} to {max(abs(lo), abs(hi)):,.0f})' if sig else '<span class="mut">not significant</span>'
        sig_info.append({"measure": lab, "direct": d, "mixed": mx, "diff": diff, "lo": lo, "hi": hi, "significant": bool(sig)})
        trs += f'<tr><td>{lab}</td><td class="num" style="text-align:right">{cd}</td><td class="num" style="text-align:right">{cm}</td><td class="num">{note}</td></tr>'
    dm_c = (f'<section class="card" style="padding:14px 10px"><div style="padding:0 8px 6px"><h2>Direct against mixed design</h2><p class="sub">Tickets and hours predicted ahead, validation weeks. The larger value is in bold only where the paired difference is significant (its interval excludes zero)</p></div>'
            f'<table><thead><tr><th>Measure</th><th style="text-align:right">Direct</th><th style="text-align:right">Mixed</th><th>Paired difference (95% interval)</th></tr></thead><tbody>{trs}</tbody></table></section>')
    return f'<div style="display:flex;gap:14px;align-items:flex-start"><div style="flex:0 0 640px;display:flex;flex-direction:column;gap:14px">{ch}{py_c}</div><div style="flex:1 1 auto;min-width:0">{dm_c}</div></div>', {"per_year": per_year, "paired": sig_info}

# ================================================================= write
tiles, table = fig313()
pages = {
    "fig_3_13a_alert_list.html": ("Alert list", 960, tiles + table),
    "fig_3_13b_what_the_user_receives.html": ("What the user receives", 960, user_panel()),
    "fig_3_14a_example_pc.html": ("Example PC", 960, fig314a()),
    "fig_3_14b_example_pc.html": ("Example PC, fix and team", 960, fig314b()),
}
b315, f315 = fig315(); b45, f45 = fig45()
pages["fig_3_15_fleet.html"] = ("Fleet health", 1300, b315)
pages["fig_4_5_results.html"] = ("How well it works", 1300, b45)
for name, (t, w, b) in pages.items():
    (OUT / name).write_text(page(t, w, b))
(OUT / "_facts_l4.json").write_text(json.dumps({"numbers": NUM, "fig45": f45, "fig315": f315}, indent=1, default=str))
print(json.dumps({"numbers": NUM, "fig45": f45}, indent=1, default=str)[:3500])
