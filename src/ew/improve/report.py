"""Tables of improve_v2: every improvement alone and the combination against BASE (main list = per-issue budgets, fleet list = reference), the decision table, and the final configs/improvements.yaml."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import pandas as pd

from ew.core import paths
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import settings as S

NAMES = {"top 3 named": "h3", "top 1 named": "h1", "caught at 0.25%": "c025", "caught at 1%": "c1", "caught at 5%": "c5"}
TITLE = {"I1": "triage at ticket time", "I2": "cleaner healthy examples", "I3": "any-ticket first, then the issue", "I4": "low-reading PCs", "I5": "calibration weeks per issue (per-issue choice)",
         "I5_driver_w26_31": "calibration: Driver on W26-W31", "I6": "seed averaging (5 seeds)", "I7": "problems-fixed measure", "combination": "the kept improvements together"}


def fmt(d, lo, hi):
    return f"{d:+.0f} [{lo:+.0f}, {hi:+.0f}]"


def table(label: str) -> pd.DataFrame:
    r, b = PI.vdir(label) / "result.json", PI.vdir("base") / "result.json"
    r, b = json.loads(r.read_text()), json.loads(b.read_text())
    rows = []
    for lst, key in (("main list (per-issue budgets)", "main"), ("fleet list (reference)", "fleet")):
        v = r.get(f"{key}_vs_base")
        for nm, k in NAMES.items():
            rec = {"list": lst, "measure": nm, "BASE tickets": b[key][f"{k}_tickets"], f"{label} tickets": r[key][f"{k}_tickets"]}
            if v:
                rec["difference tickets [95% interval]"] = fmt(v[f"{k}_tickets_diff"], v[f"{k}_tickets_diff_lo"], v[f"{k}_tickets_diff_hi"])
            rec["BASE hours"] = round(b[key][f"{k}_hours"])
            rec[f"{label} hours"] = round(r[key][f"{k}_hours"])
            if v:
                rec["difference hours [95% interval]"] = fmt(v[f"{k}_hours_diff"], v[f"{k}_hours_diff_lo"], v[f"{k}_hours_diff_hi"])
            if k in ("c025", "c1", "c5"):
                rec["median days of warning"] = f"{b[key][f'{k}_median_days_of_warning']:.2f} / {r[key][f'{k}_median_days_of_warning']:.2f}"
            rows.append(rec)
    return pd.DataFrame(rows)


def per_issue(label: str) -> pd.DataFrame:
    r, b = (json.loads((PI.vdir(x) / "result.json").read_text()) for x in (label, "base"))
    rows = []
    for i in range(S.K):
        rows.append({"issue": S.SHORT[i], "tickets": b["main"][f"issue{i}_tickets"], "BASE top-3": b["main"][f"issue{i}_h3"], f"{label} top-3": r["main"][f"issue{i}_h3"], "BASE 1%": b["main"][f"issue{i}_c1"], f"{label} 1%": r["main"][f"issue{i}_c1"],
                     "BASE 5%": b["main"][f"issue{i}_c5"], f"{label} 5%": r["main"][f"issue{i}_c5"]})
    return pd.DataFrame(rows)


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if (isinstance(v, float) and pd.isna(v)) else (f"{v:,.4g}" if isinstance(v, float) and abs(v) < 1 else (f"{v:,.0f}" if isinstance(v, (int, float)) else str(v))) for v in r.tolist()) + " |")
    return "\n".join(out)


def write_yaml(enabled: List[str]) -> None:
    p = paths.get_root() / "configs" / "improvements.yaml"
    s = p.read_text()
    base_ids = sorted({e.partition("@")[0] for e in enabled})
    for iid in ["I1", "I2", "I3", "I4", "I5", "I6", "I7"]:
        on = "true" if iid in base_ids else "false"
        s = re.sub(rf"(\n{iid}:\n  enabled: )(true|false)", rf"\g<1>{on}", s)
    # the I5 setting that was kept
    for e in enabled:
        if e.startswith("I5@"):
            s = s.replace("settings: {mode: per_issue_cv}", "settings: {mode: " + e.partition("@")[2] + "}")
    p.write_text(s)


def run(log=S.log) -> None:
    od = S.report_dir()
    md_parts = ["# improve_v2: tables\n"]
    labels = [l for l in ["I2", "I3", "I4", "I5", "I5_driver_w26_31", "I6"] if (PI.vdir(l) / "result.json").exists()]
    comb = [d.name for d in S.sub("runs").iterdir() if d.is_dir() and d.name not in labels + ["base", "I1", "I7", "I1_I7"] and (d / "result.json").exists()]
    for l in labels + comb:
        t = table(l)
        t.to_csv(od / f"table_{l}.csv", index=False)
        per_issue(l).to_csv(od / f"table_{l}_per_issue.csv", index=False)
        md_parts += [f"\n## {l}: {TITLE.get(l, 'combination')}\n", md(t), "\nPer issue (main list):\n", md(per_issue(l))]
        notes = json.loads((PI.vdir(l) / "result.json").read_text()).get("notes", {})
        keep = {k: v for k, v in notes.items() if k not in ("shares",) and not k.startswith("I1")}
        if keep:
            md_parts.append("\nNotes: `" + json.dumps(keep, default=float)[:1500] + "`\n")
    (od / "tables.md").write_text("\n".join(md_parts), encoding="utf-8")
    log(f"report: {len(labels + comb)} runs -> tables.md")
