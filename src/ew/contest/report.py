"""Report generation for Orion Early Warning contest runs.

Every table is first saved as a CSV under results/<contest>/tables/ and the report.md is rendered
from those saved files; no number is typed by hand (rules 8 and 11). For each family the dev order
is printed next to the full order, and a family is marked 'dev screen not trusted' when its
full-scale winner was not its dev first place (the rest of its grid is then queued for Tier 2).
Only rows of the current code, settings and frames are reported (the count of the others is stated); a failed, skipped or trimmed row is counted in the jobs-by-status
table and never enters a mean or an order (AG8 decision 2).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest import current as CU
from ew.contest import selector
from ew.core import paths


def _label(entry: Dict[str, Any]) -> str:
    return f"{entry['candidate']} {json.dumps(entry['setting'], sort_keys=True)}"


def _save(contest: str, name: str, df: pd.DataFrame) -> pd.DataFrame:
    path = paths.get_table_path(contest, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return pd.read_csv(path)


def _md(df: pd.DataFrame) -> List[str]:
    if df.empty:
        return ["(none)"]
    head = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "---|" * len(df.columns)
    body = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return [head, sep] + body


def generate_contest_report(contest: str, rules: Dict[str, Any], current: Optional[CU.Current] = None) -> Path:
    """Write results/<contest>/report.md (and its tables) from the stored rows of the current code, settings and frames."""
    report_path = paths.get_report_path(contest)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    parts_dir = paths.get_rows_parts_dir(contest)
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(parts_dir.glob("*.json"))]
    metric = rules["metric"]
    if not rows:
        report_path.write_text(f"# Contest report: {contest}\n\nNo finished jobs found.\n", encoding="utf-8")
        return report_path
    df = pd.DataFrame(rows)
    stale = int(CU.reasons(df, current).str.endswith("hash differs").sum()) if current is not None else 0
    if stale:
        df = CU.fresh(df, current).reset_index(drop=True)
    if df.empty:
        report_path.write_text(f"# Contest report: {contest}\n\nNo finished jobs of the current code, settings and frames. {stale} stored row(s) belong to other "
                               f"code, settings or frames; they are kept and not used.\n", encoding="utf-8")
        return report_path

    def _score(m: str) -> float:
        return float(json.loads(m).get(metric, float("nan")))

    df["score"] = df["metrics_json"].apply(_score)

    summary = (
        df[df["status"] == "ok"].groupby(["scale", "candidate", "family", "tier", "status"])
        .agg(jobs=("key", "count"), mean_score=("score", "mean"), seconds=("seconds", "sum"))
        .reset_index()
        .round(4)
    )
    summary = _save(contest, "summary_by_candidate", summary)
    status_counts = _save(contest, "status_counts",
                          df.groupby(["scale", "stage", "status"]).size().reset_index(name="jobs"))

    dev_table = selector.setting_table(df, "dev", metric, current)
    full_table = selector.setting_table(df, "full", metric, current)
    screen = selector.family_screen(dev_table, full_table)

    order_rows = []
    verdict_rows = []
    queue_rows = []
    for fam, v in screen.items():
        n = max(len(v["dev_order"]), len(v["full_order"]))
        for i in range(n):
            d = v["dev_order"][i] if i < len(v["dev_order"]) else None
            f = v["full_order"][i] if i < len(v["full_order"]) else None
            order_rows.append({
                "family": fam, "place": i + 1,
                "dev_setting": _label(d) if d else "", "dev_mean": round(d["mean_metric"], 4) if d else "",
                "full_setting": _label(f) if f else "", "full_mean": round(f["mean_metric"], 4) if f else "",
            })
        text = {"trusted": "trusted", "untrusted": "dev screen not trusted",
                "pending": "pending full scale"}[v["verdict"]]
        verdict_rows.append({"family": fam, "dev_first": _label(v["dev_order"][0]) if v["dev_order"] else "",
                             "full_first": _label(v["full_order"][0]) if v["full_order"] else "",
                             "verdict": text})
        if v["verdict"] == "untrusted":
            queue_rows.append({"family": fam, "action": "rest of grid queued for Tier 2 at full scale"})
    orders = _save(contest, "dev_vs_full_order", pd.DataFrame(
        order_rows, columns=["family", "place", "dev_setting", "dev_mean", "full_setting", "full_mean"]))
    verdicts = _save(contest, "family_verdicts", pd.DataFrame(
        verdict_rows, columns=["family", "dev_first", "full_first", "verdict"]))
    queue = _save(contest, "tier2_queue", pd.DataFrame(queue_rows, columns=["family", "action"]))

    lines = [
        f"# Contest report: {contest}",
        "",
        f"Metric: `{metric}`. Rows of the current code, settings and frames: {len(df)}; rows of other code, settings or frames (kept, not used): {stale}.",
        "",
        "## Jobs by scale, stage and status",
        "",
        *_md(status_counts),
        "",
        "## Summary by candidate",
        "",
        *_md(summary),
        "",
        "## Dev order next to full order, per family",
        "",
        *_md(orders),
        "",
        "## Family verdicts",
        "",
        *_md(verdicts),
        "",
        "## Tier 2 queue",
        "",
        *_md(queue),
        "",
    ]
    winner_path = paths.get_winner_path(contest, "full")
    lines.append("## Winner")
    lines.append("")
    if winner_path.is_file():
        w = json.loads(winner_path.read_text(encoding="utf-8"))
        lines.append(f"{w['setting']['candidate']} {json.dumps(w['setting']['params'], sort_keys=True)}: "
                     f"mean {metric} {round(w['numbers']['mean_metric'], 4)}, rule {w['rule']}, tie {w['tie_flag']}.")
    else:
        lines.append("No full-scale winner yet (winner.json is written from full-scale rows only).")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path
