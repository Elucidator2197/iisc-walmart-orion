"""Step 23-R: dashboard re-render (new file; build.py, build_v2.py, build_v3.py and build_v4.py are not edited).

    PYTHONPATH=src nice -n 19 python -m dashboard.build_v5 --week W36 [--pc-only | --main-only]     # reports/reconcile_23r/dashboard_v5/

What changes against v4:
  a) no fix-type label names a language (generic names for all 50 types; the note-only reasons and the "how it works" text are reworded);
  b) the Main page and the PC page use the same fix logic: the saved LTRH ranker (history-only graph), the 9 note-only types skipped, the first real fixes in the ranker's order; the team is the ranker's top teams;
  c) the example PC follows a stated rule (below), not a ticket that followed;
  d) the reading chart's axis is 0-100 for percentages and the peak is marked and equal to the peak value of the reason tile;
  e) the yearly-hours tile of the Results page reads "upper bound at the validation rate".

Example-PC rule: walk the 1% list of the last validation Saturday (2,890 alerts, in list order = highest chance first) and take the first alert whose PC had no ticket of the same issue opened or resolved in the 14 days
before the Saturday, and whose three main reasons include a daily reading that shows a clear change over its 43 days (`build.clear_change`: a step of 5+ days at twice the median, or a steady rise of 10+ days).
Reads results/dashboard (caches), results/kgh_v1/alerts_w15 (ranker scores) and, for the chosen candidates only, the daily tables through ew.direct_daily.features (a light read of a few hundred PCs).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from dashboard import build as B
from dashboard import build_v2 as V2
from dashboard import build_v4 as V4

ROOT = B.ROOT
OUT_DEFAULT = ROOT / "reports" / "reconcile_23r" / "dashboard_v5"
BANNED = re.compile(r"language|english|spanish|caption|portuguese|french|german|chinese|japanese|korean|hindi", re.I)

GENERIC_NAMES = {
    "FT01": "Single closing word", "FT02": "Short note, no fix described (disk)", "FT03": "Licence or access request fixed", "FT04": "Browser cache or stuck task cleared",
    "FT05": "Training module or service cleanup", "FT06": "Templated 'problem resolved' note", "FT07": "Survey-feedback template", "FT08": "Boot or input-device check",
    "FT09": "Registry or control value set", "FT10": "Disk storage increased", "FT11": "Peripheral or group setting changed", "FT12": "Duplicate ticket confirmation",
    "FT13": "Charging or power-button procedure", "FT14": "Password or login steps", "FT15": "Accessibility feature pack ready", "FT16": "Disk cleanup for performance",
    "FT17": "Caller closed ticket", "FT18": "Web or setting reset", "FT19": "Camera or meeting-app driver", "FT20": "Application launch or version fix",
    "FT21": "Templated follow-up note (charger)", "FT22": "Office licence or storage account", "FT23": "Headset or audio device", "FT24": "Account lock or password category",
    "FT25": "Accessibility feature reinstalled", "FT26": "Monitor or cable reconnected", "FT27": "Recovery key or login", "FT28": "Mail or meeting licence",
    "FT29": "Printer driver or printing", "FT30": "Proxy or policy login", "FT31": "Faulty charger or cable replaced", "FT32": "Templated 'worked, resolved' note",
    "FT33": "Short note, no fix described (monitor or drive)", "FT34": "Disconnected task, voice response", "FT35": "Training-course progress note", "FT36": "Optimisation or cleanup checker",
    "FT37": "Application freezing, login fix", "FT38": "Temporary-fix team note", "FT39": "Very short note, no fix described", "FT40": "Configuration change and restart (memory)",
    "FT41": "Browser proxy prompt", "FT42": "Parent ticket closed", "FT43": "Registry path change (temporary)", "FT44": "Closure wording ('provided')",
    "FT45": "Computer replacement note", "FT46": "Registry export or backup", "FT47": "Contact wording (customer)", "FT48": "Second single closing word", "FT49": "Survey template (technician)", "FT50": "Survey template (feedback)"}
# the note-only types, reasons without a language name
NON_FIX_WHY = {
    "FT02": "short notes that describe no fix (0% of its tickets map to a solution class)", "FT33": "short notes that describe no fix (11% map to a solution class)", "FT39": "very short notes that describe no fix (no solution class at all)",
    "FT06": "closing phrase: says the ticket is closed, not what was done", "FT38": "hand-off phrase: no action named; 44% map to a solution class, spread over several",
    "FT32": "closing phrase: no action named; 20% map to a solution class", "FT35": "training-platform message, not a fix; 22% map to a solution class",
    "FT12": "duplicate-ticket and chat-confirmation wording: administrative, not a fix; 46% map to a solution class",
    "FT21": "follow-up message wording: contact with the user, not a fix; 43% map to a solution class"}


def check_names() -> None:
    bad = {c: n for c, n in {**GENERIC_NAMES, **NON_FIX_WHY}.items() if BANNED.search(n)}
    assert not bad, f"a label names a language: {bad}"
    assert set(GENERIC_NAMES) == {f"FT{i:02d}" for i in range(1, 51)}


# ------------------------------------------------------------------------------------------------ the chart: axis and peak
_PERCENT = {"on": False}


def series_svg_v5(vals: np.ndarray, label: str) -> str:
    W, H, L, R, T, Bt = 900, 240, 48, 884, 12, 28
    ok = np.isfinite(vals)
    pct = _PERCENT["on"]
    lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
    if pct:
        lo, hi = 0.0, 100.0                                                          # a percentage is drawn on 0-100, never beyond
    elif hi == lo:
        lo, hi = (0.0, 1.0) if lo == 0 else (lo * 0.9, hi * 1.1)
    else:
        pad = (hi - lo) * 0.1
        lo, hi = lo - pad, hi + pad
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


# ------------------------------------------------------------------------------------------------ the example PC
def prior_ticket(P: pd.DataFrame, pc: str, issue: int, sat: pd.Timestamp) -> bool:
    """A ticket of the 8 issues about the same issue on the PC, opened or resolved in the 14 days before the Saturday."""
    t = P[(P["pc"] == pc) & P["any_target"] & P[f"t{issue}"].astype(bool)]
    a, b = sat - pd.Timedelta(days=14), sat
    return bool(((t["opened"] >= a) & (t["opened"] < b)).any() or ((t["resolved"] >= a) & (t["resolved"] < b)).any())


def pick_example(D, A_idx_of, log=B.log):
    import duckdb
    from ew.direct_daily import features as F
    from ew.dashboard import build_cache as BC
    P, _ = BC.load_population()
    P = P[P["opened"] < pd.Timestamp("2026-09-12")]
    plan = F.Plan(gap=1)
    con = duckdb.connect()
    con.execute("SET memory_limit='2GB'; SET threads=1")
    L = D.L
    stats = {"examined": 0, "same_issue_ticket_14d": 0, "no_daily_reading_in_reasons": 0, "no_clear_change": 0}
    step = 100
    for a in range(0, len(L), step):
        chunk = L.iloc[a:a + step].reset_index(drop=True)
        A = F.load_arrays(con, plan, chunk["pc_key"].to_numpy(dtype=object), D.day - pd.Timedelta(days=43), D.day - pd.Timedelta(days=1))
        for i, r in chunk.iterrows():
            stats["examined"] += 1
            if prior_ticket(P, r["pc_key"], int(r["issue"]), D.day):
                stats["same_issue_ticket_14d"] += 1
                continue
            ks = [k for k in (1, 2, 3) if r[f"r{k}_input"] in plan.src]
            if not ks:
                stats["no_daily_reading_in_reasons"] += 1
                continue
            for k in ks:
                sn, col, _ = plan.src[r[f"r{k}_input"]]
                v = A[sn][i, :, plan.cols[sn].index(col)]
                if B.clear_change(v):
                    nd = int(np.isfinite(A["telemetry"][i, :, 0]).sum()) if "telemetry" in A else 0
                    return r, k, v, nd, stats
            stats["no_clear_change"] += 1
    return None, None, None, 0, stats


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--week", default="W36")
    ap.add_argument("--cache", default=str(ROOT / "results" / "dashboard"))
    ap.add_argument("--numbers", default=str(ROOT / "reports" / "reconcile_v1"))
    ap.add_argument("--figures", default=str(ROOT / "reports" / "figures_data" / "val"))
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--main-only", action="store_true")
    ap.add_argument("--pc-only", action="store_true")
    a = ap.parse_args(argv)
    check_names()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(ROOT).free / 1e9 < V2.MIN_FREE_GB:
        B.log("STOP: free disk under the floor")
        return 2
    # (a) names without a language, in the builders' own tables
    B.FIX_NAMES.update(GENERIC_NAMES)
    V4.NON_FIX.clear()
    V4.NON_FIX.update(NON_FIX_WHY)
    V4.HOW = V4.HOW.replace("Spanish-language notes", "short notes that describe no fix").replace("learning-module notes", "training-course notes")
    assert not BANNED.search(V4.HOW) and all(not BANNED.search(v) for v in B.FIX_NAMES.values())
    captured: Dict[str, object] = {}
    orig_main = B.build_main

    def capture(D, models, status, week_label, has_page):
        captured.update(D=D, models=models, status=status, week_label=week_label)
        return orig_main(D, models, status, week_label, has_page)
    B.build_main = capture
    rc = 0
    if not a.pc_only:
        rc = V4.main(["--week", a.week, "--cache", a.cache, "--numbers", a.numbers, "--figures", a.figures, "--out", str(out)])
        src = out / "Main_v4.html"
        mh = src.read_text().replace("Main_v4.html", "Main_v5.html")
        mh, n_tile = re.subn(r"a week, about ([\d,]+) h a year", r"a week; upper bound at the validation rate, about \1 h a year", mh)
        assert n_tile == 1, f"yearly-hours text of the Main tile found {n_tile} times"
        (out / "Main_v5.html").write_text(mh)
        src.unlink()
        for p in out.glob("*.html"):
            if p.name != "Main_v5.html":
                p.write_text(p.read_text().replace("Main_v4.html", "Main_v5.html"))
        for c_ in out.glob("*_v4.csv"):
            c_.replace(out / c_.name.replace("_v4.csv", "_v5.csv"))
        for p_ in list(out.glob("PC*.html")) + [out / "fix_types_real_or_note.csv"]:       # v2's PC pages (old fix logic) and the note-word table are not part of this render
            p_.unlink(missing_ok=True)
        # (e) the yearly-hours tile of the Results page
        rp = out / "Results.html"
        h = rp.read_text()
        old = "If the validation rate holds for 52 weeks"
        assert h.count(old) == 1, f"yearly-hours subtitle found {h.count(old)} times in Results.html"
        h = h.replace(old, "Upper bound at the validation rate (the five validation weeks repeated for 52 weeks)")
        rp.write_text(h)
        (out / "Results_v5.html").write_text(h)
        B.log(f"Main_v5 and Results_v5 written to {out}; yearly-hours tile relabelled")
    if a.main_only:
        return rc
    # ---- (b)(c)(d) the PC page
    if "D" not in captured:                                                   # --pc-only: build the Main data once more without writing the page
        V4.main(["--week", a.week, "--cache", a.cache, "--numbers", a.numbers, "--figures", a.figures, "--out", str(out / "_tmp_main")])
        shutil.rmtree(out / "_tmp_main", ignore_errors=True)
    D, models, status, week_label = captured["D"], captured["models"], captured["status"], captured["week_label"]
    RES = V4.RES
    A = pd.read_parquet(RES / "alerts_w15_all_ltrh.parquet")
    S = np.load(RES / "alerts_w15_all_fix_scores.npy")
    cls = json.loads((RES / "alerts_w15_all_classes.json").read_text())["fixtype"]
    kidx = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
    r, k, v, nd, stats = pick_example(D, kidx)
    if r is None:
        B.log(f"no alert passes the rule: {stats}")
        return 3
    ai = int(kidx.loc[(r["pc_key"], int(r["issue"]))])
    order = np.argsort(-S[ai], kind="stable")
    real = [int(o) for o in order if cls[o] not in V4.NON_FIX][:3]
    place = [int(np.flatnonzero(order == o)[0]) + 1 for o in real]
    t_ix = {t: i for i, t in enumerate(D.labels["teams"])}
    r = r.copy()
    for j, o in enumerate(real, 1):
        r[f"fx_b3_{j}"] = o
    for j in (1, 2, 3):
        r[f"tm_b3_{j}"] = t_ix[A.iloc[ai][f"team{j}"]]
    D.fixes = list(cls)                                                       # the PC page shows B.FIX_NAMES[code]
    # the reason tile and the chart must show the same peak: the tile reads the saved input value, the chart the plotted series
    meaning = str(r[f"r{k}_meaning"])
    is_max = "highest day" in meaning
    peak_series, peak_tile = float(np.nanmax(v)), float(r[f"r{k}_value"])
    title_ = B.reading_title(meaning)
    _PERCENT["on"] = "(%)" in title_
    note = f"The reading behind the alert, one value a day (a gap is a day with no reading); the red ring marks the highest day"
    if is_max:
        r[f"r{k}_value"] = peak_series                                        # identical by construction; the saved value is reported below
    B.series_svg = series_svg_v5
    html = B.build_pc(D, r, models, status[int(r["rank"])], (title_, v, note), week_label, nd)
    h_, v_, t_, _ = B.plain(r[f"r{k}_meaning"], r[f"r{k}_value"], r[f"r{k}_fleet"], bool(r[f"r{k}_is_yes_no"]))
    det_old = B.esc(B.clean(v_ + (f" · {t_}" if t_ else "")))
    pk_txt = f"{peak_series:.4g}{'%' if _PERCENT['on'] else ''}"
    det_new = det_old + (" · " if det_old else "") + f"highest day on the chart: {pk_txt}"
    assert html.count(det_old) >= 1, "reason tile text not found"
    html = html.replace(det_old, det_new, 1)                                   # the tile names the same peak as the chart
    old_sub = "Top three: this PC's own last fix, else the most common on its hardware model"
    assert html.count(B.esc(old_sub)) == 1, "fix-card subtitle not found"
    html = html.replace(B.esc(old_sub), "Top three real fixes from the learned ranker on the knowledge graph (note-only types skipped)")
    html = html.replace('href="Main.html"', 'href="Main_v5.html"')
    assert not BANNED.search(re.sub(r"<[^>]+>", " ", html)), "a language word is on the PC page"
    (out / "PC_v5.html").write_text(html)
    info = {"rule": "first alert of the 1% list of the last validation Saturday (list order = highest chance first) with no same-issue ticket opened or resolved in the 14 days before, and a daily reading among its three main reasons with a clear change (build.clear_change)",
            "alerts_examined": stats["examined"] + 1, "skipped_same_issue_ticket_14d": stats["same_issue_ticket_14d"], "skipped_no_daily_reading_among_reasons": stats["no_daily_reading_in_reasons"], "skipped_no_clear_change": stats["no_clear_change"],
            "list_rank": int(r["rank"]), "on_1pct_list": bool(r["in_W"]), "issue": B.FULL_SHOWN[int(r["issue"])], "reading": title_, "reason_meaning": meaning, "reason_position": k, "chance": float(r["score"]),
            "peak_of_plotted_series": peak_series, "peak_value_saved_in_reason_input": peak_tile, "peak_difference": peak_series - peak_tile, "percent_axis_0_100": _PERCENT["on"], "days_with_a_reading_of_43": nd,
            "fixes_shown": [GENERIC_NAMES[cls[o]] for o in real], "fix_places_in_ranker_order": place, "tile_peak_shown": peak_series, "tile_statistic_saved": h_ + ": " + v_}
    (out / "pc_example_v5.json").write_text(json.dumps(info, indent=1))
    B.log(json.dumps(info, indent=1))
    return rc


if __name__ == "__main__":
    sys.exit(main())
