#!/usr/bin/env python3
"""Prompt D3 (25 Oct): the list of event ids for the 'one count per event id per PC-day' columns of d3_system_events.
BigQuery says the system_events_daily_log column holds 27 distinct ids (domains/chk_event_ids_raw.json). The ids are read from the local
fleet_agg pulls (counts per host, day, log, level and id, W31-W43; no PC data is printed) so that no second 68 GB scan is needed.
Writes runs/2026-10-24_D3/domains/event_id_list.json (ids, how many, whether the list is complete = equal to BigQuery's 27)."""
import collections
import glob
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"


def main():
    n_bq = int(json.loads((RUN / "domains" / "chk_event_ids_raw.json").read_text())[0]["distinct_event_ids"])
    ids, per_file = collections.Counter(), {}
    for f in sorted(glob.glob(str(ROOT / "data/raw/orion/system_events_daily_log/*/fleet_agg.jsonl.gz"))):
        seen = set()
        with gzip.open(f, "rt") as fh:
            for line in fh:
                v = json.loads(line).get("event_id")
                if v is None or str(v).strip() == "":
                    continue
                seen.add(str(v).strip())
        per_file[f.split("/")[-2]] = len(seen)
        ids.update(seen)
    lst = sorted(ids, key=lambda x: (len(x), x))
    res = {"ids": lst, "n_local": len(lst), "n_bigquery": n_bq, "complete": len(lst) == n_bq, "weeks": len(per_file), "distinct_per_week": per_file,
           "weeks_each_id_seen": {k: ids[k] for k in lst}}
    (RUN / "domains" / "event_id_list.json").write_text(json.dumps(res, indent=1))
    print(len(lst), "ids from", len(per_file), "weeks; BigQuery says", n_bq, "; complete:", res["complete"])
    print(lst)


if __name__ == "__main__":
    main()
