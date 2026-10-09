#!/usr/bin/env python3
"""Text-based root-cause filter: keep only hardware/telemetry-caused incidents.

The predictor learns from a device's telemetry run-up. But many tickets (password,
access, software install, email) have nothing to do with device health, so training
on them dilutes the signal. This module reads each incident's own words and keeps a
device as a POSITIVE only when its (earliest) incident looks hardware/telemetry-caused.

This is the "clean the labels with Signal A" step - a transparent keyword root-cause
filter over the same text Signal A uses. It is a label filter used offline, NOT a
live input to the predictor (at prediction time no ticket text exists yet).
"""

import glob
import json
import os
import re
from collections import Counter

import build_temporal_features as tf

MONTHLY = tf.MONTHLY

TEXT_FIELDS = ("short_description", "description", "close_notes", "category",
               "subcategory", "cause", "caused_by", "u_possible_root_cause",
               "close_code", "u_resolution_type")

# Device-health / hardware root-cause language.
HW_PATTERNS = [
    r"\bdisk\b", r"disk space", r"low disk", r"\bstorage\b", r"hard drive", r"\bhdd\b",
    r"\bssd\b", r"c:? drive",
    r"\bmemory\b", r"\bram\b", r"out of memory", r"memory leak",
    r"\bcpu\b", r"processor", r"high cpu",
    r"\bslow\b", r"performance", r"sluggish", r"freez", r"\bhang", r"unresponsive",
    r"\blag\b", r"not responding",
    r"\bcrash", r"blue ?screen", r"\bbsod\b", r"\breboot", r"\brestart", r"won'?t boot",
    r"black screen", r"\bshut ?down",
    r"hardware", r"battery", r"overheat", r"\bfan\b", r"thermal", r"won'?t turn on",
    r"\bpower\b", r"motherboard", r"\bdriver\b", r"device manager",
]

# Clearly NOT device telemetry (access, software, messaging).
EXCLUDE_PATTERNS = [
    r"password", r"2-?step", r"verification", r"\bmfa\b", r"\blog ?in\b", r"\baccount\b",
    r"unlock", r"locked out", r"\baccess\b", r"permission", r"authentication", r"enroll",
    r"\bvpn\b", r"install", r"license", r"how to", r"\brequest\b", r"provision",
    r"outlook", r"\bemail\b", r"mailbox", r"\bteams\b", r"sharepoint", r"onedrive",
]

HW_RE = [re.compile(p) for p in HW_PATTERNS]
EXCLUDE_RE = [re.compile(p) for p in EXCLUDE_PATTERNS]


def incident_text(rec):
    return " ".join(str(rec.get(f, "")) for f in TEXT_FIELDS).lower()


def classify_incident(rec):
    """Return (is_hardware, hw_hits, exclude_hits) from the incident's text."""
    text = incident_text(rec)
    hw = sum(1 for r in HW_RE if r.search(text))
    ex = sum(1 for r in EXCLUDE_RE if r.search(text))
    is_hw = hw > 0 and hw >= ex
    return is_hw, hw, ex


def load_hardware_incident_targets():
    """Return (targets, hw_hosts, stats).

    targets   : host -> earliest opened datetime (ALL incidents, same as tf).
    hw_hosts  : subset of hosts whose earliest incident looks hardware/telemetry-caused.
    stats     : dict with counts + category breakdown for sanity checking.
    """
    earliest = {}   # host -> (opened, record)
    for path in glob.glob(os.path.join(MONTHLY, "snow_incidents_week_*.jsonl")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    inc = json.loads(line)
                except json.JSONDecodeError:
                    continue
                host = tf.short_host(inc.get("cmdb_ci"))
                opened = tf.parse_date(inc.get("opened_at") or inc.get("sys_created_on"))
                if not host or not opened:
                    continue
                if host not in earliest or opened < earliest[host][0]:
                    earliest[host] = (opened, inc)

    targets, hw_hosts = {}, set()
    hw_cats, all_cats = Counter(), Counter()
    for host, (opened, rec) in earliest.items():
        targets[host] = opened
        all_cats[str(rec.get("category") or "?")] += 1
        is_hw, _, _ = classify_incident(rec)
        if is_hw:
            hw_hosts.add(host)
            hw_cats[str(rec.get("category") or "?")] += 1

    stats = {
        "n_hosts": len(targets),
        "n_hw": len(hw_hosts),
        "top_categories_all": all_cats.most_common(10),
        "top_categories_hw": hw_cats.most_common(10),
    }
    return targets, hw_hosts, stats


if __name__ == "__main__":
    _, hw_hosts, stats = load_hardware_incident_targets()
    print(f"devices with an incident: {stats['n_hosts']:,}")
    print(f"hardware/telemetry-caused (kept as positives): {stats['n_hw']:,} "
          f"({stats['n_hw'] / stats['n_hosts']:.1%})")
    print("\nTop categories - ALL incident devices:")
    for c, n in stats["top_categories_all"]:
        print(f"  {c:<28} {n:>6}")
    print("\nTop categories - HARDWARE-labeled devices:")
    for c, n in stats["top_categories_hw"]:
        print(f"  {c:<28} {n:>6}")
