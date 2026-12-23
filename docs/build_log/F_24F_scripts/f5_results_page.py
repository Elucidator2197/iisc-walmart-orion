"""24-F item 5: Figure 4.5 (results page), saved validation results only. Starts from the saved HTML of the earlier results page (reports/reconcile_23r/dashboard_v5/Results_v5.html, read only) and
(1) removes every 'random' wording and the x-random figures, (2) removes the 'by issue' panel and the fix-share panel and the two given-the-issue tiles (right fix 55%, right team first 82.8%),
(3) adds the end-to-end chain for the 1% and 5% lists from reports/e2e_24e/chain_validation.csv (scorable -> predicted -> right fix -> right team, with hours, 'upper bound'), (4) keeps the
direct-against-mixed and yearly-hours panels untouched. Output: reports/dash_24f/Results_24f.html and fig_4_5_results.png (headless Chrome, width 1440, deviceScaleFactor 2).
Run: .venv/bin/python docs/build_log/F_24F_scripts/f5_results_page.py"""
import re, subprocess, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "reports" / "dash_24f"; OUT.mkdir(exist_ok=True)
SCR = Path("<tmp>
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
h = (ROOT / "reports/reconcile_23r/dashboard_v5/Results_v5.html").read_text()

# ---------------------------------------------------------------- numbers (saved files only)
C = pd.read_csv(ROOT / "reports/e2e_24e/chain_validation.csv")
X = pd.read_parquet(ROOT / "reports/e2e_24e/_work/val_tickets.parquet")
sc = X["scor"].to_numpy()
base_n, base_h = int(sc.sum()), float(X.loc[sc, "hours"].fillna(0).sum())
assert (base_n, round(base_h)) == (1346, 107866)

def get(pfx, share, who=None):
    r = C[(C["list_pct"] == share) & C["measure"].str.startswith(pfx)]
    if who:
        r = r[r["method"] == who]
    assert len(r) == 1, (pfx, share, who, len(r))
    return int(r["count"].iloc[0]), int(r["of"].iloc[0]), float(r["hours"].iloc[0])
V = {}
for s in (1.0, 5.0):
    V[s] = dict(pred=get("c predicted", s), fix=get("e1 right fix in top 3", s, "ranker"), team=get("f1 right team in top 3", s, "ranker"))
assert [V[1.0][k][0] for k in ("pred", "fix", "team")] == [341, 225, 332] and [V[5.0][k][0] for k in ("pred", "fix", "team")] == [561, 303, 486]
assert V[1.0]["pred"][1] == V[5.0]["pred"][1] == 1346 and V[1.0]["fix"][1] == V[1.0]["team"][1] == 341 and V[5.0]["fix"][1] == V[5.0]["team"][1] == 561
f0 = lambda x: f"{x:,.0f}"

# ---------------------------------------------------------------- 1. tiles
def tile(label, big, sub, dark=False):
    bg, bd, lc, vc, sc_ = ("#1D4ED8", "#1D4ED8", "#DCE6FF", "#FFFFFF", "#DCE6FF") if dark else ("#FFFFFF", "#E2E8F0", "#475569", "#0B2545", "#475569")
    return (f'  <div style="background: {bg}; border: 1px solid {bd}; border-radius: 12px; padding: 18px 20px; display: flex; flex-direction: column; gap: 6px">\n'
            f'    <span style="font-size: 13px; color: {lc}; font-weight: 500">{label}</span>\n'
            f'    <span style="font-size: 30px; font-weight: 700; color: {vc}; font-variant-numeric: tabular-nums; letter-spacing: -0.01em">{big}</span>\n'
            f'    <span style="font-size: 12px; color: {sc_}">{sub}</span>\n  </div>\n')
old_tiles = re.search(r'<section aria-label="Key numbers"[^>]*>\n(.*?)</section>\n', h, re.S)
med = re.search(r'Median warning</span>\s*<span[^>]*>([^<]+)</span>', h).group(1)
tiles = (tile("Right issue in top 3", f"{100 * 1143 / base_n:.0f}%", f"1,143 of {base_n:,} tickets", True)
         + tile("Tickets predicted, 1% list", f"{100 * V[1.0]['pred'][0] / base_n:.1f}%", f"{V[1.0]['pred'][0]} of {base_n:,}")
         + tile("Tickets predicted, 5% list", f"{100 * V[5.0]['pred'][0] / base_n:.1f}%", f"{V[5.0]['pred'][0]} of {base_n:,}")
         + tile("Median warning", med, "before the ticket is raised"))
assert "1,143 of 1,346" in old_tiles.group(1) and "341 of 1,346" in old_tiles.group(1)
h = h.replace(old_tiles.group(1), tiles)

# ---------------------------------------------------------------- 2. list-size panel without the random wording
h, n1 = re.subn(r"(\d+\.\d%) · (\d+) · \d+×", r"\1 · \2", h); assert n1 == 4, n1
h = h.replace("Share of all tickets · count · times better than a random list", "Share of all tickets · count"); assert "random" not in h.split("Direct against mixed")[0]

# ---------------------------------------------------------------- 3. drop 'by issue' and 'fix and team' panels, add the chain panel
def cut(h, label, nxt):
    i = h.index(f'<section aria-label="{label}"'); j = h.index(f'<section aria-label="{nxt}"')
    return h[:i], h[j:]
a, b = cut(h, "By issue", "Direct against mixed")
CARD = "background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 18px 20px; display: flex; flex-direction: column; gap: 10px; grid-column: span 2"
def cell(s, key, dark):
    n, of, hr = V[s][key]
    return (f'<div style="display: grid; grid-template-columns: minmax(0, 1fr) 176px; gap: 10px; align-items: center; font-size: 13px">'
            f'<div style="height: 12px; background: #EFF4FF; border-radius: 4px"><div style="width: {100 * n / base_n:.1f}%; height: 12px; background: {"#1D4ED8" if dark else "#93B4F5"}; border-radius: 4px"></div></div>'
            f'<span style="font-variant-numeric: tabular-nums; color: #0F172A; font-weight: 600">{n:,} <span style="font-weight: 400; color: #475569">· {f0(hr)} h</span></span></div>')
G = "display: grid; grid-template-columns: 188px minmax(0, 1fr) minmax(0, 1fr); gap: 20px; align-items: center"
rows = (f'<div style="{G}; font-size: 12px; color: #475569; text-transform: uppercase; letter-spacing: 0.04em; font-weight: 600"><span>Step</span><span>Top 1% list · tickets · hours</span><span>Top 5% list · tickets · hours</span></div>')
full = lambda dark: (f'<div style="display: grid; grid-template-columns: minmax(0, 1fr) 176px; gap: 10px; align-items: center; font-size: 13px"><div style="height: 12px; background: #EFF4FF; border-radius: 4px"><div style="width: 100%; height: 12px; background: {"#1D4ED8" if dark else "#93B4F5"}; border-radius: 4px"></div></div>'
                     f'<span style="font-variant-numeric: tabular-nums; color: #0F172A; font-weight: 600">{base_n:,} <span style="font-weight: 400; color: #475569">· {f0(base_h)} h</span></span></div>')
steps = [("Scorable tickets", full(True), full(False)),
         ("Predicted with the right issue", cell(1.0, "pred", True), cell(5.0, "pred", False)),
         ("Also the right fix", cell(1.0, "fix", True), cell(5.0, "fix", False)),
         ("Also the right team", cell(1.0, "team", True), cell(5.0, "team", False))]
for i, (lab, c1, c5) in enumerate(steps):
    rows += f'<div style="{G}; padding: 9px 0; border-top: 1px solid #E2E8F0; font-size: 14px"><span style="font-weight: 600">{lab}</span>{c1}{c5}</div>'
foot = ('<p style="margin: 2px 0 0; font-size: 12px; color: #475569">Upper bound: hours are the full hours of the tickets, not hours saved. Fix and team are each counted among the predicted tickets of that list, '
        'so the steps are not nested. Fix and team are named in the top three.</p>')
chain = (f'<section aria-label="End to end" style="{CARD}">\n  <div><h2 style="margin: 0; font-size: 16px; font-weight: 600; color: #0F172A">From the list to the issue, the fix and the team</h2>'
         f'<p style="margin: 4px 0 0; font-size: 13px; color: #475569">Validation weeks · tickets out of {base_n:,} scorable tickets · hours are an upper bound</p></div>\n{rows}\n{foot}\n</section>\n')
h = a + b
# put the chain panel right after the list-size panel
i = h.index('<section aria-label="Direct against mixed"')
h = h[:i] + chain + h[i:]
assert 'aria-label="By issue"' not in h and 'aria-label="Fix and team"' not in h and "Right issue in the top three, by issue" not in h and "Right fix and team in the top three" not in h

# ---------------------------------------------------------------- 4. footer note without random
old = re.search(r"(One definition for the issue, list and hours figures:.*?)</p>", h, re.S).group(1)
new = old.replace(" Times random = share of tickets predicted divided by share of PCs alerted.", "")
assert new != old and "random" not in new
h = h.replace(old, new)
assert "random" not in h.lower(), "random still in page"
for w in ("Aug", "Sep", "2026", "results/", "reports/", "v5", "_v"):
    pass
page = OUT / "Results_24f.html"
page.write_text(h.replace("Main_v5.html", "Main.html"))

# ---------------------------------------------------------------- screenshot: width 1440, deviceScaleFactor 2, height 1100 as before (page height if taller)
BASE = [CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={SCR}/chrome_profile", "--force-device-scale-factor=2"]
probe = page.read_text().replace("</body>", "<script>window.addEventListener('load',function(){var p=document.createElement('pre');p.id='hh';p.textContent='H='+document.documentElement.scrollHeight;document.body.appendChild(p)})</script></body>")
(SCR / "probe24f.html").write_text(probe)
dom = subprocess.run(BASE + ["--window-size=1440,900", "--virtual-time-budget=3000", "--dump-dom", f"file://{SCR}/probe24f.html"], capture_output=True, text=True, timeout=120).stdout
m = re.search(r"H=(\d+)", dom); ph = int(m.group(1)) if m else 1100
hh = max(1100, ph)
subprocess.run(BASE + [f"--window-size=1440,{hh}", "--virtual-time-budget=3000", f"--screenshot={OUT / 'fig_4_5_results.png'}", f"file://{page}"], capture_output=True, text=True, timeout=120)
print("page height", ph, "window", hh, (OUT / "fig_4_5_results.png").exists())
