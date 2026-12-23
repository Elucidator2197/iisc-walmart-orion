"""25-B check 5a: the six regions of the site at week 15 (page 1 at rows 1,971-1,980, page 2 with no PC clicked), at the target pixel sizes, opened from the file (and once through serve.py):
text check (appendix of the 25-A brief, line by line), pixel check against the six real target PNGs of docs/thesis_targets/ and against the v6 screenshots (reports/p_25a/compare/new_<region>.png), and a markup
check (the region's HTML of the site against the region's HTML of the v6 page). Same method as c1_check.py (Chrome headless, full-page screenshot, crop at the region's box).
    .venv/bin/python docs/build_log/P_25B_scripts/c3_site_regions.py [--serve]
Writes reports/p_25b/regions_text.csv, regions_pixels_vs_targets.csv, regions_pixels_vs_v6.csv, regions_markup_vs_v6.csv, region_diff_details.json and reports/p_25b/compare/*.png.
"""
import argparse, csv, html as htmllib, json, re, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "P_25A_scripts"))
import c1_check as C1  # noqa: E402

ROOT = C1.ROOT
SITE = ROOT / "dashboard_site"
V6 = ROOT / "reports" / "p_25a" / "dashboard_v6"
REP = ROOT / "reports" / "p_25b"
CMP = REP / "compare"
SCR = C1.SCR
CMP.mkdir(parents=True, exist_ok=True)
HASH = {"4.7a": "#/alerts?week=15&rows=1971", "4.7b": "#/alerts?week=15&rows=1971", "4.8a": "#/pc?week=15", "4.8b": "#/pc?week=15", "4.9": "#/fleet?week=15", "4.10": "#/results?week=15"}
V6PAGE = {"4.7a": "Main_v6.html#week=15&rows=1971", "4.7b": "Main_v6.html#week=15&rows=1971", "4.8a": "PC_v6.html#week=15", "4.8b": "PC_v6.html#week=15", "4.9": "Fleet_v6.html#week=15", "4.10": "Results_v6.html#week=15"}

PROBE_HEAD = "<script>window.__errs=[];window.addEventListener('error',function(e){window.__errs.push(String(e.message))});</script>"
PROBE_END = """<script>(function(){var REG=%s, WAIT=%s, t0=Date.now();
function collect(){var out={doc_h:Math.ceil(document.body.getBoundingClientRect().height),sw:document.documentElement.scrollWidth,errs:window.__errs,regions:{}};
REG.forEach(function(id){var e=document.getElementById(id);if(!e){out.regions[id]=null;return}var r=e.getBoundingClientRect();
 var tw=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),texts=[],n,minfs=1e9;
 while(n=tw.nextNode()){var t=n.textContent.replace(/\\s+/g,' ').trim();if(!t)continue;var p=n.parentElement,cs=getComputedStyle(p);if(cs.display=='none'||cs.visibility=='hidden')continue;
  var fs=parseFloat(cs.fontSize),svg=p.ownerSVGElement;if(svg){var vb=svg.viewBox.baseVal;fs=fs*(svg.getBoundingClientRect().width/vb.width)}minfs=Math.min(minfs,fs);texts.push(t)}
 out.regions[id]={top:r.top+window.scrollY,left:r.left,width:r.width,height:r.height,texts:texts,minfont:minfs,html:e.innerHTML}});
var bar=document.querySelector('.top');out.bar_h=bar?bar.getBoundingClientRect().height:null;
out.font=getComputedStyle(document.body).fontFamily;out.font_loaded=document.fonts?Array.prototype.map.call(document.fonts,function(f){return f.family+':'+f.status}):null;
var p=document.createElement('pre');p.id='probe';p.textContent=JSON.stringify(out);document.body.appendChild(p)}
function poll(){if(!WAIT||document.body.getAttribute('data-ready')||Date.now()-t0>3000){setTimeout(collect,300)}else setTimeout(poll,50)}
window.addEventListener('load',function(){setTimeout(poll,300)})})()</script></body>"""


def probe(base: Path, page: str, hsh: str, W: int, dpr: float, ids, wait: bool, url_base=None):
    src = (base / page).read_text(encoding="utf-8")
    src = src.replace("<head>", f'<head><base href="file://{base}/">' + PROBE_HEAD, 1).replace("</body>", PROBE_END % (json.dumps(ids), "true" if wait else "false"))
    f = SCR / "site_probe.html"
    f.write_text(src, encoding="utf-8")
    dom = subprocess.run(C1.chrome_base(dpr) + [f"--window-size={W},1000", "--virtual-time-budget=8000", "--dump-dom", f"file://{f}{hsh}"], capture_output=True, text=True, timeout=240).stdout
    m = re.search(r'<pre id="probe">(.*?)</pre>', dom, re.S)
    assert m, "probe did not run: " + dom[:400]
    return json.loads(htmllib.unescape(m.group(1)))


def shot_url(url, W, dpr, H, out):
    subprocess.run(C1.chrome_base(dpr) + [f"--window-size={W},{H}", "--virtual-time-budget=8000", f"--screenshot={out}", url], capture_output=True, text=True, timeout=240)
    return Image.open(out).convert("RGB")


def norm(h: str) -> str:
    h = re.sub(r' data-pc="\d+"', "", h)
    h = re.sub(r'style="min-height:[^"]*"', "", h)
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    a = ap.parse_args()
    server = None
    if a.serve:
        server = subprocess.Popen([sys.executable, str(SITE / "serve.py"), "8767"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
    tag = "served" if a.serve else "file"
    probes, fulls, v6probes = {}, {}, {}
    txt_rows, pix_t, pix_v, mk_rows, details = [], [], [], [], {}
    try:
        for key, (page, _h, (W, dpr), tname, standin, rid) in C1.REGIONS.items():
            hsh = HASH[key]
            if hsh not in probes:
                ids = sorted({v[5] for k2, v in C1.REGIONS.items() if HASH[k2] == hsh})
                probes[hsh] = probe(SITE, "index.html", hsh, W, dpr, ids, True)
                H = probes[hsh]["doc_h"]
                url = (f"http://127.0.0.1:8767/index.html{hsh}" if a.serve else f"file://{SITE}/index.html{hsh}")
                fulls[hsh] = shot_url(url, W, dpr, H, SCR / "shots" / f"site_{tag}_{abs(hash(hsh))}.png")
                print(hsh, "doc_h", H, "image", fulls[hsh].size, "errors", probes[hsh]["errs"], "bar", probes[hsh]["bar_h"], "font", probes[hsh]["font"][:60], probes[hsh]["font_loaded"])
            P = probes[hsh]
            reg = P["regions"][rid]
            diffs, got = C1.text_diff(C1.EXP[key], reg["texts"])
            txt_rows.append({"opened_from": tag, "region": key, "expected_lines": len(C1.EXP[key]), "shown_lines": len(got), "differences": len(diffs), "passed": not diffs, "min_font_css_px": round(reg["minfont"], 2),
                             "details": json.dumps(diffs)})
            x0, y0 = int(round(reg["left"] * dpr)), int(round(reg["top"] * dpr))
            tgt = Image.open(ROOT / "docs" / "thesis_targets" / tname).convert("RGB")
            y1 = y0 + tgt.size[1] if abs((y0 + round(reg["height"] * dpr)) - (y0 + tgt.size[1])) <= 3 else y0 + int(round(reg["height"] * dpr))
            n = fulls[hsh].crop((x0, y0, x0 + int(round(reg["width"] * dpr)), y1))
            n.save(CMP / f"site_{tag}_{key}.png")
            r1 = {"opened_from": tag, "region": key, "target_file": f"docs/thesis_targets/{tname}", "region_css_px": [round(reg["width"], 2), round(reg["height"], 2)], **C1.pixel_diff(tgt, n)}
            pix_t.append(r1)
            C1.side_by_side(tgt, n, CMP / f"site_vs_target_{key}.png")
            v6img = Image.open(ROOT / "reports" / "p_25a" / "compare" / f"new_{key}.png").convert("RGB")
            r2 = {"opened_from": tag, "region": key, "v6_file": f"reports/p_25a/compare/new_{key}.png", **C1.pixel_diff(v6img, n)}
            pix_v.append(r2)
            C1.side_by_side(v6img, n, CMP / f"site_vs_v6_{key}.png")
            # markup against the v6 page's region
            vp, vh = V6PAGE[key].split("#")
            vk = (vp, vh)
            if vk not in v6probes:
                v6probes[vk] = probe(V6, vp, "#" + vh, W, dpr, sorted({v[5] for k2, v in C1.REGIONS.items() if V6PAGE[k2] == V6PAGE[key]}), False)
            vh_html = v6probes[vk]["regions"][rid]["html"]
            same = norm(vh_html) == norm(reg["html"])
            first = next((i for i, (x, y) in enumerate(zip(norm(vh_html), norm(reg["html"]))) if x != y), None)
            mk_rows.append({"opened_from": tag, "region": key, "markup_identical_to_v6": same, "v6_chars": len(norm(vh_html)), "site_chars": len(norm(reg["html"])),
                            "first_difference_at": first, "v6_context": norm(vh_html)[max(0, (first or 0) - 60):(first or 0) + 120] if first is not None else "", "site_context": norm(reg["html"])[max(0, (first or 0) - 60):(first or 0) + 120] if first is not None else ""})
    finally:
        if server:
            server.terminate()

    def wcsv(path, rows):
        keys = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    wcsv(REP / f"regions_text_{tag}.csv", txt_rows)
    wcsv(REP / f"regions_pixels_vs_targets_{tag}.csv", pix_t)
    wcsv(REP / f"regions_pixels_vs_v6_{tag}.csv", pix_v)
    wcsv(REP / f"regions_markup_vs_v6_{tag}.csv", mk_rows)
    for r in txt_rows:
        print("text", r["region"], "passed" if r["passed"] else "FAILED", r["shown_lines"], "of", r["expected_lines"], r["details"][:200] if not r["passed"] else "")
    for r in pix_t:
        print("vs target", r["region"], r["target_px"], r["new_px"], "any%", r["diff_any_pct"], ">64%", r["diff_gt64_pct"], "max", r["max_abs_diff_level"], "boxes>64", r["n_boxes_gt64"])
    for r in pix_v:
        print("vs v6    ", r["region"], r["target_px"], r["new_px"], "any%", r["diff_any_pct"], ">64%", r["diff_gt64_pct"], "max", r["max_abs_diff_level"], "differing px", int(round(r["diff_any_pct"] / 100 * r["target_px"][0] * r["target_px"][1])))
    for r in mk_rows:
        print("markup", r["region"], r["markup_identical_to_v6"], r["v6_chars"], r["site_chars"], r["first_difference_at"])


if __name__ == "__main__":
    main()
