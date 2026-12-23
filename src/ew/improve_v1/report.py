"""Tables of improve_v1: every saved variant against BASE (tickets with paired 95% intervals, hours, days of warning, per issue, fit time, training-week cv), written as CSV and Markdown under reports/improve_v1/."""

from __future__ import annotations

import json
from typing import Dict, List

import numpy as np
import pandas as pd

from ew.improve_v1 import core as C
from ew.improve_v1 import settings as S

GROUPS = [
    ("noise (same setup, other seeds)", lambda n: n.startswith("BASE_refit")),
    ("learning curve (last weeks of training)", lambda n: n.startswith("curve_")),
    ("input windows and extra weeks", lambda n: n.startswith("window") or n.startswith("refit")),
    ("S2 calibration", lambda n: n.startswith("cal_")),
    ("S3 healthy sampling", lambda n: n.startswith("s3_")),
    ("S4 summary groups dropped", lambda n: n.startswith("s4_")),
    ("S5 history look-backs", lambda n: n.startswith("s5_")),
    ("S6 input rules", lambda n: n.startswith("s6_")),
    ("L1 fleet-context inputs", lambda n: n.startswith("l1_")),
    ("L2 train for the top of the list", lambda n: n.startswith("l2_")),
    ("L4 all PC-weeks", lambda n: n.startswith("l4_")),
    ("L5 recency weights", lambda n: n.startswith("l5_")),
    ("L7 sequence score stacked (step 21 scores, not refitted)", lambda n: n.startswith("l7_")),
    ("L6 14-day label (separate question)", lambda n: n.startswith("l6_")),
    ("combinations of the best levers", lambda n: n.startswith("combo_")),
]


def load_all() -> Dict[str, Dict]:
    out = {}
    for d in sorted(S.sub("variants").iterdir()):
        p = d / "result.json"
        if p.exists():
            out[d.name] = json.loads(p.read_text())
    return out


def row(name: str, r: Dict, is_base: bool = False) -> Dict:
    o = {"variant": name, "description": r.get("description", ""), "inputs": r.get("n_inputs"), "training_rows": r.get("n_train_rows"), "cv_top3_tickets_training_weeks": r.get("cv_top3_tickets"),
         "fit_seconds": r.get("fit_seconds")}
    for k, lab in (("h3", "top3"), ("h1", "top1"), ("c025", "catch_0.25pct"), ("c1", "catch_1pct"), ("c5", "catch_5pct")):
        o[f"{lab}_tickets"] = r.get(f"{k}_tickets")
        o[f"{lab}_hours"] = r.get(f"{k}_hours")
        if not is_base:
            o[f"{lab}_tickets_vs_base"] = r.get(f"vs_base_{k}_tickets_diff")
            o[f"{lab}_tickets_vs_base_lo"] = r.get(f"vs_base_{k}_tickets_diff_lo")
            o[f"{lab}_tickets_vs_base_hi"] = r.get(f"vs_base_{k}_tickets_diff_hi")
            o[f"{lab}_hours_vs_base"] = r.get(f"vs_base_{k}_hours_diff")
            o[f"{lab}_hours_vs_base_lo"] = r.get(f"vs_base_{k}_hours_diff_lo")
            o[f"{lab}_hours_vs_base_hi"] = r.get(f"vs_base_{k}_hours_diff_hi")
        if k in ("c025", "c1", "c5"):
            o[f"{lab}_median_days_of_warning"] = r.get(f"{k}_median_days_of_warning")
    o["roc_auc_mean"] = r.get("roc_auc_mean")
    return o


def table_md(df: pd.DataFrame, cols: List[str]) -> str:
    cols = [c for c in cols if c in df.columns]
    L = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df[cols].iterrows():
        L.append("| " + " | ".join("" if (isinstance(x, float) and np.isnan(x)) else (f"{x:,.0f}" if isinstance(x, (int, float, np.floating, np.integer)) and abs(x) >= 100 else (f"{x:.3f}" if isinstance(x, (float, np.floating)) else str(x))) for x in r) + " |")
    return "\n".join(L) + "\n"


def compact(name: str, r: Dict, base: bool = False) -> Dict:
    def cell(k):
        v = r[f"{k}_tickets"]
        if base:
            return f"{v:,.0f}"
        d, lo, hi = r[f"vs_base_{k}_tickets_diff"], r[f"vs_base_{k}_tickets_diff_lo"], r[f"vs_base_{k}_tickets_diff_hi"]
        return f"{v:,.0f} ({d:+,.0f} [{lo:+,.0f}, {hi:+,.0f}])"

    def hrs(k):
        v = r[f"{k}_hours"]
        if base:
            return f"{v:,.0f}"
        return f"{v:,.0f} ({r[f'vs_base_{k}_hours_diff']:+,.0f})"
    return {"variant": name, "top-3 tickets": cell("h3"), "top-3 hours": hrs("h3"), "top-1 tickets": cell("h1"), "catch 0.25%": cell("c025"), "catch 1%": cell("c1"), "1% hours": hrs("c1"), "catch 5%": cell("c5"),
            "5% hours": hrs("c5"), "days of warning 1% / 5%": f"{r.get('c1_median_days_of_warning', float('nan')):.2f} / {r.get('c5_median_days_of_warning', float('nan')):.2f}",
            "inputs": r.get("n_inputs"), "train rows": r.get("n_train_rows"), "cv top-3 (train)": r.get("cv_top3_tickets"), "fit s": f"{r['fit_seconds']:,.0f}" if r.get("fit_seconds") == r.get("fit_seconds") and r.get("fit_seconds") is not None else ""}


def per_issue(name: str, r: Dict, base: Dict) -> List[Dict]:
    out = []
    for i in range(S.K):
        o = {"variant": name, "issue": S.SHORT[i], "tickets": base[f"issue{i}_tickets"]}
        for k, lab in (("h3", "top3"), ("h1", "top1"), ("c025", "catch_0.25pct"), ("c1", "catch_1pct"), ("c5", "catch_5pct")):
            o[lab] = r[f"issue{i}_{k}"]
            o[f"{lab}_vs_base"] = r[f"issue{i}_{k}"] - base[f"issue{i}_{k}"]
        out.append(o)
    return out


def run(log=S.log) -> None:
    od = S.report_dir()
    allr = load_all()
    base = C.base_result()
    rows, comp, pis = [row("BASE", base, True)], [compact("BASE", base, True)], []
    md = ["# improve_v1: variants against BASE (validation W32-W36)\n",
          "BASE = direct A4 (step-16 XGBoost), weekly Saturday list, isotonic calibration on W28-W31. Tickets are the validation tickets (1,359 scorable). In brackets: the difference to BASE with its paired 95% interval (1,000 resamples of PCs). "
          "The same setup refitted with another seed moves the catch at 5% by up to 18 tickets and the top 3 by 10 (see the noise rows): read differences of that size as noise.\n"]
    shown = set()
    for title, pick in GROUPS:
        names = [n for n in allr if pick(n)]
        if not names:
            continue
        md.append(f"\n## {title}\n")
        rr = [compact("BASE", base, True)] + [compact(n, allr[n]) for n in names]
        md.append(table_md(pd.DataFrame(rr), list(rr[0].keys())))
        for n in names:
            shown.add(n)
            rows.append(row(n, allr[n]))
            pis += per_issue(n, allr[n], base)
    rest = [n for n in allr if n not in shown and n != "BASE"]
    if rest:
        md.append("\n## other\n")
        rr = [compact("BASE", base, True)] + [compact(n, allr[n]) for n in rest]
        md.append(table_md(pd.DataFrame(rr), list(rr[0].keys())))
        for n in rest:
            rows.append(row(n, allr[n]))
            pis += per_issue(n, allr[n], base)
    pd.DataFrame(rows).to_csv(od / "variants_all.csv", index=False)
    pd.DataFrame(pis).to_csv(od / "variants_per_issue.csv", index=False)
    (od / "variants_tables.md").write_text("\n".join(md), encoding="utf-8")
    log(f"report: {len(allr)} variants -> variants_all.csv, variants_per_issue.csv, variants_tables.md")
