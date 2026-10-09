#!/usr/bin/env python3
"""Profile how many incidents can be weakly labeled by actual resolution type.

Label (target) comes ONLY from close_notes (what the fix actually was).
Features (later) come ONLY from filing-time text. This separation avoids leakage.
This script just sizes the labelable dataset and reports class balance.
"""

import json
from collections import Counter

INPUT = "data/snow_incidents_raw.json"

HW_RES_KW = {"reboot", "replaced", "swap", "hardware", "nic", "cable", "rma",
             "whole unit", "power cycle", "reimag", "rebuild", "reseat", "battery"}
SW_RES_KW = {"reset password", "cleared cache", "updated", "configured", "reinstall",
             "permission", "access grant", "enrollment", "guided user",
             "resolved by caller", "unlocked", "license", "profile", "certificate"}


def resolution_label(close_notes):
    text = (close_notes or "").lower()
    if not text.strip():
        return None
    hw = sum(1 for kw in HW_RES_KW if kw in text)
    sw = sum(1 for kw in SW_RES_KW if kw in text)
    if hw > sw and hw > 0:
        return "hardware"
    if sw > hw and sw > 0:
        return "software"
    return None


def main():
    with open(INPUT, encoding="utf-8") as source:
        incidents = json.load(source)["incidents"]

    labels = Counter()
    has_text = 0
    labelable_with_text = 0
    for incident in incidents:
        label = resolution_label(incident.get("close_notes"))
        text = (incident.get("short_description", "") + " " + incident.get("description", "")).strip()
        if text:
            has_text += 1
        if label:
            labels[label] += 1
            if text:
                labelable_with_text += 1

    total = len(incidents)
    print(f"Total incidents:            {total:,}")
    print(f"With filing text:           {has_text:,}")
    print(f"Resolution-labelable:       {sum(labels.values()):,}")
    print(f"Labelable AND has text:     {labelable_with_text:,}")
    print("Label distribution:")
    for label, count in labels.most_common():
        print(f"  {label:<10} {count:>8,} ({count / sum(labels.values()):.1%})")


if __name__ == "__main__":
    main()
