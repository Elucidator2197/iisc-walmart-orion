#!/usr/bin/env python3
"""Prompt D3: rows, PCs and gz size per query and week, read from the pull log (no data file is opened).
Writes runs/2026-10-24_D3/week_coverage.csv and prints one line per query: weeks, median PCs, and the weeks whose PC count is under half
of the usual level, the 90th percentile of the weeks (a coverage gap of the source table, not a download fault)."""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
PAT = re.compile(r"\[run\] (d3_\w+) (\d{4}-W\d\d): ([\d,]+) rows, ([\d,]+) PCs, ([\d,]+) MB gz")


def main():
    last = {}
    for line in (RUN / "pull_bq_D3.log").read_text(errors="replace").splitlines():
        m = PAT.search(line)
        if m:
            q, wk, rows, pcs, mb = m.groups()
            last[(q, wk)] = (q, wk, int(rows.replace(",", "")), int(pcs.replace(",", "")), int(mb.replace(",", "")))  # a resumed week overwrites the first line
    df = pd.DataFrame(sorted(last.values()), columns=["query", "week", "rows", "pcs", "mb_gz"])
    df["rows_per_pc"] = (df.rows / df.pcs).round(2)
    ref = df.groupby("query").pcs.transform(lambda x: x.quantile(0.9))      # the usual level of the query (the median would sit inside a long gap)
    df["ref_pcs_p90"] = ref.round().astype(int)
    df["low_coverage"] = df.pcs < 0.5 * ref
    df.to_csv(RUN / "week_coverage.csv", index=False)
    for q, g in df.groupby("query"):
        low = g[g.low_coverage]
        txt = f"{q}: {len(g)} weeks {g.week.min()}..{g.week.max()}, usual level (90th percentile) {int(g.ref_pcs_p90.iloc[0]):,} PCs/week, max {g.pcs.max():,}"
        if len(low):
            txt += f"; {len(low)} weeks under half of that ({low.week.min()}..{low.week.max()}, median {int(low.pcs.median()):,} PCs/week)"
        print(txt)


if __name__ == "__main__":
    main()
