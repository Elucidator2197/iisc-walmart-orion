#!/usr/bin/env python3
"""Prompt D3: derive the pivot / flag lists of the specs from the small domain queries (runs/2026-10-24_D3/domains/*_raw.json) and
write runs/2026-10-24_D3/domains/<name>.json. Values only (token names, key paths), no PC data."""
import json
import re
from collections import Counter
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "runs" / "2026-10-24_D3" / "domains"
L = lambda n: json.loads((D / f"{n}_raw.json").read_text())
rows = L("dom_pred_reasons")
tok = {}
for r in rows:
    t = {"storage_predictions_daily": "storage", "stability_predictions_daily": "stability", "slowness_predictions_daily": "slowness"}[r["c"]]
    cnt = tok.setdefault(t, Counter())
    for part in str(r["v"] or "").split("|"):
        m = re.match(r"\s*([A-Za-z_]+)\(", part)
        if m:
            cnt[m.group(1)] += int(r["n"])
summary = {}
for t, c in tok.items():
    names = [k for k, _ in c.most_common()]
    (D / f"pred_codes_{t}.json").write_text(json.dumps(names))
    summary[t] = c.most_common()
for t in ("stability", "slowness"):
    keys = [r["v"] for r in L(f"dom_context_keys_{t}") if re.fullmatch(r"[A-Za-z0-9_]+", str(r["v"]))]
    (D / f"ctx_numeric_{t}.json").write_text(json.dumps(sorted(keys)))
    summary[f"ctx_{t}"] = len(keys)
(D / "disk_latency_metric_type.json").write_text(json.dumps([r["v"] for r in L("dom_disk_latency_metric_type") if r["v"]]))
# application names of application_performance: the names holding at least 3% of the rows get their own columns (rest: all-app summary)
_an = L("dom_app_names")
_tot = sum(float(r["n"]) for r in _an if r["v"] == "__rows__")
_top = [r["v"] for r in sorted(_an, key=lambda r: -float(r["n"])) if r["v"] and not str(r["v"]).startswith("__") and float(r["n"]) / _tot >= 0.03]
(D / "app_top.json").write_text(json.dumps(_top))
summary["app_top"] = len(_top)
# 25 Oct: system event ids (value count of the event_id column): the numeric ids get one count column each; NULL / '' and the placeholder '[no results]' get their own
if (D / "chk_event_id_counts_raw.json").exists():
    _ei = L("chk_event_id_counts")
    _ids = [str(r["v"]) for r in sorted(_ei, key=lambda r: -float(r["n"])) if r["v"] is not None and re.fullmatch(r"\d+", str(r["v"]))]
    (D / "event_ids.json").write_text(json.dumps(_ids))
    summary["event_ids"] = len(_ids)
print(json.dumps(summary)[:1500])
