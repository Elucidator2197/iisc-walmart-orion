"""24-I item 6: algorithm chart with the seed band 1,145-1,165. The original Figure 4.7 file is not in the project (no image, no generator), so this is a rebuild from saved results, not a pixel re-render:
counts = right issue in the PC's top three of 1,359 validation tickets, one fit per family (reports/algo_wide_v1/decision_p1_direct.csv; kept XGBoost seed 0 = 1,158); band and seed dots = results/algo_wide_v1/val/p1_direct_XGB_cur_s{0..4}.npz.
HTML + inline SVG, photographed with headless Chrome at deviceScaleFactor 2 (1200 x 720 CSS px -> 2400 x 1440). No dates, paths, run names or PC data on the image.
Run: .venv/bin/python docs/build_log/I_24I_scripts/i6_chart.py"""
import os, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT)
import numpy as np, pandas as pd
OUT = ROOT / "reports" / "i_24i"; OUT.mkdir(exist_ok=True)
SCR = Path("<tmp>
seeds = [int(np.load(f"results/algo_wide_v1/val/p1_direct_XGB_cur_s{s}.npz")["h3"].sum()) for s in range(5)]
lo, hi = min(seeds), max(seeds); assert (lo, hi) == (1145, 1165) and seeds == [1158, 1148, 1165, 1157, 1145], seeds
d = pd.read_csv("reports/algo_wide_v1/decision_p1_direct.csv").set_index("name")["A_tickets"]
rows = [("Logistic regression", int(d[[i for i in d.index if i.startswith("LR_step21")][0]]), False), ("Extra trees", int(d["ET:s08"]), False), ("LightGBM", int(d["LGBM:s03"]), False),
        ("CatBoost", int(d["CAT:s03"]), False), ("XGBoost, kept setting (seed 0)", 1158, True), ("Random forest", int(d["RF:s09"]), False),
        ("XGBoost, wider search", int(d["XGB:s08"]), False), ("Neural network (MLP)", int(d["MLP:ref"]), False)]
rows.sort(key=lambda r: -r[1])
W, H = 1200, 720; L, R, T, B = 330, 70, 150, 90; X0, X1 = 1120, 1180
x = lambda v: L + (v - X0) / (X1 - X0) * (W - L - R)
rh = (H - T - B) / len(rows)
svg = [f'<rect x="{x(lo):.1f}" y="{T-18}" width="{x(hi)-x(lo):.1f}" height="{H-T-B+18}" fill="#2b7bd8" opacity="0.13"/>',
       f'<line x1="{x(lo):.1f}" x2="{x(lo):.1f}" y1="{T-18}" y2="{H-B}" stroke="#2b7bd8" stroke-width="1.5" stroke-dasharray="5 4"/>',
       f'<line x1="{x(hi):.1f}" x2="{x(hi):.1f}" y1="{T-18}" y2="{H-B}" stroke="#2b7bd8" stroke-width="1.5" stroke-dasharray="5 4"/>',
       f'<text x="{x(lo)-8:.1f}" y="{T-26}" text-anchor="end" class="bl">{lo:,}</text><text x="{x(hi)+8:.1f}" y="{T-26}" text-anchor="start" class="bl">{hi:,}</text>',
       f'<text x="{(x(lo)+x(hi))/2:.1f}" y="{T-26}" text-anchor="middle" class="bn">seed band</text>']
for v in range(1120, 1181, 10):
    svg.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{T-18}" y2="{H-B}" stroke="#e6e6e1" stroke-width="1"/><text x="{x(v):.1f}" y="{H-B+26}" text-anchor="middle" class="ax">{v:,}</text>')
svg.append(f'<line x1="{L}" x2="{W-R}" y1="{H-B}" y2="{H-B}" stroke="#8a8a85"/>')
for i, (nm, v, kept) in enumerate(rows):
    y = T + rh * (i + 0.5)
    svg.append(f'<line x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#eeeeea"/>')
    svg.append(f'<text x="{L-16}" y="{y+5:.1f}" text-anchor="end" class="rl{" kept" if kept else ""}">{nm}</text>')
    if kept:
        for s in seeds:
            svg.append(f'<circle cx="{x(s):.1f}" cy="{y:.1f}" r="5" fill="none" stroke="#2b7bd8" stroke-width="2"/>')
    svg.append(f'<circle cx="{x(v):.1f}" cy="{y:.1f}" r="{9 if kept else 8}" fill="{"#2b7bd8" if kept else "#8e8e88"}"/>')
    svg.append(f'<text x="{x(v)+16:.1f}" y="{y+5:.1f}" class="val">{v:,}</text>' if v < 1166 else f'<text x="{x(v)-16:.1f}" y="{y+5:.1f}" text-anchor="end" class="val">{v:,}</text>')
html = f'''<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:#fdfdfb;font-family:-apple-system,"Helvetica Neue",Arial,sans-serif}}
.t{{font-size:24px;fill:#111}} .s{{font-size:15px;fill:#555}} .ax{{font-size:14px;fill:#555}} .rl{{font-size:17px;fill:#444}} .rl.kept{{fill:#111;font-weight:600}} .val{{font-size:15px;fill:#222;paint-order:stroke;stroke:#fdfdfb;stroke-width:5px;stroke-linejoin:round}}
.bl{{font-size:14px;fill:#2b7bd8;font-weight:600}} .bn{{font-size:14px;fill:#2b7bd8}} .ft{{font-size:14px;fill:#555}}
</style></head><body><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<text x="40" y="48" class="t">Algorithms: tickets named right, against the spread of the kept model's seeds</text>
<text x="40" y="76" class="s">Right issue in the PC's top three, out of 1,359 scorable validation tickets (sampled rows); one fit per algorithm family</text>
<text x="40" y="100" class="s">Open circles: the five seeds of the kept XGBoost ({", ".join(f"{s:,}" for s in sorted(seeds))}); the shaded band spans {lo:,} to {hi:,}</text>
{"".join(svg)}
<text x="{(L+W-R)/2:.0f}" y="{H-24}" text-anchor="middle" class="ft">tickets with the right issue in the top three (of 1,359)</text>
</svg></body></html>'''
(OUT / "fig_4_7_algorithms_seed_band.html").write_text(html)
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
r = subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={SCR}/chrome_profile_i", "--force-device-scale-factor=2",
                    f"--window-size={W},{H}", "--virtual-time-budget=2000", f"--screenshot={OUT / 'fig_4_7_algorithms_seed_band.png'}", f"file://{OUT / 'fig_4_7_algorithms_seed_band.html'}"], capture_output=True, text=True, timeout=120)
print(r.returncode, (OUT / "fig_4_7_algorithms_seed_band.png").exists(), seeds, rows)
