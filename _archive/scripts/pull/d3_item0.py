#!/usr/bin/env python3
"""Prompt D3 item 0 (free API calls, no query): list the tables of every dataset of wmt-ebs-ade-prod and look for
macOS-log-like names. Writes runs/2026-10-24_D3/item0_listing.json (datasets, tables, errors) and item0_hits.txt."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

K.RUN = K.ROOT / "runs" / "2026-10-24_D3"
K.STATE, K.LOG, K.QUERY_LOG = K.RUN / "state_bq_D3.json", K.RUN / "pull_bq_D3.log", K.RUN / "query_log_D3.csv"
import bq as B  # noqa: E402

cl = B.client()
out = {"datasets": {}, "errors": {}}
for d in cl.list_datasets(project="wmt-ebs-ade-prod"):
    try:
        out["datasets"][d.dataset_id] = [(t.table_id, t.table_type) for t in cl.list_tables(f"wmt-ebs-ade-prod.{d.dataset_id}")]
    except Exception as e:  # noqa: BLE001
        out["errors"][d.dataset_id] = f"{type(e).__name__}: {str(e)[:160]}"
rx = re.compile(r"mac|osx|darwin|unified|panic|crash|log|event|jamf", re.I)
hits = [f"{d}.{t} ({ty})" for d, ts in out["datasets"].items() for t, ty in ts if rx.search(t)]
out["name_hits"] = hits
(K.RUN / "item0_listing.json").write_text(json.dumps(out, indent=1))
(K.RUN / "item0_hits.txt").write_text("\n".join(f"{d}: {len(ts)} tables" for d, ts in out["datasets"].items()) + "\n\nERRORS\n" +
                                      "\n".join(f"{d}: {e}" for d, e in out["errors"].items()) + "\n\nNAME HITS\n" + "\n".join(hits) + "\n")
print(len(out["datasets"]), "datasets listed;", len(out["errors"]), "errors;", len(hits), "name hits")

# schemas (metadata only) of the Mac-related / device inventory tables found above
SCH = {}
for ref in ("ade_device_data_vw.jamf_device_data", "ade_device_data_vw.jamf_applications", "ade_device_data_vw.jamf_app_version_compliance",
            "ade_device_data_vw.jamf_patch_releases", "ade_device_data_vw.intune_autopilot_events",
            "apex_cascade_device.device_catalog", "apex_cascade_device.device_serialID_catalog"):
    try:
        tb = cl.get_table(f"wmt-ebs-ade-prod.{ref}")
        SCH[ref] = {"type": tb.table_type, "rows": tb.num_rows, "columns": [f"{f.name}:{f.field_type}" for f in tb.schema]}
    except Exception as e:  # noqa: BLE001
        SCH[ref] = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
(K.RUN / "item0_schemas.json").write_text(json.dumps(SCH, indent=1))
print({k: (len(v["columns"]) if "columns" in v else v["error"][:60]) for k, v in SCH.items()})
