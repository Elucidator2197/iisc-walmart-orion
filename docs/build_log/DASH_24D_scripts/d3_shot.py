"""24-D: screenshots of the three pages with headless Chrome at deviceScaleFactor 2, width 1440 (as the old screenshots); the height is the old one (1500 Main, 1100 PC and Fleet) or the page height if the page is taller.
    .venv/bin/python docs/build_log/DASH_24D_scripts/d3_shot.py
"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path("<project>"); OUT = ROOT / "reports" / "dash_24d"
SCR = Path("<tmp>
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
JOBS = [("Main_24d.html", "fig_3_13_alert_list.png", 1500), ("PC_24d.html", "fig_3_14_example_alert.png", 1100), ("Fleet_24d.html", "fig_3_15_fleet.png", 1100)]
BASE = [CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={SCR}/chrome_profile", "--force-device-scale-factor=2"]
for page, png, h0 in JOBS:
    src = (OUT / page).read_text()
    probe = src.replace("</body>", "<script>window.addEventListener('load',function(){var p=document.createElement('pre');p.id='hh';p.textContent='H='+document.documentElement.scrollHeight;document.body.appendChild(p)})</script></body>")
    (SCR / "probe.html").write_text(probe)
    dom = subprocess.run(BASE + ["--window-size=1440,900", "--virtual-time-budget=3000", "--dump-dom", f"file://{SCR}/probe.html"], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r"H=(\d+)", dom)
    h = max(h0, int(m.group(1)) if m else h0)
    r = subprocess.run(BASE + [f"--window-size=1440,{h}", "--virtual-time-budget=3000", f"--screenshot={OUT / png}", f"file://{OUT / page}"], capture_output=True, text=True, timeout=120)
    print(page, "page height", m.group(1) if m else None, "-> window", h, (OUT / png).exists())
