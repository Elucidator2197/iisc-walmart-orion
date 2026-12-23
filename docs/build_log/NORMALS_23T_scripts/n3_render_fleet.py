"""23-T: re-render the dashboard Fleet page (Figure 3.15) from the 23-T numbers. New file reports/normals_23t/Fleet_23t.html; reports/dashboard/v4/Fleet.html and src/dashboard/build.py are not touched.
Uses the page helpers of src/dashboard/build.py (same layout and styles). Run: PYTHONPATH=src .venv/bin/python docs/build_log/NORMALS_23T_scripts/n3_render_fleet.py run1
"""
import sys
from pathlib import Path

ROOT = Path("<project>")
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd  # noqa: E402
from dashboard import build as B  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "run1"
OUT = ROOT / "reports" / "normals_23t"
T = pd.read_csv(OUT / f"table_3_5_normals_{TAG}.csv").set_index("reading")
F = pd.read_csv(OUT / f"fleet_shares_{TAG}.csv").set_index("share")


def g(v: float) -> str:
    if v == 0:
        return "0"
    s = f"{v:#.3g}"
    return s[:-1] if s.endswith(".") else s


SHOW = [("CPU use", "%", "CPU use"), ("Memory use", "%", "Memory use"), ("Free disk share", "%", "Free disk share"), ("Orion performance score", "", "Orion performance score"),
        ("Uptime", " d", "Uptime"), ("Application crashes per day", "", "Application crashes per day"), ("Driver error rows per day", "", "Driver error rows per day"), ("Battery health", "%", "Battery health")]
SHORT = dict(zip(B.FULL, B.ISSUES))
trs = ""
for key, u, nice in SHOW:
    r = T.loc[key]
    iqr = r.p75 - r.p25
    ok = r.n_before >= 30
    hl = bool(ok and abs(r.before_median - r.no_ticket_median) >= 0.25 * iqr)
    rel = (f"{SHORT[r.related_issue].split(' /')[0]}: {g(r.before_median)} vs {g(r.no_ticket_median)} (n {int(r.n_before):,})" if ok else "too few tickets to compare")
    unusual = ("above " if r.worse == "higher" else "below ") + g(r.unusual) + u
    trs += (f'<tr style="border-top: 1px solid #E2E8F0{"; background: #EFF4FF" if hl else ""}">\n  <td style="padding: 12px 20px; font-weight: {600 if hl else 500}">{B.esc(nice)}</td>\n'
            f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums">{B.esc(g(r.normal) + u)}</td>\n'
            f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums; color: #475569">{B.esc(g(r.p25) + "–" + g(r.p75) + u)}</td>\n'
            f'  <td style="padding: 12px 8px; font-variant-numeric: tabular-nums">{B.esc(unusual)}</td>\n'
            f'  <td style="padding: 12px 20px; font-variant-numeric: tabular-nums; font-weight: {600 if hl else 400}; color: {"#1E40AF" if hl else "#0F172A"}">{B.esc(rel)}</td>\n</tr>\n')
ths = "".join(f'<th style="padding: 12px {"20px" if i in (0, 4) else "8px"}; font-weight: 600">{t}</th>' for i, t in enumerate(["Reading", "Normal", "Range", "Unusual when", "Week before a ticket vs none"]))
sub = ("Fixed sample of 50,000 PCs, weeks 8-14 (18 Jul-29 Aug). Every column is the mean of the 7 days before a Saturday: normal = median, range = 25th-75th percentile, unusual = 95th (5th) percentile. "
       "Highlighted rows: the median before a ticket differs from the no-ticket median by at least a quarter of the range.")
table = (f'<section aria-label="Normal values" style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; flex: 999 1 720px; min-width: 0">\n'
         '  <div style="padding: 16px 20px; border-bottom: 1px solid #E2E8F0">\n'
         f'    <h2 style="{B.H2}">What normal looks like, and the week before a ticket</h2>\n    <p style="{B.SUB}">{B.esc(sub)}</p>\n  </div>\n'
         f'  <div style="overflow-x: auto">\n  <table style="width: 100%; border-collapse: collapse; font-size: 14px; min-width: 700px">\n    <thead><tr style="{B.THR}">{ths}</tr></thead>\n    <tbody>\n{trs}    </tbody>\n  </table>\n  </div>\n</section>')
# right column: unchanged from the current page (tickets by issue, training and validation weeks; reading families)
f = pd.read_csv(B.ROOT / "docs" / "build_log" / "FUNNEL_AND_HOURS.csv")
f = f[(f["table"] == "per issue") & (f["basis"] == "once") & f["scope"].isin(["train W22-W31", "validation W32-W36"])]
gg = f.groupby("issue").agg(n=("tickets", "sum"), h=("total_hours", "sum"), w=("with_resolved_time", "sum"))
gg = gg[gg.index.isin(B.FULL)].sort_values("n", ascending=False)
names = dict(zip(B.FULL, B.ISSUES))
rows = "".join(B.bar_row(names.get(i, i), 100 * r.n / gg.n.max(), f"{int(r.n):,} · {r.h / r.w:.0f} h", "112px minmax(0, 1fr) 110px") for i, r in gg.iterrows())
by = B.card("Tickets by issue", "Tickets by issue, training and validation weeks", "Tickets of the eight issues (weeks 1-15) · mean hours per ticket", rows, "; gap: 10px")
import yaml  # noqa: E402
fam = [B.clean(v["label"]) for v in yaml.safe_load((B.ROOT / "configs" / "mixed_families.yaml").read_text())["families"].values()]
fam_card = B.card("Families", f"{'Twelve' if len(fam) == 12 else len(fam)} reading families watched", "Each family is compared with the PC's own usual and its model", B.chips(fam[:5] + [f"and {len(fam) - 5} more"]) if len(fam) > 5 else B.chips(fam), "; gap: 10px")
pc = lambda k: f"{100 * F.loc[k, 'typical']:.1f}%"
tl = B.tiles([
    B.tile("PCs reporting on a day", pc("sample PCs with a telemetry row on a given day"), "of the 50,000 sample PCs (median of 49 days)"),
    B.tile("Under 10% free disk", pc("free disk share under 10%"), "of PCs in a typical week"),
    B.tile("Unexpected restart", pc("unexpected restart (event 41)"), "of PCs in a typical week"),
    B.tile("Application crash", pc("application crash"), "of PCs in a typical week"),
    B.tile("Driver error", pc("driver error"), "of PCs in a typical week")])
body = (B.title_row("Fleet health", "How the PCs look in a typical week, which readings are unusual, and which of them move before a ticket.", "Weeks 8-14, one definition for every column (23-T)") + "\n" + tl +
        f'\n<div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start">\n{table}\n<aside style="flex: 1 1 360px; min-width: 0; display: flex; flex-direction: column; gap: 16px">\n{by}\n{fam_card}\n</aside>\n</div>')
html = B.page("Fleet", "Fleet health", "Validation week 15 · alerts for the next 7 days", body)
for p in ("Main", "PC", "Results"):                                          # sibling pages of the current dashboard set (v4), unchanged
    html = html.replace(f'href="{p}.html"', f'href="../dashboard/v4/{"Main_v4" if p == "Main" else p}.html"')
html = html.replace('href="Fleet.html"', 'href="Fleet_23t.html"')
(OUT / "Fleet_23t.html").write_text(html)
bad = [m for m in (B.KEY_RE.findall(html) + B.OS_RE.findall(html))]
print("written", len(html), "bytes; identifiers / OS names found:", bad)
