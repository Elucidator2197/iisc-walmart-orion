"""24-L: photographs the pages of reports/dash_24l/ with headless Chrome (fixed viewport width, the stated device scale factor, the height of the content) and checks the print rules:
smallest rendered text (CSS px, svg text scaled), horizontal overflow, image size against the width limit. Writes reports/dash_24l/_shots.json.
    .venv/bin/python docs/build_log/DASH_24L_scripts/l5_shot.py [page ...]"""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path("<project>"); OUT = ROOT / "reports" / "dash_24l"
SCR = Path("<tmp>
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
JOBS = {"fig_3_13a_alert_list": (960, 3, 1.35), "fig_3_13b_what_the_user_receives": (960, 3, 1.35), "fig_3_14a_example_pc": (960, 3, 1.35), "fig_3_14b_example_pc": (960, 3, 1.35),
        "fig_3_15_fleet": (1300, 2.25, 0.6), "fig_4_5_results": (1300, 2.25, 0.6)}
PROBE = """<script>window.addEventListener('load',function(){var m=1e9,who='';var els=document.querySelectorAll('body *');
els.forEach(function(e){var own=Array.from(e.childNodes).some(function(n){return n.nodeType==3&&n.textContent.trim().length>0});if(!own)return;
var fs=parseFloat(getComputedStyle(e).fontSize);var svg=e.ownerSVGElement;if(svg){var vb=svg.viewBox.baseVal;var w=svg.getBoundingClientRect().width;fs=fs*(w/vb.width)}
if(fs<m){m=fs;who=e.textContent.trim().slice(0,30)}});
var wr=document.querySelector('.wrap').getBoundingClientRect();
var p=document.createElement('pre');p.id='probe';p.textContent=JSON.stringify({minfont:m,who:who,h:Math.ceil(wr.height),sw:document.documentElement.scrollWidth});document.body.appendChild(p)})</script></body>"""
def run(name):
    W, dpr, maxr = JOBS[name]
    src = (OUT / f"{name}.html").read_text()
    (SCR / "probe.html").write_text(src.replace("</body>", PROBE))
    base = [CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={SCR}/chrome_profile", f"--force-device-scale-factor={dpr}"]
    dom = subprocess.run(base + [f"--window-size={W},1000", "--virtual-time-budget=3000", "--dump-dom", f"file://{SCR}/probe.html"], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r'<pre id="probe">(.*?)</pre>', dom, re.S); pr = json.loads(m.group(1).replace("&quot;", '"'))
    H = pr["h"]
    png = OUT / f"{name}.png"
    subprocess.run(base + [f"--window-size={W},{H}", "--virtual-time-budget=3000", f"--screenshot={png}", f"file://{OUT / (name + '.html')}"], capture_output=True, text=True, timeout=120)
    from PIL import Image
    im = Image.open(png)
    res = {"page": name, "viewport_css_px": W, "dpr": dpr, "content_height_css_px": H, "image_px": list(im.size), "height_over_width": round(H / W, 3), "limit": maxr, "ok_ratio": H / W <= maxr,
           "min_font_css_px": round(pr["minfont"], 2), "min_font_text": pr["who"], "ok_font": pr["minfont"] >= 15 - 1e-6, "scroll_width": pr["sw"], "ok_overflow": pr["sw"] <= W}
    print(json.dumps(res)); return res
if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS)
    res = [run(n) for n in names]
    (OUT / "_shots.json").write_text(json.dumps(res, indent=1))
