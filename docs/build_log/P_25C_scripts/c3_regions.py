"""25-C check (a), part 2: the six regions of week 15 on the rebuilt site against the 25-B site (the copy in reports/p_25c/dashboard_site_25b/) and against the v6 screenshots, and the text check of the appendix lines.
Same method as docs/build_log/P_25B_scripts/c3_site_regions.py (its functions are used): headless Chrome, full-page screenshot, crop at the region box; page 1 at rows 1,971-1,980, page 2 with no PC clicked.
    .venv/bin/python docs/build_log/P_25C_scripts/c3_regions.py [--serve]
Writes reports/p_25c/regions_vs_25b_<file|served>.csv, regions_text_<...>.csv, regions_pixels_vs_v6_<...>.csv and the crops in reports/p_25c/compare/.
"""
import argparse, csv, json, subprocess, sys, time
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "P_25B_scripts"))
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "P_25A_scripts"))
import c3_site_regions as C3  # noqa: E402
import c1_check as C1  # noqa: E402
NEW, OLD = ROOT / "dashboard_site", ROOT / "reports" / "p_25c" / "dashboard_site_25b"
REP = ROOT / "reports" / "p_25c"
CMP = REP / "compare"
CMP.mkdir(parents=True, exist_ok=True)
(C1.SCR / "shots").mkdir(exist_ok=True)


def crops(site: Path, tag: str, serve_port=None):
    out, texts = {}, {}
    probes, fulls = {}, {}
    for key, (page, _h, (W, dpr), tname, standin, rid) in C1.REGIONS.items():
        hsh = C3.HASH[key]
        if hsh not in probes:
            ids = sorted({v[5] for k2, v in C1.REGIONS.items() if C3.HASH[k2] == hsh})
            probes[hsh] = C3.probe(site, "index.html", hsh, W, dpr, ids, True)
            H = probes[hsh]["doc_h"]
            url = f"http://127.0.0.1:{serve_port}/index.html{hsh}" if serve_port else f"file://{site}/index.html{hsh}"
            fulls[hsh] = C3.shot_url(url, W, dpr, H, C1.SCR / "shots" / f"p25c_{tag}_{abs(hash(hsh))}.png")
        reg = probes[hsh]["regions"][rid]
        x0, y0 = int(round(reg["left"] * dpr)), int(round(reg["top"] * dpr))
        tgt = Image.open(ROOT / "docs" / "thesis_targets" / tname).convert("RGB")
        y1 = y0 + tgt.size[1] if abs((y0 + round(reg["height"] * dpr)) - (y0 + tgt.size[1])) <= 3 else y0 + int(round(reg["height"] * dpr))
        out[key] = fulls[hsh].crop((x0, y0, x0 + int(round(reg["width"] * dpr)), y1))
        texts[key] = reg["texts"]
        out[key].save(CMP / f"{tag}_{key}.png")
    return out, texts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    a = ap.parse_args()
    tag = "served" if a.serve else "file"
    server = None
    if a.serve:
        server = subprocess.Popen([sys.executable, str(NEW / "serve.py"), "8767"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
    try:
        old, _ = crops(OLD, "site25b_file")
        new, texts = crops(NEW, f"site25c_{tag}", 8767 if a.serve else None)
    finally:
        if server:
            server.terminate()
    rows_old, rows_txt, rows_v6 = [], [], []
    for key in C1.REGIONS:
        d = C1.pixel_diff(old[key], new[key])
        n_diff = int(round(d["diff_any_pct"] / 100 * old[key].size[0] * old[key].size[1]))
        rows_old.append({"opened_from": tag, "region": key, "px_25b": list(old[key].size), "px_new": list(new[key].size), "same_size": d["same_size"], "differing_pixels": n_diff, "diff_any_pct": d["diff_any_pct"], "max_abs_diff_level": d["max_abs_diff_level"]})
        diffs, got = C1.text_diff(C1.EXP[key], texts[key])
        rows_txt.append({"opened_from": tag, "region": key, "expected_lines": len(C1.EXP[key]), "shown_lines": len(got), "differences": len(diffs), "passed": not diffs, "details": json.dumps(diffs)})
        v6 = Image.open(ROOT / "reports" / "p_25a" / "compare" / f"new_{key}.png").convert("RGB")
        e = C1.pixel_diff(v6, new[key])
        rows_v6.append({"opened_from": tag, "region": key, "same_size": e["same_size"], "differing_pixels": int(round(e["diff_any_pct"] / 100 * v6.size[0] * v6.size[1])), "diff_any_pct": e["diff_any_pct"]})

    def wcsv(path, rows):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()} for r in rows)
    wcsv(REP / f"regions_vs_25b_{tag}.csv", rows_old)
    wcsv(REP / f"regions_text_{tag}.csv", rows_txt)
    wcsv(REP / f"regions_pixels_vs_v6_{tag}.csv", rows_v6)
    for r in rows_old:
        print("vs 25-B site", r["region"], "same size", r["same_size"], "differing pixels", r["differing_pixels"])
    for r in rows_txt:
        print("text", r["region"], "passed" if r["passed"] else "FAILED", r["shown_lines"], "of", r["expected_lines"])
    for r in rows_v6:
        print("vs v6", r["region"], "differing pixels", r["differing_pixels"])


if __name__ == "__main__":
    main()
