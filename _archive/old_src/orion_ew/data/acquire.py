"""Stage 0 helpers - identity of the ticket devices and the fixed control sample.

incident_identity(): hostnames + serial numbers of every device that filed a ticket in the SNOW pulls (used by the
Orion pull scripts to choose devices). control_hosts(): the fixed sample of clean control devices (cached in
data/raw/orion/_pulls/sep_controls/control_hosts.json; used by ingest to tell controls from ticket devices).

The original in-BigQuery aggregation (run(), estimate() and their SQL) was never used by the pipeline and is archived
in archive/acquire_bigquery.py; the real pulls are scripts/pull_option_a.py and scripts/pull_fresh_controls.py.
"""

import json

from orion_ew.common import config as C
from orion_ew.data import store as ST
from orion_ew.data.ingest import short_host



def incident_identity():
    """Hostnames + serial numbers of every device that filed a ticket in the SNOW pulls."""
    hosts, serials, first = set(), set(), None
    for path in ST.snow_files():
        with ST.open_text(path) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                h = short_host(r.get("cmdb_ci"))
                if h:
                    hosts.add(h)
                s = str(r.get("u_serial_number") or "").strip().lower()
                if s:
                    serials.add(s)
                d = str(r.get("opened_at") or "")[:10]
                if len(d) == 10 and (first is None or d < first):
                    first = d
    return hosts, serials, first


def control_hosts():
    """The fixed sample of clean control devices (chosen once by experiments/pull_temporal_controls.py)."""
    path = ST.pull_file("sep_controls", "control_hosts.json")
    if path.exists():
        return json.load(open(path))
    hosts = set()
    with ST.open_text(ST.orion_files("device_daily_detail", "sep_controls")[0]) as f:
        for line in f:
            try:
                hosts.add(short_host(json.loads(line).get("computer_name")))
            except json.JSONDecodeError:
                continue
    hosts.discard("")
    out = sorted(hosts)
    path.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(path, "w"))
    return out
