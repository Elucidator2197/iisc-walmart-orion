#!/usr/bin/env python3
"""Prompt 11e step 1 (part 2): the memory-pressure test and the column table in docs/DATA_CATALOG.md.

Memory pressure (memory_pressure_avg) has no value on 89% of fleet PC-days (Prompt 11d). Tested on the fleet folds:
  keep  - as now: 9 summaries; a reading missing for the whole window counts as missing (MissingAsMissing);
  drop  - the 9 mem_pressure inputs left out (held constant inside the model wrapper).
Decision rule: the switching threshold of Prompt 11d's noise test (+0.008 on the fold mean): drop only if dropping
gains at least 0.008; else keep (no change).
The column table (runs/2026-10-24_11e/step1_columns.csv) is written to docs/DATA_CATALOG.md between the markers
<!-- 11e column table start --> and <!-- 11e column table end -->.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
from orion_ew.common import config as C  # noqa: E402

START, END = "<!-- 11e column table start -->", "<!-- 11e column table end -->"


def mem_pressure_test():
    t = P.Timer("11e step 1 memory pressure test")
    f = P.base_frame()
    base = P.baseline(f)
    cfg = json.loads(json.dumps(P.CFG))
    cfg["drop_readings"] = ["mem_pressure"]
    drop = P.fold_scores(f, f[C.FEATURE_COLS].to_numpy(float), "drop_mem_pressure", "11e step 1 memory pressure", cfg=cfg)
    gains = [d["auc"] - b["auc"] for d, b in zip(drop, base)]
    mean = float(np.mean(gains))
    dec = "drop" if mean >= 0.008 else "keep (missing as missing)"
    cov = float(np.isfinite(f["mem_pressure_mean"]).mean())
    res = {"keep_folds": base, "drop_folds": drop, "gain_of_dropping": gains, "mean_gain_of_dropping": mean,
           "rule": "drop only if dropping gains >= +0.008 (Prompt 11d switching threshold)", "decision": dec,
           "examples_with_any_mem_pressure_in_window": cov}
    P.add_rows([P.row("11e step 1 memory pressure", "leave out the 9 mem_pressure inputs", "drop mem_pressure", d["fold"], k,
                      d[k], dec, "runs/2026-10-24_11e/11e_step1_mem_pressure.json")
                for d in drop for k in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct")]
               + [P.row("11e step 1 memory pressure", "leave out the 9 mem_pressure inputs", "drop mem_pressure",
                        "mean of 4 folds", "auc_gain", mean, dec, "runs/2026-10-24_11e/11e_step1_mem_pressure.json")])
    P.save("11e_step1_mem_pressure", res)
    t.done()
    P.log("mem pressure: gains", [round(g, 4) for g in gains], round(mean, 4), dec)
    return res


def catalog(mp):
    df = pd.read_csv(P.RUN / "step1_columns.csv")
    unt = pd.read_csv(P.RUN / "step1_untested_columns.csv")
    s7 = P.RUN / "11e_step7_near_misses.json"
    s7r = json.loads(s7.read_text()) if s7.exists() else {}
    f = lambda x: "" if pd.isna(x) or x == "" else (f"{x:.1%}" if isinstance(x, float) else f"{int(x):,}")  # noqa: E731
    L = [START, "", "## Column table (Prompt 11e step 1, 24 Oct)", "",
         "*Written by `scripts/p11e_step1_catalog.py` from a full scan of every fleet raw file "
         "(`scripts/p11e_step1_columns.py`; one DuckDB query per table and weekly file). Every number is in "
         "`runs/2026-10-24_11e/step1_columns.csv`.*", "",
         "- **Stored type**: the JSON type of the raw value (the store reads every raw value as text); the 11d2 details "
         "are parquet strings.",
         "- **Kind**: number, category, list of names, free text, date or version, ID (rules and overrides in the scanner).",
         "- **Share of PCs**: share of the 349,720 population PCs with at least one value (not a missing marker); "
         "**share of PC-days**: share of the population's telemetry PC-days of the same weeks (weekly users: share of "
         "PC-weeks in the table).",
         "- **Failed to number**: values that are neither empty nor a missing marker ([no results], n/a, 'Not Available "
         "...', errors) and give no number under `ingest.parse_value` (expected for categories, names, text and IDs).",
         "- **Tested as input**: the decision and its result, or **NO tested decision** (these joined step 7).", "",
         "| table | pull | column | stored type | kind | weeks | non-empty | markers | failed to number | PCs | PC-days | how it becomes numbers today | tested as input |",
         "|---|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|"]
    for r in df.itertuples():
        L.append(f"| {r.table} | {r.pull} | `{r.column}` | {r.stored_type} | {r.kind} | {r.weeks} | {f(r.non_empty_values)} | "
                 f"{f(r.missing_markers)} | {f(r.failed_to_number)} | {f(r.share_pcs)} | {f(r.share_pc_days)} | "
                 f"{r.how_it_becomes_numbers} | {r.tested_as_input} |")
    L += ["", "### Columns with no tested decision before Prompt 11e (tested in step 7)", "",
          "| table | column | kind | PCs | result in step 7 |", "|---|---|---|---:|---|"]
    res7 = s7r.get("untested_columns", {})
    for r in unt.itertuples():
        x = res7.get(f"{r.table}/{r.column}", {})
        L.append(f"| {r.table} | `{r.column}` | {r.kind} | {f(r.share_pcs)} | "
                 f"{x.get('summary', 'see step 7 (untested group)') if x else 'see step 7 (untested group)'} |")
    g = mp["mean_gain_of_dropping"]
    L += ["", "### Memory pressure (89% of PC-days missing)", "",
          f"Tested on the fleet folds: leaving the 9 mem_pressure inputs out changes the fold mean by {g:+.4f} "
          f"(folds {' / '.join(f'{x:+.4f}' for x in mp['gain_of_dropping'])}); "
          f"{mp['examples_with_any_mem_pressure_in_window']:.1%} of examples have any mem_pressure value in their window. "
          f"{mp.get('finding', '')} Decision: **{mp['decision']}** (rule: {mp['rule']}). Source: "
          "`runs/2026-10-24_11e/11e_step1_mem_pressure.json`.", "", END]
    p = ROOT / "docs" / "DATA_CATALOG.md"
    s = p.read_text()
    if START in s:
        s = s[:s.index(START)] + "\n".join(L) + s[s.index(END) + len(END):]
    else:
        s = s.rstrip() + "\n\n" + "\n".join(L) + "\n"
    p.write_text(s)
    P.log("DATA_CATALOG.md column table written:", len(df), "columns")


if __name__ == "__main__":
    mp = json.loads((P.RUN / "11e_step1_mem_pressure.json").read_text()) if "--catalog-only" in sys.argv else mem_pressure_test()
    if "--test-only" not in sys.argv:
        catalog(mp)
