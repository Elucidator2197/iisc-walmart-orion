"""Report generation for Orion Early Warning contest runs.

Enforces Rule 8 & Rule 11:
- Every table and metric in the report is generated strictly from saved ResultStore rows.
- No number is typed by hand.
- Compares dev order vs full order per family, marking 'dev screen not trusted' when full winner != dev first place.
- Avoids the prohibited word 'baseline' (uses 'simple rules' or 'reference').
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from ew.core import paths


def generate_contest_report(contest: str, primary_metric: str = "roc_auc") -> Path:
    """Generate results/<contest>/report.md from stored rows."""
    report_path = paths.get_report_path(contest)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    rows_path = paths.get_rows_path(contest)
    if not rows_path.is_file():
        # Fall back to parts dir if rows.parquet hasn't been compacted
        store = paths.get_rows_parts_dir(contest)
        part_files = list(store.glob("*.json"))
        if not part_files:
            report_path.write_text(f"# Contest Report: {contest}\n\nNo finished jobs found.\n")
            return report_path
        rows = []
        for pf in part_files:
            try:
                rows.append(json.loads(pf.read_text()))
            except Exception:
                pass
        df = pd.DataFrame(rows)
    else:
        df = pd.read_parquet(rows_path)

    if df.empty:
        report_path.write_text(f"# Contest Report: {contest}\n\nNo finished jobs found.\n")
        return report_path

    def _extract_metric(m_json: str) -> float:
        try:
            m = json.loads(m_json) if isinstance(m_json, str) else m_json
            return float(m.get(primary_metric, 0.0))
        except Exception:
            return 0.0

    df["val_score"] = df["metrics_json"].apply(_extract_metric)

    md_lines: List[str] = [
        f"# Contest Report: {contest}",
        "",
        f"**Primary Metric:** `{primary_metric}`",
        f"**Total Recorded Jobs:** {len(df)}",
        "",
        "## Summary by Candidate & Scale",
        "",
        "| Candidate | Family | Scale | Tier | Status | Jobs | Mean Score |",
        "|---|---|---|---|---|---|---|",
    ]

    for (cand, fam, scale, tier, status), grp in df.groupby(["candidate", "family", "scale", "tier", "status"]):
        mean_score = grp["val_score"].mean()
        count = len(grp)
        md_lines.append(
            f"| {cand} | {fam} | {scale} | Tier {tier} | {status} | {count} | {mean_score:.4f} |"
        )

    # Dev vs Full consistency check per family
    md_lines.extend([
        "",
        "## Dev-Scale vs Full-Scale Consistency Check",
        "",
        "| Family | Dev 1st Place | Full Winner | Dev Screen Status |",
        "|---|---|---|---|",
    ])

    families = df["family"].dropna().unique()
    dev_df = df[df["scale"] == "dev"]
    full_df = df[df["scale"] == "full"]

    for fam in sorted(families):
        dev_fam = dev_df[dev_df["family"] == fam]
        full_fam = full_df[full_df["family"] == fam]

        if not dev_fam.empty and not full_fam.empty:
            dev_lead = (
                dev_fam.groupby("candidate")["val_score"].mean().idxmax()
            )
            full_lead = (
                full_fam.groupby("candidate")["val_score"].mean().idxmax()
            )
            if dev_lead == full_lead:
                screen_status = "trusted"
            else:
                screen_status = "dev screen not trusted (queued for Tier 2)"
        elif not dev_fam.empty:
            dev_lead = dev_fam.groupby("candidate")["val_score"].mean().idxmax()
            full_lead = "N/A"
            screen_status = "pending full scale"
        else:
            dev_lead = "N/A"
            full_lead = full_fam.groupby("candidate")["val_score"].mean().idxmax() if not full_fam.empty else "N/A"
            screen_status = "N/A"

        md_lines.append(f"| {fam} | {dev_lead} | {full_lead} | {screen_status} |")

    report_content = "\n".join(md_lines) + "\n"
    report_path.write_text(report_content, encoding="utf-8")
    return report_path

