#!/usr/bin/env python3
"""Prompt D3 check: are the pulled columns filled and plausible? For every Orion query read two weekly files (the newest week and one about
ten weeks earlier, or the oldest if fewer) with pyarrow and write per column: rows, non-null share, min, max (numbers) or distinct values
(texts, capped at 1,000). Writes runs/2026-10-24_D3/sanity_columns.csv and sanity_queries.csv (one row per query: columns that are all empty in
BOTH weeks, negative days-since values, share of rows with a null host). No data rows are printed or stored (only statistics)."""
import csv
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.json as pj

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_specs import SPECS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
INC = ROOT / "data" / "incoming"


def read(p):
    with pa.input_stream(str(p), compression="gzip") as f:
        return pj.read_json(f)


def stats(t):
    out = {}
    n = t.num_rows
    for name in t.column_names:
        c = t[name]
        nn = n - c.null_count
        row = {"rows": n, "non_null_share": round(nn / max(n, 1), 4), "min": "", "max": "", "distinct": ""}
        if nn and (pa.types.is_integer(c.type) or pa.types.is_floating(c.type)):
            mm = pc.min_max(c).as_py()
            row["min"], row["max"] = mm["min"], mm["max"]
        elif nn and pa.types.is_string(c.type):
            row["distinct"] = min(len(pc.unique(c.drop_null())), 1000)
        out[name] = row
    return out


def main():
    cols, qrows = [], []
    for q, s in SPECS.items():
        if s["kind"] == "domain":
            continue
        files = sorted((INC / s["pull"]).glob(f"orion_week_*/{s['out_table']}.jsonl.gz"), reverse=True)
        files = [f for f in files if (f.parent / f"{s['out_table']}.done").exists()]        # finished parts only
        if not files:
            continue
        pick = [files[0]] + ([files[min(10, len(files) - 1)]] if len(files) > 1 else [])
        per = []
        for f in pick:
            t = read(f)
            st = stats(t)
            per.append(st)
            for name, row in st.items():
                cols.append({"query": q, "week": f.parent.name.replace("orion_week_", ""), "column": name, **row})
        names = list(per[0])
        empty = [n for n in names if all(p.get(n, {"non_null_share": 0})["non_null_share"] == 0 for p in per)]
        neg = [n for n in names if (n.endswith("days_ago") or "days_since" in n or n.endswith("_lag_days") or n.startswith("cert_expires") or n.endswith("age_days_max"))
               and any(isinstance(p.get(n, {}).get("min"), (int, float)) and p[n]["min"] < 0 for p in per)]
        hostnull = per[0].get("host", {}).get("non_null_share", "")
        qrows.append({"query": q, "weeks_read": ",".join(f.parent.name.replace("orion_week_", "") for f in pick), "columns": len(names),
                      "rows_week_1": per[0][names[0]]["rows"], "all_empty_columns": len(empty), "all_empty_names": ";".join(empty)[:300],
                      "negative_days_columns": ";".join(neg), "host_non_null_share": hostnull})
        print(f"{q}: {len(names)} columns, {len(empty)} all empty, negative-days columns {len(neg)}", file=sys.stderr)
    with open(RUN / "sanity_columns.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["query", "week", "column", "rows", "non_null_share", "min", "max", "distinct"])
        w.writeheader()
        w.writerows(cols)
    with open(RUN / "sanity_queries.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(qrows[0]))
        w.writeheader()
        w.writerows(qrows)


if __name__ == "__main__":
    main()
