"""25-A part A4: opens the four v6 pages for week 15 in headless Chrome, photographs the six regions at the 24-L pixel sizes (960 css px x3 for pages 1 and 2, 1300 css px x2.25 for pages 3 and 4),
checks the visible text of every region against the appendix of the brief (line by line), compares every region with its target image (size, share of differing pixels, boxes of the differing areas),
writes the side-by-side images, and checks the week selector and the page address on all five weeks. Saved results only; nothing is fitted or pulled.

    .venv/bin/python docs/build_log/P_25A_scripts/c1_check.py [--targets docs/thesis_targets]

Targets: the six PNGs of docs/thesis_targets/ when that folder exists. When it does not, the 24-L images stand in (four of the six are byte-identical to the targets by the brief; 4.7(b), 4.9 and 4.10 differ in the
three places the brief names) and the stand-in is marked in every output row. A second reference for those three images is the 24-L page with exactly the brief's edits applied (compare/_reference/).
Writes reports/p_25a/{text_check.csv, text_check_diffs.txt, pixel_check.csv, smoke_weeks.csv, region_probe.json} and reports/p_25a/compare/*.png.
"""
import argparse, difflib, html as htmllib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path("<project>")
SITE = ROOT / "reports" / "p_25a" / "dashboard_v6"
REP = ROOT / "reports" / "p_25a"
CMP = REP / "compare"
SCR = Path("<tmp>
L24 = ROOT / "reports" / "dash_24l"
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
NARROW, WIDE = (960, 3.0), (1300, 2.25)
# region id -> (page, hash, (css width, dpr), target file name, 24-L stand-in)
REGIONS = {
    "4.7a": ("Main_v6.html", "#week=15&rows=1971", NARROW, "fig_4_7a_this_weeks_alerts.png", "fig_3_13a_alert_list.png", "r-4-7a"),
    "4.7b": ("Main_v6.html", "#week=15&rows=1971", NARROW, "fig_4_7b_example_alert_message.png", "fig_3_13b_what_the_user_receives.png", "r-4-7b"),
    "4.8a": ("PC_v6.html", "#week=15", NARROW, "fig_4_8a_one_pc_reading_reasons_chances.png", "fig_3_14a_example_pc.png", "r-4-8a"),
    "4.8b": ("PC_v6.html", "#week=15", NARROW, "fig_4_8b_one_pc_steps_fixes_graph_path.png", "fig_3_14b_example_pc.png", "r-4-8b"),
    "4.9": ("Fleet_v6.html", "#week=15", WIDE, "fig_4_9_fleet_health.png", "fig_3_15_fleet.png", "r-4-9"),
    "4.10": ("Results_v6.html", "#week=15", WIDE, "fig_4_10_how_well_it_works.png", "fig_4_5_results.png", "r-4-10"),
}

# ------------------------------------------------------------------------------------------------ expected visible text (leaf by leaf, DOM order), typed from the appendix of the brief
R = [  # rows 1,971-1,980: rank, PC line, issue, chance, reason, reading line or None, fix, team, status
    ("1,971", "Desktop · Model D", "Disk space", "1.2%", "Disk used on its fullest day: 99% (most PCs: 43%)", None, "Free up disk space or increase storage (ranker's #4)", "Team D", "No ticket"),
    ("1,972", "Mini PC · Model B", "Disk space", "1.2%", "Disk capacity events per day, on average: 0.07 (most PCs: 0)", None, "same", "Team D", "No ticket"),
    ("1,973", "Mini PC · Model B", "Disk space", "1.2%", "Disk used on its fullest day: 99% (most PCs: 43%)", None, "same", "Team D", "No ticket"),
    ("1,974", "Desktop · Hardware model X", "Driver reinstall", "1.2%", "Installed software: App 55 missing (on 85% of PCs)", "Reading: Fewest problem events on any day: 74 (most PCs: 0)",
     "Reinstall the speech and captions accessibility feature, and show the user how to use it (ranker's #1)", "Team E", "Ticket followed"),
    ("1,975", "Mini PC · Model B", "Disk space", "1.1%", "Disk used on its fullest day: 99% (most PCs: 43%)", None, "Free up disk space or increase storage (ranker's #4)", "Team D", "No ticket"),
    ("1,976", "Mini PC · Model B", "Disk space", "1.1%", "Last Disk ticket 33 days ago (most PCs: no ticket in the last 216 days)", "Reading: Disk capacity events per day, on average: 0.16 (most PCs: 0)", "same", "Team D", "No ticket"),
    ("1,977", "Mini PC · Model B", "Disk space", "1.1%", "Disk used on its fullest day: 96% (most PCs: 43%)", None, "same", "Team D", "No ticket"),
    ("1,978", "Notebook · Model C", "Slow", "1.1%", "Last Slow ticket 4 days ago (most PCs: no ticket in the last 216 days)", None, "Remove unneeded files and programs to speed up the PC (ranker's #4)", "Team F", "No ticket"),
    ("1,979", "Desktop · Hardware model X", "Slow", "1.1%", "Installed driver: Driver 15 present (on 44% of PCs)", "Reading: Program CPU use on its highest day: 13% (most PCs: 8%)",
     "Remove unneeded files and programs to speed up the PC (ranker's #5)", "Team E", "No ticket"),
    ("1,980", "Notebook · Model E", "Slow", "1.1%", "Last Slow ticket 16 days ago (most PCs: no ticket in the last 216 days)", None, "same", "Team F", "No ticket"),
]
SAME_FIX = {"1,972": "Free up disk space or increase storage (ranker's #4)", "1,973": "Free up disk space or increase storage (ranker's #4)", "1,976": "Free up disk space or increase storage (ranker's #4)",
            "1,977": "Free up disk space or increase storage (ranker's #4)", "1,980": "Remove unneeded files and programs to speed up the PC (ranker's #5)"}


def exp_47a():
    t = []
    for lab, big, sub in [("Tickets predicted ahead", "About 70", "a week, at the validation rate"), ("Ticket hours of predicted tickets", "About 1,200 h", "a week; upper bound"), ("Median warning", "3 days", "before the ticket is raised"),
                          ("Right issue in top 3", "85%", "of all 1,346 scorable tickets, against 76% for always naming the three most common issues")]:
        t += [lab, big, sub]
    t += ["Alert list", "Top 1% list of validation week 15 (2,890 PCs), rows 1,971–1,980, ranked by the chance of a ticket in the next 7 days"]
    t += ["#", "PC", "Likely issue", "Chance (ranking score)", "Main reason", "Likely fix from past tickets", "Likely team", "What happened"]
    for rk, line, iss, ch, rs, rd, fx, tm, st in R:
        t += [rk, f"PC {rk}", line, iss, ch, rs] + ([rd] if rd else []) + [SAME_FIX.get(rk, fx) if fx == "same" else fx, tm, st]
    return t


EXP = {
    "4.7a": exp_47a(),
    "4.7b": ["Example alert message", "Alert for PC 1,971 (example wording)", "PC HEALTH ALERT", "The disk on your PC may be running out of space.", "PCs in this state often slow down or fail to update before a ticket is raised.",
             "Suggested step:", "Free up disk space or increase storage.", "Show me how", "See why", "If a ticket is raised anyway, the likely fix and team are already attached to it."],
    "4.8a": ["Example PC", "Mini PC · Model B · reporting on 38 of the last 43 days · 2 past tickets in 90 days", "Likely issue", "Disk space", "Chance (ranking score)", "3.6%", "What happened", "Ticket followed",
             "Disk capacity events each day, last 43 days", "The reading behind the alert, one value a day; the red ring marks the highest day", "0", "5", "10", "15", "20", "peak 16", "43 days ago", "Friday", "a day with a reading",
             "a day with no reading (the line is broken)", "Why this PC is on the list", "Inputs that raised its chance the most", "Disk used on its fullest day", "100% · most PCs: 43%", "Last Disk ticket",
             "21 days ago · most PCs: no ticket in the last 216 days", "Disk capacity events per day, on average", "1.6 · most PCs: 0", "Chance (ranking score), by issue", "Calibrated, for each of the eight issues",
             "Disk space", "3.6%", "Slow", "0.01%", "Driver reinstall", "<0.01%", "Crash", "<0.01%", "Freezing", "<0.01%", "Wi-Fi", "<0.01%", "Battery", "<0.01%", "Boot / power", "<0.01%"],
    "4.8b": ["Standard steps", "For the alert's top issue: Disk space / storage", "1", "Run disk clean-up (temporary files, caches, old update files).", "2", "Move large user files to cloud storage.", "3", "If still below 15% free, expand or replace the disk.",
             "Likely fix from past tickets", "Fixes from the ranker's top 10 that fit this issue, in the ranker's order", "1", "Free up disk space or increase storage (ranker's #4)", "first choice", "2",
             "Correct the office-app licence or storage account (ranker's #9)", "second", "Team if a ticket opens", "Team D", "first choice", "Team Q", "second", "Team FH", "third",
             "How the graph found it", "Strongest path from this PC to the first fix", "This PC", "Model B", "Disk space", "Past tickets", "this PC and model", "Free up disk space or increase storage"],
    "4.9": ["Normal values of the main readings (a subset of Table 3.5)",
            "Each value is a reading's mean over the 7 days before a Saturday: normal = the middle PC, range = the middle half of PCs, unusual = the worst 5%. Highlighted rows: the median before a ticket differs from the no-ticket median by at least a quarter of the range.",
            "Reading", "Normal", "Range", "Unusual when", "Week before a ticket vs none",
            "CPU use", "9.7%", "4.9–19%", "above 35%", "Slow: 16% vs 9.7%", "Memory use", "61%", "52–74%", "above 85%", "Slow: 57% vs 61%", "Free disk share", "60%", "40–70%", "below 8.6%", "Disk space: 11% vs 60%",
            "Orion performance score", "92", "85–97", "below 72", "Slow: 91 vs 92", "Uptime", "4.9 days", "2.5–9.5 days", "above 21 days", "Boot: 2.8 days vs 4.9 days", "Application crashes per day", "0.29", "0–1.1", "above 55", "Crash: 0.29 vs 0.29",
            "Driver error rows per day", "0", "0–1", "above 2", "Driver reinstall: 0.43 vs 0", "Battery health", "82%", "71–98%", "below 44%", "Battery: 81% vs 82%",
            "Tickets by first issue", "Share of 1,346 scorable validation tickets", "Slow", "47%", "Driver reinstall", "17%", "Disk space", "12%", "Freezing", "7.4%", "Boot", "5.6%", "Crash", "5.6%", "Wi-Fi", "4%", "Battery", "1.6%",
            "Hardware model X", "The model with the most Driver reinstall tickets; validation weeks", "Share of scored PCs", "0.27%", "802 of 299,172", "Share of the 1,346 scorable tickets", "13%", "171 of 1,346",
            "Share of the 225 scorable Driver reinstall tickets (by first issue)", "36%", "80 of 225"],
    "4.10": ["From the list to the issue, the fix and the team", "Validation weeks · tickets out of 1,346 scorable tickets · hours are an upper bound", "Step", "Top 1% list", "Top 5% list",
             "Scorable tickets", "1,346", "· 107,866 h", "1,346", "· 107,866 h", "Predicted with the right issue", "341", "· 6,039 h", "561", "· 19,404 h", "Also the right fix", "225", "· 2,858 h", "303", "· 6,821 h",
             "Also the right team", "332", "· 5,409 h", "486", "· 14,035 h",
             "Hours run from opening to resolution, an upper bound. Fix and team are each counted among the tickets predicted on that list; both are named in the top three.",
             "Ticket hours predicted ahead, per year", "Upper bound at the validation rate (the validation weeks repeated for 52 weeks)", "Top 0.1%", "6,050 h", "Top 0.25%", "14,650 h", "Top 1%", "64,650 h", "Top 5%", "207,750 h",
             "Direct against mixed design", "Tickets and hours predicted ahead, validation weeks. The larger value is in bold only where the paired difference is significant (its interval excludes zero)",
             "Measure", "Direct", "Mixed", "Significant difference?",
             "Right issue in top 3", "1,143", "1,131", "not significant", "Tickets, 0.1% list", "71", "65", "not significant", "Tickets, 0.25% list", "145", "152", "not significant",
             "Tickets, 1% list", "341", "270", "significant: direct larger", "Tickets, 5% list", "561", "523", "significant: direct larger", "Hours, 0.1% list", "566", "1,102", "significant: mixed larger",
             "Hours, 0.25% list", "1,370", "2,166", "significant: mixed larger", "Hours, 1% list", "6,039", "7,951", "not significant", "Hours, 5% list", "19,404", "16,298", "not significant"],
}

PROBE = """<script>window.__errs=[];window.addEventListener('error',function(e){window.__errs.push(String(e.message))});</script>"""
PROBE_END = """<script>window.addEventListener('load',function(){setTimeout(function(){
var REG=%s, out={doc_h:Math.ceil(document.body.getBoundingClientRect().height),sw:document.documentElement.scrollWidth,errs:window.__errs,regions:{}};
REG.forEach(function(id){var e=document.getElementById(id);if(!e){out.regions[id]=null;return}var r=e.getBoundingClientRect();
 var tw=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),texts=[],n,minfs=1e9;
 while(n=tw.nextNode()){var t=n.textContent.replace(/\\s+/g,' ').trim();if(!t)continue;var p=n.parentElement,cs=getComputedStyle(p);if(cs.display=='none'||cs.visibility=='hidden')continue;
  var fs=parseFloat(cs.fontSize),svg=p.ownerSVGElement;if(svg){var vb=svg.viewBox.baseVal;fs=fs*(svg.getBoundingClientRect().width/vb.width)}minfs=Math.min(minfs,fs);texts.push(t)}
 out.regions[id]={top:r.top+window.scrollY,left:r.left,width:r.width,height:r.height,texts:texts,minfont:minfs}});
var bar=document.querySelector('.top');out.bar_h=bar?bar.getBoundingClientRect().height:null;out.pager_h=document.getElementById('pager')?document.getElementById('pager').getBoundingClientRect().height:null;
out.rng=document.getElementById('rng')?document.getElementById('rng').textContent:null;out.wk=document.getElementById('wk')?document.getElementById('wk').value:null;
out.wk_options=document.getElementById('wk')?Array.prototype.map.call(document.getElementById('wk').options,function(o){return o.value}):null;
out.tabs=Array.prototype.map.call(document.querySelectorAll('.top nav a'),function(a){return a.textContent});out.brand=document.querySelector('.brand')?document.querySelector('.brand').textContent:null;
out.body_text_above_first_card=null;
var p=document.createElement('pre');p.id='probe';p.textContent=JSON.stringify(out);document.body.appendChild(p)},400)})</script></body>"""


def chrome_base(dpr):
    return [CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={SCR}/chrome_profile", f"--force-device-scale-factor={dpr}"]


def probe(page, hsh, W, dpr, ids):
    src = (SITE / page).read_text(encoding="utf-8")
    src = src.replace("<head>", f'<head><base href="file://{SITE}/">' + PROBE, 1).replace("</body>", PROBE_END % json.dumps(ids))
    f = SCR / "probe_page.html"
    f.write_text(src, encoding="utf-8")
    dom = subprocess.run(chrome_base(dpr) + [f"--window-size={W},1000", "--virtual-time-budget=4000", "--dump-dom", f"file://{f}{hsh}"], capture_output=True, text=True, timeout=180).stdout
    m = re.search(r'<pre id="probe">(.*?)</pre>', dom, re.S)
    assert m, "probe did not run: " + dom[:300]
    return json.loads(htmllib.unescape(m.group(1)))


def shot(page, hsh, W, dpr, H, out):
    subprocess.run(chrome_base(dpr) + [f"--window-size={W},{H}", "--virtual-time-budget=4000", f"--screenshot={out}", f"file://{SITE / page}{hsh}"], capture_output=True, text=True, timeout=180)
    return Image.open(out).convert("RGB")


def text_diff(exp, got):
    """Line by line. A wrapped svg line pair is joined when the two lines together equal one expected line."""
    g = list(got)
    i = 0
    while i < len(g) - 1:
        if g[i] + " " + g[i + 1] in exp and g[i] not in exp:
            g[i:i + 2] = [g[i] + " " + g[i + 1]]
        i += 1
    sm = difflib.SequenceMatcher(a=exp, b=g, autojunk=False)
    diffs = []
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag != "equal":
            diffs.append({"kind": tag, "expected": exp[a0:a1], "got": g[b0:b1], "at_expected_line": a0 + 1})
    return diffs, g


def pixel_diff(t: Image.Image, n: Image.Image):
    res = {"target_px": list(t.size), "new_px": list(n.size), "same_size": t.size == n.size}
    if not res["same_size"]:
        w, h = min(t.size[0], n.size[0]), min(t.size[1], n.size[1])
        t, n = t.crop((0, 0, w, h)), n.crop((0, 0, w, h))
        res["compared_px"] = [w, h]
    a, b = np.asarray(t).astype(int), np.asarray(n).astype(int)
    d = np.abs(a - b).max(2)
    res["diff_any_pct"] = round(100 * float((d > 0).mean()), 4)
    res["diff_gt16_pct"] = round(100 * float((d > 16).mean()), 4)
    res["diff_gt64_pct"] = round(100 * float((d > 64).mean()), 4)
    from scipy import ndimage
    m = ndimage.binary_dilation(d > 64, iterations=12)
    lab, k = ndimage.label(m)
    boxes = []
    for sl in ndimage.find_objects(lab):
        y, x = sl
        sub = d[sl] > 64
        boxes.append({"x": [int(x.start), int(x.stop)], "y": [int(y.start), int(y.stop)], "differing_px": int(sub.sum())})
    boxes.sort(key=lambda b: -b["differing_px"])
    res["n_boxes_gt64"] = len(boxes)
    res["boxes_gt64_top"] = boxes[:8]
    res["max_abs_diff_level"] = int(d.max())
    m0 = ndimage.binary_dilation(d > 0, iterations=12)
    lab0, k0 = ndimage.label(m0)
    b0 = []
    for sl in ndimage.find_objects(lab0):
        y, x = sl
        b0.append({"x": [int(x.start), int(x.stop)], "y": [int(y.start), int(y.stop)], "differing_px": int((d[sl] > 0).sum())})
    b0.sort(key=lambda b: -b["differing_px"])
    res["n_boxes_any"] = len(b0)
    res["boxes_any_top"] = b0[:5]
    return res


def side_by_side(t: Image.Image, n: Image.Image, path: Path):
    gap = 40
    H = max(t.size[1], n.size[1])
    im = Image.new("RGB", (t.size[0] + n.size[0] + gap, H), (120, 120, 120))
    im.paste(t, (0, 0))
    im.paste(n, (t.size[0] + gap, 0))
    im.save(path)


def reference_pages():
    """24-L pages with exactly the brief's edits (4.7b heading; 4.9 subtitle; 4.10 note and last column), photographed like the others."""
    ref = {}
    h = (L24 / "fig_3_13b_what_the_user_receives.html").read_text()
    assert h.count("What the user receives") >= 1
    ref["4.7b"] = ("fig_3_13b_what_the_user_receives.html", h.replace("<h2>What the user receives</h2>", "<h2>Example alert message</h2>"), NARROW)
    h = (L24 / "fig_3_15_fleet.html").read_text()
    old = re.search(r'<p class="sub">(Fixed sample of 50,000 PCs.*?)</p>', h).group(1)
    new = ("Each value is a reading's mean over the 7 days before a Saturday: normal = the middle PC, range = the middle half of PCs, unusual = the worst 5%. "
           "Highlighted rows: the median before a ticket differs from the no-ticket median by at least a quarter of the range.")
    ref["4.9"] = ("fig_3_15_fleet.html", h.replace(old, htmllib.escape(new, quote=True)), WIDE)
    h = (L24 / "fig_4_5_results.html").read_text()
    h = h.replace("Hours are the full hours of the tickets, not hours saved. Fix and team", "Hours run from opening to resolution, an upper bound. Fix and team")
    h = h.replace("Paired difference (95% interval)", "Significant difference?")
    h = re.sub(r"(direct|mixed) larger by [\d,]+ \([\d,]+ to [\d,]+\)", lambda m: f"significant: {m.group(1)} larger", h)
    ref["4.10"] = ("fig_4_5_results.html", h, WIDE)
    return ref


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", default=str(ROOT / "docs" / "thesis_targets"))
    a = ap.parse_args()
    CMP.mkdir(parents=True, exist_ok=True)
    tdir = Path(a.targets)
    have_targets = tdir.is_dir() and all((tdir / v[3]).exists() for v in REGIONS.values())
    print("thesis targets present:", have_targets, "(stand-ins: 24-L images)" if not have_targets else "")
    (SCR / "shots").mkdir(exist_ok=True)
    probes, pixel_rows, text_rows, all_diffs = {}, [], [], []
    full = {}
    for key, (page, hsh, (W, dpr), tname, standin, rid) in REGIONS.items():
        pk = (page, hsh)
        if pk not in probes:
            ids = [v[5] for v in REGIONS.values() if (v[0], v[1]) == pk]
            probes[pk] = probe(page, hsh, W, dpr, ids)
            H = probes[pk]["doc_h"]
            full[pk] = shot(page, hsh, W, dpr, H, SCR / "shots" / f"{page}{hsh.replace('#', '_').replace('&', '_').replace('=', '')}.png")
            print(page, hsh, "doc height", H, "full image", full[pk].size, "errors", probes[pk]["errs"], "scroll width", probes[pk]["sw"])
        P = probes[pk]
        reg = P["regions"][rid]
        # (a) text
        diffs, got = text_diff(EXP[key], reg["texts"])
        text_rows.append({"region": key, "expected_lines": len(EXP[key]), "shown_lines": len(got), "differences": len(diffs), "passed": not diffs, "min_font_css_px": round(reg["minfont"], 2)})
        for d in diffs:
            all_diffs.append(f"[{key}] {d['kind']} at expected line {d['at_expected_line']}: expected {d['expected']} / got {d['got']}")
        # (b) pixels
        top = reg["top"]
        x0, y0 = int(round(reg["left"] * dpr)), int(round(top * dpr))
        tgt_path = tdir / tname if have_targets else L24 / standin
        t = Image.open(tgt_path).convert("RGB")
        y1 = y0 + t.size[1] if abs((y0 + round(reg["height"] * dpr)) - (y0 + t.size[1])) <= 3 else y0 + int(round(reg["height"] * dpr))
        n = full[pk].crop((x0, y0, x0 + int(round(reg["width"] * dpr)), y1))
        n.save(CMP / f"new_{key}.png")
        res = {"region": key, "target_file": str(tgt_path.relative_to(ROOT)), "target_is_stand_in": not have_targets, "region_css_px": [round(reg["width"], 2), round(reg["height"], 2)], "region_top_css_px": round(top, 2), **pixel_diff(t, n)}
        pixel_rows.append(res)
        side_by_side(t, n, CMP / f"compare_{key}.png")
    # second reference for the three changed images: the 24-L page with the brief's edits
    refdir = CMP / "_reference"
    refdir.mkdir(exist_ok=True)
    ref_rows = []
    for key, (name, htmltext, (W, dpr)) in reference_pages().items():
        f = SCR / f"ref_{key}.html"
        f.write_text(htmltext, encoding="utf-8")
        # height of the .wrap box, as 24-L l5_shot.py
        probe_src = htmltext.replace("</body>", "<script>window.addEventListener('load',function(){var p=document.createElement('pre');p.id='probe';p.textContent=String(Math.ceil(document.querySelector('.wrap').getBoundingClientRect().height));document.body.appendChild(p)})</script></body>")
        (SCR / f"ref_{key}_p.html").write_text(probe_src, encoding="utf-8")
        d2 = subprocess.run(chrome_base(dpr) + [f"--window-size={W},1000", "--virtual-time-budget=3000", "--dump-dom", f"file://{SCR / f'ref_{key}_p.html'}"], capture_output=True, text=True).stdout
        H = int(re.search(r'<pre id="probe">(\d+)</pre>', d2).group(1))
        rp = refdir / f"reference_{key}.png"
        subprocess.run(chrome_base(dpr) + [f"--window-size={W},{H}", "--virtual-time-budget=3000", f"--screenshot={rp}", f"file://{f}"], capture_output=True, text=True)
        ref = Image.open(rp).convert("RGB")
        n = Image.open(CMP / f"new_{key}.png").convert("RGB")
        r = {"region": key, "reference": "24-L page with the brief's edits", **pixel_diff(ref, n)}
        ref_rows.append(r)
        side_by_side(ref, n, refdir / f"compare_{key}_vs_edited_24L.png")
    # page-level facts: top bar, selector, pager, address
    meta = {}
    for pk, P in probes.items():
        meta[f"{pk[0]}{pk[1]}"] = {k: P[k] for k in ("doc_h", "sw", "errs", "bar_h", "pager_h", "rng", "wk", "wk_options", "tabs", "brand")}
    # smoke: every week on pages 1 and 2, the default address, the last rows
    smoke = []
    for page, ids in (("Main_v6.html", ["r-4-7a", "r-4-7b"]), ("PC_v6.html", ["r-4-8a", "r-4-8b"])):
        for wk in (11, 12, 13, 14, 15):
            for hsh in ([f"#week={wk}", f"#week={wk}&rows=1971"] if page == "Main_v6.html" else [f"#week={wk}"]):
                P = probe(page, hsh, 960, 3.0, ids)
                r0 = P["regions"][ids[0]]["texts"]
                smoke.append({"page": page, "hash": hsh, "errors": len(P["errs"]), "rows_text": P["rng"], "selected_week": P["wk"], "region0_first": r0[0] if r0 else None, "region0_lines": len(r0), "min_font": round(min(P["regions"][i]["minfont"] for i in ids), 2)})
    for hsh in ("", "#rows=2881", "#week=11&rows=99999"):
        P = probe("Main_v6.html", hsh, 960, 3.0, ["r-4-7a"])
        smoke.append({"page": "Main_v6.html", "hash": hsh or "(none)", "errors": len(P["errs"]), "rows_text": P["rng"], "selected_week": P["wk"], "region0_first": None, "region0_lines": len(P["regions"]["r-4-7a"]["texts"]), "min_font": None})
    import csv
    def wcsv(path, rows):
        keys = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    wcsv(REP / "text_check.csv", text_rows)
    (REP / "text_check_diffs.txt").write_text("\n".join(all_diffs) if all_diffs else "no differences in any of the six regions\n")
    wcsv(REP / "pixel_check.csv", pixel_rows)
    wcsv(REP / "pixel_check_vs_edited_24L.csv", ref_rows)
    wcsv(REP / "smoke_weeks.csv", smoke)
    (REP / "region_probe.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(text_rows, indent=1))
    print("\n".join(all_diffs[:60]))
    for r in pixel_rows + ref_rows:
        print(r["region"], r.get("reference", "target"), "same size:", r["same_size"], r["target_px"], r["new_px"], "diff any %", r["diff_any_pct"], ">64 %", r["diff_gt64_pct"], "boxes", r["n_boxes_gt64"])
    print(json.dumps(meta, indent=1)[:1500])
    for s in smoke:
        print(s)


if __name__ == "__main__":
    main()
