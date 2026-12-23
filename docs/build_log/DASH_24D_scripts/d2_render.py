"""24-D: write the three pages (HTML, no network) of Figures 3.13, 3.14 and 3.15 into reports/dash_24d/ and the facts of the pages into reports/dash_24d/_facts.json.

    PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/DASH_24D_scripts/d2_render.py     # needs reports/dash_24d/_pick.json (d1_pick.py)

Saved results only. Main: the week-15 1% list of the saved calibrated scores (as 23-R Main_v5), fix = the saved ranker with the 9 note-only types skipped, action labels, "Chance (ranking score)", no tie footer, mixed page.
PC: the example PC of d1_pick.py, "Example PC", standard steps above the likely fix. Fleet: 23-T normal values, no posture tiles, shares of tickets per issue, hardware-model shares.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import d_common as C  # noqa: E402

B, V4, V5 = C.B, C.V4, C.V5
ROOT, OUT = C.ROOT, C.OUT
LINKS = {"Main.html": "Main_24d.html", "PC.html": "PC_24d.html", "Fleet.html": "Fleet_24d.html", "Results.html": "../reconcile_23r/dashboard_v5/Results_v5.html"}


def relink(h: str) -> str:
    for a, b in LINKS.items():
        h = h.replace(f'href="{a}"', f'href="{b}"')
    return h.replace('href="Main_v4.html"', 'href="Main_24d.html"')


def sub1(h: str, old: str, new: str, n: int = 1) -> str:
    assert h.count(old) == n, f"{old!r}: {h.count(old)} found, {n} expected"
    return h.replace(old, new)


def series_svg_24d(vals: np.ndarray, label: str) -> str:
    W, H, L, R, T, Bt = 900, 240, 48, 884, 12, 28
    ok = np.isfinite(vals)
    pct = V5._PERCENT["on"]
    lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
    if pct:
        lo, hi = 0.0, 100.0                                                          # a percentage is drawn on 0-100, never beyond
    elif hi == lo:
        lo, hi = (0.0, 1.0) if lo == 0 else (lo * 0.9, hi * 1.1)
    else:
        pad = (hi - lo) * 0.1
        lo, hi = (0.0 if lo >= 0 else lo - pad), hi + pad                                # a count or a size is never drawn below 0
    X = lambda i: L + i * (R - L) / (len(vals) - 1)
    Y = lambda v: T + (1 - (v - lo) / (hi - lo)) * (H - T - Bt)
    o = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{B.esc(label)} over the last 43 days" style="display: block; font-family: {B.FAMILY}">']
    for g in (np.linspace(0, 100, 5) if pct else np.linspace(lo, hi, 5)):
        o.append(f'<line x1="{L}" x2="{R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="#E2E8F0"/><text x="{L - 8}" y="{Y(g) + 4:.1f}" text-anchor="end" font-size="12" fill="#475569">{g:.3g}</text>')
    pts, seg = [], []
    for i, v in enumerate(vals):
        if np.isfinite(v):
            seg.append(f"{X(i):.1f},{Y(v):.1f}")
        elif seg:
            pts.append(seg); seg = []
    if seg:
        pts.append(seg)
    for s in pts:
        o.append(f'<polyline points="{" ".join(s)}" fill="none" stroke="#1D4ED8" stroke-width="2.5" stroke-linejoin="round"/>')
    last = np.flatnonzero(ok)[-1]
    o.append(f'<circle cx="{X(last):.1f}" cy="{Y(vals[last]):.1f}" r="4.5" fill="#1D4ED8"/>')
    pk = int(np.nanargmax(vals))                                                      # the peak of the plotted series, marked with its value
    pv = float(vals[pk])
    ax = min(max(X(pk), L + 40), R - 40)
    o.append(f'<circle cx="{X(pk):.1f}" cy="{Y(pv):.1f}" r="5" fill="#FFFFFF" stroke="#B91C1C" stroke-width="2"/>'
             f'<text x="{ax:.1f}" y="{max(Y(pv) - 10, 12):.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#B91C1C">peak {pv:.4g}{"%" if pct else ""}</text>')
    o.append(f'<text x="{L}" y="{H - 6}" font-size="11" fill="#475569">43 days ago</text><text x="{R}" y="{H - 6}" text-anchor="end" font-size="11" fill="#475569">Friday</text></svg>')
    return "".join(o)


# ------------------------------------------------------------------------------------------------ Main (Figure 3.13)
def build_main(cap, main_html: Path):
    D = cap["D"]
    L = D.L.reset_index(drop=True)
    status = cap["status"]
    h = main_html.read_text()
    h, n_tile = re.subn(r"a week, about ([\d,]+) h a year", r"a week; upper bound at the validation rate, about \1 h a year", h)
    assert n_tile == 1
    h = sub1(h, ">Chance</th>", ">Chance (ranking score)</th>")
    h = sub1(h, ">Likely fix</th>", ">Likely fix from past tickets</th>")
    h, n_tie = re.subn(r'  <p style="margin: 0; padding: 10px 20px 14px[^>]*>The first [\d,]+ PCs share a calibrated chance of 100%.*?</p>\n', "", h, flags=re.S)
    assert n_tie == 1, f"tie footer found {n_tie} times"
    # a mixed list: all issues, sorted by the chance (the list order), 10 rows a page
    PAGE = B.PAGE_ROWS
    issues = L["issue"].to_numpy(int)
    top = issues[:PAGE]
    pg = 0
    if len(set(top)) == 1:
        pg = next(p for p in range((len(L) + PAGE - 1) // PAGE) if len(set(issues[p * PAGE:(p + 1) * PAGE])) >= 3)
    a, b = pg * PAGE, min(len(L), (pg + 1) * PAGE)
    h = sub1(h, "iss=-1,pg=0;", f"iss=-1,pg={pg};")
    h = relink(h)
    rows = L.iloc[a:b]
    shown = [{"rank": int(r["rank"]), "issue": B.FULL_SHOWN[int(r["issue"])], "outcome": status[int(r["rank"])][1], "chance": float(r["score"])} for _, r in rows.iterrows()]
    facts = {"top_ten_issues": sorted({B.FULL_SHOWN[i] for i in top}), "page_index_zero_based": pg, "rows_shown": f"{a + 1}-{b}", "rows": shown,
             "issues_on_page": sorted({s["issue"] for s in shown}), "n_ticket_followed": sum(s["outcome"] == "Ticket followed" for s in shown), "n_other_issue": sum(s["outcome"] == "Other issue" for s in shown),
             "n_no_ticket": sum(s["outcome"] == "No ticket" for s in shown), "list_rows": len(L),
             "fix_codes_on_page": [], "issues_in_list": {B.FULL_SHOWN[int(i)]: int(c) for i, c in L["issue"].value_counts().sort_index().items()}}
    return h, facts


# ------------------------------------------------------------------------------------------------ PC (Figure 3.14)
def build_pc(cap, A, S, cls):
    D, models, status, week_label = cap["D"], cap["models"], cap["status"], cap["week_label"]
    pick = json.loads((OUT / "_pick.json").read_text())
    L = D.L.reset_index(drop=True)
    r = L.iloc[pick["row"]].copy()
    assert int(r["rank"]) == pick["rank"] and B.FULL_SHOWN[int(r["issue"])] == pick["issue"]
    k, v, nd = pick["reason_position"], np.array([np.nan if x is None else x for x in pick["series"]], dtype=float), pick["n_days_with_a_reading"]
    kidx = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
    ai = int(kidx.loc[(r["pc_key"], int(r["issue"]))])
    order = np.argsort(-S[ai], kind="stable")
    real = [int(o) for o in order if cls[o] not in V4.NON_FIX][:3]
    assert [cls[o] for o in real] == pick["ranker_real_fix_codes_top3"]
    t_ix = {t: i for i, t in enumerate(D.labels["teams"])}
    for j, o in enumerate(real, 1):
        r[f"fx_b3_{j}"] = o
    for j in (1, 2, 3):
        r[f"tm_b3_{j}"] = t_ix[A.iloc[ai][f"team{j}"]]
    D.fixes = list(cls)
    meaning = str(r[f"r{k}_meaning"])
    peak_series, peak_tile = float(np.nanmax(v)), float(r[f"r{k}_value"])
    title_ = B.reading_title(meaning)
    V5._PERCENT["on"] = "(%)" in title_
    if "highest day" in meaning:
        r[f"r{k}_value"] = peak_series
    note = "The reading behind the alert, one value a day (a gap is a day with no reading); the red ring marks the highest day"
    B.series_svg = series_svg_24d
    h = B.build_pc(D, r, models, status[int(r["rank"])], (title_, v, note), week_label, nd)
    h_, v_, t_, _ = B.plain(r[f"r{k}_meaning"], r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"]))
    det_old = B.esc(B.clean(v_ + (f" · {t_}" if t_ else "")))
    pk_txt = f"{peak_series:.4g}{'%' if V5._PERCENT['on'] else ''}"
    h = sub1(h, det_old, det_old + (" · " if det_old else "") + f"highest day on the chart: {pk_txt}") if h.count(det_old) == 1 else h.replace(det_old, det_old + (" · " if det_old else "") + f"highest day on the chart: {pk_txt}", 1)
    h = sub1(h, B.esc("Top three: this PC's own last fix, else the most common on its hardware model"), "Top three real fixes from the learned ranker on the knowledge graph (note-only types skipped)")
    rank = int(r["rank"])
    h = sub1(h, f"<title>PC {rank}</title>", "<title>Example PC</title>")
    h = sub1(h, f'>PC {rank}</h1>', ">Example PC</h1>")
    h = sub1(h, ">Chance next week</div>", ">Chance (ranking score)</div>")
    h = sub1(h, ">Chance of a ticket next week</h2>", ">Chance (ranking score), by issue</h2>")
    h = sub1(h, ">Likely fix</h2>", ">Likely fix from past tickets</h2>")
    # standard steps above the likely fix
    issue_name = B.FULL_SHOWN[int(r["issue"])]
    steps = C.STEPS[issue_name]
    items = "".join(f'<div style="display: flex; gap: 12px; align-items: flex-start; padding: 10px 14px; border: 1px solid #E2E8F0; background: #FFFFFF; border-radius: 10px">\n'
                    f'  <span style="flex: 0 0 auto; width: 24px; height: 24px; border-radius: 999px; background: #E2E8F0; color: #475569; font-size: 12px; font-weight: 700; display: flex; align-items: center; justify-content: center">{i}</span>\n'
                    f'  <div style="font-size: 14px; padding-top: 2px">{B.esc(s)}</div>\n</div>\n' for i, s in enumerate(steps, 1))
    card = B.card("Standard steps", "Standard steps", f"For the alert's top issue: {issue_name}", items)
    marker = '<section aria-label="Likely fix"'
    h = sub1(h, marker, card + "\n" + marker)
    h = relink(h)
    assert "Main.html" not in h
    # facts
    ps = {B.FULL_SHOWN[i]: float(r[f"p{i}"]) for i in range(8)}
    top3_issues = sorted(ps, key=lambda x: -ps[x])[:3]
    facts = {"rank": rank, "issue": issue_name, "reading_title": title_, "reading_meaning": meaning, "peak_on_chart": peak_series, "peak_saved_in_reason_input": peak_tile, "percent_axis": V5._PERCENT["on"],
             "fixes_shown": [C.ACTION[cls[o]] for o in real], "fix_codes_shown": [cls[o] for o in real], "teams_shown": [D.teams[int(r[f"tm_b3_{j}"])] for j in (1, 2, 3)], "alert_top3_issues": top3_issues, "chance": float(r["score"])}
    return h, facts


# ------------------------------------------------------------------------------------------------ Fleet (Figure 3.15)
def g(v: float) -> str:
    if v == 0:
        return "0"
    s = f"{v:#.3g}"
    return s[:-1] if s.endswith(".") else s


def build_fleet(week_label: str):
    N = ROOT / "reports" / "normals_23t"
    T = pd.read_csv(N / "table_3_5_normals_run1.csv").set_index("reading")
    SHOW = [("CPU use", "%"), ("Memory use", "%"), ("Free disk share", "%"), ("Orion performance score", ""), ("Uptime", " d"), ("Application crashes per day", ""), ("Driver error rows per day", ""), ("Battery health", "%")]
    SHORT = dict(zip(B.FULL, B.ISSUES))
    trs = ""
    for key, u in SHOW:
        r = T.loc[key]
        iqr = r.p75 - r.p25
        ok = r.n_before >= 30
        hl = bool(ok and abs(r.before_median - r.no_ticket_median) >= 0.25 * iqr)
        rel = (f"{SHORT[r.related_issue].split(' /')[0]}: {g(r.before_median)}{u} vs {g(r.no_ticket_median)}{u}" if ok else "too few tickets to compare")
        unusual = ("above " if r.worse == "higher" else "below ") + g(r.unusual) + u
        trs += (f'<tr style="border-top: 1px solid #E2E8F0{"; background: #EFF4FF" if hl else ""}">\n  <td style="padding: 12px 20px; font-weight: {600 if hl else 500}">{B.esc(key)}</td>\n'
                f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums">{B.esc(g(r.normal) + u)}</td>\n'
                f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums; color: #475569">{B.esc(g(r.p25) + "–" + g(r.p75) + u)}</td>\n'
                f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums">{B.esc(unusual)}</td>\n'
                f'  <td style="padding: 12px 20px; font-variant-numeric: tabular-nums; font-weight: {600 if hl else 400}; color: {"#1E40AF" if hl else "#0F172A"}">{B.esc(rel)}</td>\n</tr>\n')
    ths = "".join(f'<th style="padding: 12px {"20px" if i in (0, 4) else "8px"}; font-weight: 600">{t}</th>' for i, t in enumerate(["Reading", "Normal", "Range", "Unusual when", "Week before a ticket vs none"]))
    sub = ("Fixed sample of 50,000 PCs, weeks 8–14. Every column is the mean of the 7 days before a Saturday: normal = median, range = 25th–75th percentile, unusual = 95th (5th) percentile. "
           "Highlighted rows: the median before a ticket differs from the no-ticket median by at least a quarter of the range.")
    table = (f'<section aria-label="Normal values" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; flex: 999 1 720px; min-width: 0">\n'
             '  <div style="padding: 16px 20px; border-bottom: 1px solid #E2E8F0">\n'
             f'    <h2 style="{B.H2}">What normal looks like, and the week before a ticket</h2>\n    <p style="{B.SUB}">{B.esc(sub)}</p>\n  </div>\n'
             f'  <div style="overflow-x: auto">\n  <table style="width: 100%; border-collapse: collapse; font-size: 14px; min-width: 700px">\n    <thead><tr style="{B.THR}">{ths}</tr></thead>\n    <tbody>\n{trs}    </tbody>\n  </table>\n  </div>\n</section>')
    # side panel 1: each issue's share of the eight-issue validation tickets
    f = pd.read_csv(ROOT / "docs" / "build_log" / "FUNNEL_AND_HOURS.csv")
    f = f[(f["table"] == "per issue") & (f["basis"] == "once") & (f["scope"] == "validation W32-W36")]
    f = f[f["issue"].isin(B.FULL)].set_index("issue")
    tot = int(f["tickets"].sum())
    shares = (100 * f["tickets"] / tot).sort_values(ascending=False)
    names = dict(zip(B.FULL, B.ISSUES))
    rows = "".join(B.bar_row(names[i], float(s), f"{s:.1f}%", "112px minmax(0, 1fr) 70px") for i, s in shares.items())
    by = B.card("Share of tickets by issue", "Share of tickets by issue, validation weeks", "Each issue's share of the eight-issue tickets of validation weeks 11–15", rows, "; gap: 10px")
    # side panel 2: hardware model, shares only
    mp = pd.read_csv(ROOT / "reports" / "reconcile_23r" / "modelA_populations.csv")
    mp = mp[mp["population"].str.startswith("(a) validation")]
    pc_row = mp[mp["measure"].str.startswith("distinct PCs")].iloc[0]
    tk_row = mp[mp["measure"].str.startswith("eight-issue tickets")].iloc[0]
    a_pc, a_tk = float(pc_row["pct"]), float(tk_row["pct"])
    fmt = lambda x: f"{x:.2f}%" if x < 1 or x > 99 else f"{x:.1f}%"
    hw = ('<div style="display: flex; flex-direction: column; gap: 8px"><div style="font-size: 13px; font-weight: 600">Model A</div>'
          + B.bar_row("Share of PCs", a_pc, fmt(a_pc), "112px minmax(0, 1fr) 70px") + B.bar_row("Share of tickets", a_tk, fmt(a_tk), "112px minmax(0, 1fr) 70px")
          + '<div style="font-size: 13px; font-weight: 600; padding-top: 6px">All other models</div>'
          + B.bar_row("Share of PCs", 100 - a_pc, fmt(100 - a_pc), "112px minmax(0, 1fr) 70px") + B.bar_row("Share of tickets", 100 - a_tk, fmt(100 - a_tk), "112px minmax(0, 1fr) 70px") + "</div>")
    hwc = B.card("Hardware model", "Hardware model", "Model A is the hardware model with the most Driver reinstall tickets; validation weeks, shares only", hw, "; gap: 10px")
    import yaml
    fam = [B.clean(v["label"]) for v in yaml.safe_load((ROOT / "configs" / "mixed_families.yaml").read_text())["families"].values()]
    fam_card = B.card("Families", f"{'Twelve' if len(fam) == 12 else len(fam)} reading families watched", "Each family is compared with the PC's own usual and its model", B.chips(fam[:5] + [f"and {len(fam) - 5} more"]) if len(fam) > 5 else B.chips(fam), "; gap: 10px")
    body = (B.title_row("Fleet health", "How the PCs look in a typical week, which readings are unusual, and which of them move before a ticket.", "Weeks 8–14, one definition for every column") + "\n"
            f'<div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start">\n{table}\n<aside style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 16px">\n{by}\n{hwc}\n{fam_card}\n</aside>\n</div>')
    h = relink(B.page("Fleet", "Fleet health", week_label, body))
    facts = {"tiles_removed": ["PCs reporting on a day", "Under 10% free disk", "Unexpected restart", "Application crash", "Driver error"],
             "issue_shares_pct": {names[i]: round(float(s), 1) for i, s in shares.items()}, "issue_share_sum": round(float(shares.sum()), 1), "ticket_base_of_shares": tot,
             "model_a_share_of_pcs_pct": a_pc, "model_a_share_of_tickets_pct": a_tk, "highlighted_rows": [k for k, _ in SHOW if (lambda r: bool(r.n_before >= 30 and abs(r.before_median - r.no_ticket_median) >= 0.25 * (r.p75 - r.p25)))(T.loc[k])]}
    return h, facts


def main():
    cap, A, S, cls, main_html = C.load_week15()
    OUT.mkdir(parents=True, exist_ok=True)
    pages, facts = {}, {}
    pages["Main_24d.html"], facts["main"] = build_main(cap, main_html)
    pages["PC_24d.html"], facts["pc"] = build_pc(cap, A, S, cls)
    pages["Fleet_24d.html"], facts["fleet"] = build_fleet(cap["week_label"])
    facts["main"]["fix_codes_in_page_data"] = sorted({c for c in cls if C.ACTION.get(c) is None and c not in C.NOTE_ONLY})
    for name, h in pages.items():
        chk = C.check_text(h, name)
        facts.setdefault("text_checks", {})[name] = chk or "clean"
        (OUT / name).write_text(h)
    (OUT / "_facts.json").write_text(json.dumps(facts, indent=1, default=str))
    print(json.dumps({k: v for k, v in facts.items() if k != "main"}, indent=1, default=str))
    print(json.dumps({k: v for k, v in facts["main"].items() if k != "rows"}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
