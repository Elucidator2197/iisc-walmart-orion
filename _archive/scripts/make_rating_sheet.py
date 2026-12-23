#!/usr/bin/env python3
"""Engineer rating sheet (SHOULD item): today's High and Elevated alerts with empty columns for an engineer to rate
whether each alert was useful. Devices appear only as salted hashes; the engineer looks the device up in the
dashboard (Device 360 accepts the same key through the API) or asks the analyst for the hostname.

Output: outputs/labelling/engineer_rating_sheet.csv and engineer_rating_guide.md
Usage: python3 scripts/make_rating_sheet.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

OUT = _paths("scripts.make_rating_sheet")["OUT"]
RATE = _cfg("scripts", "make_rating_sheet")["RATE"]


def top_reasons(drivers, n=3):
    try:
        d = json.loads(drivers) if isinstance(drivers, str) else list(drivers)
    except ValueError:
        return ""
    return "; ".join(f"{x['label']} {x['value']:.0f}{(' ' + x['unit']) if x.get('unit') else ''} "
                     f"(normal {x['normal_low']:.0f}-{x['normal_high']:.0f})" for x in d[:n])


def main():
    a = pd.read_parquet(C.ALERTS)
    a = a[a["tier"].isin(["High", "Elevated"])].sort_values("rank")
    sheet = pd.DataFrame({"device_key": [A.key(h) for h in a["host"]], "tier": a["tier"].to_numpy(),
                          "rank": a["rank"].to_numpy(), "risk": a["risk"].round(3).to_numpy(),
                          "scored_on": a["scored_at"].dt.date.astype(str).to_numpy(),
                          "likely_issue": a["likely_issue"].to_numpy(),
                          "why (top readings)": [top_reasons(d) for d in a["drivers"]],
                          "model": a["model"].to_numpy()})
    for c in RATE:
        sheet[c] = ""
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(OUT / "engineer_rating_sheet.csv", index=False)
    guide = ["# Engineer rating sheet - how to fill it in", "",
             f"{len(sheet)} alerts from {sheet['scored_on'].iat[0]} (High = top 10, Elevated = next 40). For each "
             "row, check the device (dashboard Device 360, or ask the analyst for the hostname), then fill in:", ""]
    guide += [f"- **{k}**: {v}" for k, v in RATE.items()]
    guide += ["", "Rate within 14 days of the alert. Do not write names, hostnames or ticket text in the comment. "
              "Results feed the field-precision number on the Feedback page and the thesis (engineer-rated "
              "usefulness, with a Wilson CI)."]
    (OUT / "engineer_rating_guide.md").write_text("\n".join(guide) + "\n", encoding="utf-8")
    print(f"wrote {len(sheet)} rows to {(OUT / 'engineer_rating_sheet.csv').relative_to(C.ROOT)} (+ guide)")


if __name__ == "__main__":
    main()
