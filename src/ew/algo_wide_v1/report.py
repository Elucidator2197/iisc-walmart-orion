"""Builds reports/algo_wide_v1/all_settings.csv (every setting tried, every part) and docs/build_log/ALGO_WIDE_V1.md from the stores. Idempotent: run it whenever a part has finished."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import grids as G
from ew.algo_wide_v1 import settings as S


def md(df: pd.DataFrame, floatfmt: int = 1) -> str:
    if df is None or not len(df):
        return "(not run / no rows)"
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append("" if np.isnan(v) else (f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.{floatfmt}f}" if abs(v) >= 1 else f"{v:.4f}"))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def rows_model_part(part: str, arch: str) -> List[Dict[str, Any]]:
    rows = []
    for fam in G.ORDER:
        st = EN.Store(part, arch, fam, "_records")
        if not st.has("family"):
            continue
        r = st.get("family")
        for cid, c in r["candidates"].items():
            v = r["validation"] if cid == r["chosen"] else {}
            rows.append({"part": part, "architecture": arch, "family": G.NAMES[fam], "id": cid, "role": c["role"], "setting": json.dumps(c["setting"], default=str), "screen_top3": c["screen_top3"],
                         "kept_for_all_folds": c["kept_for_all_folds"], "cv_top3": c.get("cv_top3"), "cv_top1": c.get("cv_top1"), "cv_auc": c.get("cv_auc"), "cv_fit_seconds": c.get("cv_fit_seconds"),
                         "chosen_for_validation": cid == r["chosen"], "valid_A_top3": v.get("h3_tickets"), "valid_A_hours": v.get("h3_hours"), "valid_B_1pct": v.get("c1_tickets"), "valid_B_hours": v.get("c1_hours"),
                         "valid_fit_seconds": v.get("fit_seconds_full")})
    return rows


def all_settings() -> pd.DataFrame:
    rows = rows_model_part("p1", "direct") + rows_model_part("p2", "mixed")
    p3 = EN.Store("p3", "_records")
    for k, r in p3.all().items():
        if "method" in r:
            rows.append({"part": "p3", "architecture": "kg", "family": r["method"], "id": k, "setting": json.dumps(r["setting"], default=str), "target": r["kind"], "cv_top3": r["cv_top3_tickets"],
                         "valid_F_or_T_hits": r["validation"]["named_in_top3"], "valid_hit_at_3": r["validation"]["hit_at_3"], "seconds": r["seconds"]})
    for k, r in EN.Store("p4", "settings").all().items():
        rows.append({"part": "p4", "architecture": "mixed", "family": r["detector"], "id": k, "setting": json.dumps(r["setting"], default=str), "stability": r["stability"], "cv_top3": r["cv_top3"], "cv_top1": r["cv_top1"],
                     "valid_A_top3": r["validation"]["h3_tickets"], "valid_B_1pct": r["validation"]["c1_tickets"], "seconds": r["seconds"]})
    for k, r in EN.Store("p7", "text").all().items():
        rows.append({"part": "p7", "architecture": "triage", "family": r["model"], "id": k, "setting": json.dumps(r["cfg"], default=str), "team_cv_hit1": r["team"]["cv_hit1_8"], "fix_cv_hit3": r["fix"]["cv_hit3_8"], "seconds": r["seconds"]})
    f7 = EN.Store("p7", "_final")
    if f7.has("final"):
        for sid, s in f7.get("final")["stack_settings"].items():
            rows.append({"part": "p7", "architecture": "triage", "family": "stacker", "id": sid, "setting": json.dumps(s)})
    f8 = EN.Store("p8", "_final")
    if f8.has("final"):
        for cid, c in f8.get("final")["candidates"].items():
            rows.append({"part": "p8", "architecture": "direct+sequence", "family": c["net"], "id": cid, "setting": json.dumps(c["setting"]), "screen_top3": c["screen_top3"], "kept_for_all_folds": c["kept_for_all_folds"],
                         "cv_top3": c.get("cv_top3"), "cv_top1": c.get("cv_top1"), "cv_auc": c.get("cv_auc")})
    df = pd.DataFrame(rows)
    df.to_csv(S.report_dir() / "all_settings.csv", index=False)
    return df


def part_table(part: str, arch: str) -> pd.DataFrame:
    rows = []
    for fam in G.ORDER:
        st = EN.Store(part, arch, fam, "_records")
        if not st.has("family"):
            continue
        r = st.get("family")
        c = r["candidates"][r["chosen"]]
        v = r["validation"]
        rows.append({"family": G.NAMES[fam], "settings tried": len(r["candidates"]), "run on all 5 folds": sum(1 for x in r["candidates"].values() if x["kept_for_all_folds"]), "chosen": json.dumps(r["chosen_setting"], default=str),
                     "CV top-3 (of 3,570)": c["cv_top3"], "A top-3 tickets": v["h3_tickets"], "A hours": v["h3_hours"], "top-1": v["h1_tickets"], "B 1% list": v["c1_tickets"], "B hours": v["c1_hours"],
                     "A diff vs current": v["vs_ref_h3_tickets_diff"], "A lo": v["vs_ref_h3_tickets_diff_lo"], "A hi": v["vs_ref_h3_tickets_diff_hi"],
                     "B diff": v["vs_ref_c1_tickets_diff"], "B lo": v["vs_ref_c1_tickets_diff_lo"], "B hi": v["vs_ref_c1_tickets_diff_hi"], "fit s (8 issues)": v.get("fit_seconds_full")})
    return pd.DataFrame(rows)


def seed_table(part: str, arch: str) -> pd.DataFrame:
    st = EN.Store(part, arch, "_final")
    if not st.has("final"):
        return pd.DataFrame()
    fin = st.get("final")
    rows = []
    for tag, res in [("XGBoost current", fin["current"])] + [(k, v) for k, v in fin["challengers"].items()]:
        for k in ["s0", "s1", "s2", "s3", "s4", "avg5"]:
            r = res[k]
            rows.append({"candidate": tag, "run": "5-seed average" if k == "avg5" else f"seed {k[1:]}", "A top-3": r["h3_tickets"], "A hours": r["h3_hours"], "B 1%": r["c1_tickets"], "B hours": r["c1_hours"],
                         "A diff": r["vs_ref_h3_tickets_diff"], "A lo": r["vs_ref_h3_tickets_diff_lo"], "A hi": r["vs_ref_h3_tickets_diff_hi"], "B diff": r["vs_ref_c1_tickets_diff"], "B lo": r["vs_ref_c1_tickets_diff_lo"], "B hi": r["vs_ref_c1_tickets_diff_hi"]})
    df = pd.DataFrame(rows)
    df.attrs["band_A"], df.attrs["band_B"] = fin["noise_band_A"], fin["noise_band_B"]
    return df


def build():
    df = all_settings()
    rp = S.report_dir()
    L: List[str] = []
    A = L.append
    A("# ALGO_WIDE_V1: wide search over every part (step 21-W)")
    A("")
    A("Written for the project owner. Company data only: no PC name, serial, user name, ticket number or ticket text. Validation W32-W36 scored once per chosen setting; no test (W37-W41) or live (W42-W43) week was read. "
      "All numbers are validation tickets of the frame world (1,359 scorable tickets, weights restore the fleet); hours = resolved minus opened, uncapped. Every setting tried is in `reports/algo_wide_v1/all_settings.csv`.")
    A("")
    A("## 0. Deviations from the brief (read first)")
    A("")
    for s in [
        "**Time cut chosen by the owner (4 Nov 2026):** the full brief was about 9-12 days at 4 workers; to have results the next day the owner chose a smaller search and raised the workers from 4 to 11 (the brief's cap was 4). Cuts: N = 15 random settings per family in parts 1-2 (CatBoost and logistic regression 8) instead of 60; PageRank 64 of 192 and ranker 48 of 144; text/triage TF-IDF 6 of 24 and stacker 4 of 12; sequence nets 16 of 48 per network; detectors as listed in part 4.",
        "**Single-core part 3 ran beside part 1** (the brief said one heavy process at a time).",
        "**Main / guard measures:** parts 1, 2, 8: main A, guard B; part 3: main F, guard T; part 4: A then B; part 5: Br main, A and B guard; part 6: B; part 7: main R, guard F.",
        "**Screening calibration:** on 2 of the 5 folds the isotonic calibration of one screened fold uses the other screened fold's out-of-fold scores (two weeks); the 5-fold CV uses the other eight weeks.",
        "**Reference candidates:** XGBoost has the current setting (step 16: lr 0.03, depth 3, 200 trees, subsample 0.8) as a candidate; the other families have their compare_v1 choice as a reference candidate. 'Current' in every difference is the registered step-16 choice (BASE) for part 1 and the registered mixed_v2 F3 for part 2.",
        "**Seeds:** 5 seeds (0-4) for the current XGBoost and the best 2 challengers (by CV) on validation; seeds 1-4 calibrate on the two folds that cover W28-W31. Noise band = range of the 5 seeds of the current choice.",
        "**Mixed (part 2) uses the family scores of mixed_v2** (stored); the detectors are not refitted there.",
    ]:
        A("- " + s)
    A("")
    p0 = Path("part0.md")  # scratch note, written by hand beside the run; absent = skipped
    if p0.exists():
        A(p0.read_text())
    A("## 1. Part 1: classifier, direct (A4, 924 inputs)")
    A("")
    A(md(part_table("p1", "direct")))
    A("")
    st = seed_table("p1", "direct")
    if len(st):
        A("### Seeds and 5-seed averages (part 1)")
        A("")
        A(md(st))
        A("")
        A(f"Noise band of the current choice (range over 5 seeds): A {st.attrs['band_A']:.0f} tickets, B {st.attrs['band_B']:.0f} tickets.")
        A("")
    p = rp / "decision_p1_direct.csv"
    if p.exists():
        A("### Decision rule, part 1")
        A("")
        A(md(pd.read_csv(p)[["name", "A_tickets", "B_tickets", "A_diff", "A_lo", "A_hi", "B_diff", "B_lo", "B_hi", "gain_over_noise_band", "interval_above_zero", "guard_not_below_zero", "qualifies", "replaces_current"]]))
        A("")
    A("## 2. Part 2: fusion classifier (mixed)")
    A("")
    A(md(part_table("p2", "mixed")))
    A("")
    st = seed_table("p2", "mixed")
    if len(st):
        A(md(st))
        A("")
    p = rp / "decision_p2_mixed.csv"
    if p.exists():
        A(md(pd.read_csv(p)[["name", "A_tickets", "B_tickets", "A_diff", "A_lo", "A_hi", "B_diff", "B_lo", "B_hi", "qualifies", "replaces_current"]]))
        A("")
    s2 = EN.Store("p2", "mixed", "_sets")
    if s2.has("sets"):
        x = s2.get("sets")
        A("### Fusion input sets with the best fusion setting")
        A("")
        A(md(pd.DataFrame([{"set": k, "CV top-3": x[k]["cv"]["top3"], "A top-3": (x[k]["validation"] or {}).get("h3_tickets"), "B 1%": (x[k]["validation"] or {}).get("c1_tickets")} for k in ("F1", "F2", "F3") if k in x])))
        A("")
    A("## 3. Part 3: fix type and team")
    A("")
    p = rp / "decision_p3.csv"
    A(md(pd.read_csv(p)) if p.exists() else "(not run)")
    A("")
    A("## 4. Part 4: detectors")
    A("")
    f4 = EN.Store("p4", "_final")
    if f4.has("final"):
        x = f4.get("final")
        A(md(pd.DataFrame([{"detector": a, "setting": json.dumps(r["setting"], default=str), "stability S": r["stability"], "CV top-3": r["cv_top3"], "A top-3": r["validation"]["h3_tickets"], "A diff vs current": r["validation"]["vs_ref_h3_tickets_diff"],
                            "lo": r["validation"]["vs_ref_h3_tickets_diff_lo"], "hi": r["validation"]["vs_ref_h3_tickets_diff_hi"], "B 1%": r["validation"]["c1_tickets"], "B diff": r["validation"]["vs_ref_c1_tickets_diff"],
                            "B lo": r["validation"]["vs_ref_c1_tickets_diff_lo"], "B hi": r["validation"]["vs_ref_c1_tickets_diff_hi"]} for a, r in x["chosen"].items()])))
    else:
        A("(not run)")
    A("")
    A("## 5. Part 5: calibration")
    A("")
    p = rp / "part5_calibration.csv"
    A(md(pd.read_csv(p), 4) if p.exists() else "(not run)")
    A("")
    A("## 6. Part 6: alert list")
    A("")
    p = rp / "part6_lists.csv"
    A(md(pd.read_csv(p)) if p.exists() else "(not run)")
    A("")
    A("## 7. Part 7: triage when the ticket opens")
    A("")
    p = rp / "decision_p7.csv"
    A(md(pd.read_csv(p)) if p.exists() else "(not run)")
    A("")
    A("## 8. Part 8: sequence models stacked into the direct model")
    A("")
    f8 = EN.Store("p8", "_final")
    if f8.has("final"):
        x = f8.get("final")
        v = x["validation"]
        A(md(pd.DataFrame([{"chosen": x["chosen"], "setting": json.dumps(x["chosen_setting"]), "A top-3": v["h3_tickets"], "A diff vs current": v["vs_ref_h3_tickets_diff"], "lo": v["vs_ref_h3_tickets_diff_lo"], "hi": v["vs_ref_h3_tickets_diff_hi"],
                            "B 1%": v["c1_tickets"], "B diff": v["vs_ref_c1_tickets_diff"], "B lo": v["vs_ref_c1_tickets_diff_lo"], "B hi": v["vs_ref_c1_tickets_diff_hi"]}])))
    else:
        A("(not run)")
    A("")
    out = Path("docs/build_log/ALGO_WIDE_V1.md")
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out
