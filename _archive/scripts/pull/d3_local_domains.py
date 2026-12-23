#!/usr/bin/env python3
"""Prompt D3 (free, local): category domains and value formats from the raw rows already on disk (data/raw/orion), so the
pivot lists of the D3 queries are known without scanning BigQuery. Writes only value counts of low-cardinality columns and
value-shape patterns (digits -> N), never data rows."""
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

import orjson

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "runs" / "2026-10-24_D3" / "domains_local_fleet.json"
N = 400_000
TARGETS = {
    "application_performance_daily_summary": ["metric_name"],
    "event_details_daily_log": ["event_category"],
    "network_adapter_daily_detail": ["adapter_manufacturer", "adapter_type"],
    "device_drivers_daily_detail": ["driver_class", "driver_provider"],
    "system_events_daily_log": ["log_name", "level"],
    "device_performance_category_daily_detail": ["performance_key", "health_status"],
}
SHAPES = {
    "event_details_daily_log": ["start_time_utc", "end_time_utc"],
    "device_drivers_daily_detail": ["driver_date"],
    "application_performance_daily_summary": ["metric_value"],
    "device_performance_category_daily_detail": ["performance_value"],
}


def shape(v):
    return re.sub(r"[0-9]", "N", str(v))[:40]


res = {}
for t, cols in TARGETS.items():
    best = None
    for wk in ("2026-W40", "2026-W39", "2026-W38", "2026-W37", "2026-W36"):
        for src in ("fleet_uniform", "option_a", "new_pcs", "text_pcs", "backfill_extra"):
            p = ROOT / "data" / "raw" / "orion" / t / wk / f"{src}.jsonl.gz"
            if p.exists():
                best = p
                break
        if best:
            break
    if not best:
        res[t] = {"file": None}
        continue
    cnt = {c: Counter() for c in cols}
    shp = {c: Counter() for c in SHAPES.get(t, [])}
    fill = Counter()
    n = 0
    keys = None
    with gzip.open(best, "rb") as f:
        for line in f:
            try:
                r = orjson.loads(line)
            except Exception:
                continue
            keys = keys or list(r.keys())
            n += 1
            for c in cols:
                v = r.get(c)
                if v not in (None, ""):
                    fill[c] += 1
                cnt[c][str(v).strip()[:60]] += 1
            for c in shp:
                v = r.get(c)
                if v not in (None, ""):
                    shp[c][shape(v)] += 1
            if n >= N:
                break
    res[t] = {"file": str(best.relative_to(ROOT)), "lines": n, "columns": keys,
              "domains": {c: {"distinct": len(cnt[c]), "top": cnt[c].most_common(40), "filled": fill[c]} for c in cols},
              "shapes": {c: shp[c].most_common(6) for c in shp}}
OUT.write_text(json.dumps(res, indent=1, default=str))
print("written", OUT.name, {t: (v.get("lines"), v.get("file") is not None) for t, v in res.items()})
