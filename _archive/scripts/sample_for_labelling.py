#!/usr/bin/env python3
"""THESIS_GAPS T29 - draw the gold-label sample and write the labelling guide.

Writes (internal use only - ticket text can contain names; do not share outside the company):
  outputs/labelling/gold_sample_400.csv        labeller A: 400 tickets, keyword labels HIDDEN, blank gold columns
  outputs/labelling/gold_sample_100_second.csv labeller B: 100 of the same tickets, different order
  outputs/labelling/gold_key.csv               hidden: keyword issue type, resolution, stratum, Orion link
  docs/labelling_guide.md                      class definitions + 2 example slots per class

Sample: 120 "ambiguous" tickets (keyword label is NOT device-health but the ticket shows hardware signs) plus
280 stratified by keyword issue type (36 per device-health type, 20 per other type). Within each stratum about
half are tickets linked to an Orion device, because those are the predictor's labels.
Run: python3 scripts/sample_for_labelling.py
"""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

OUT = _paths("scripts.sample_for_labelling")["OUT"]
GUIDE = _paths("scripts.sample_for_labelling")["GUIDE"]
N_AMBIGUOUS, N_HW_TYPE, N_OTHER_TYPE, N_SECOND = _cfg("scripts", "sample_for_labelling")["N_AMBIGUOUS"], _cfg("scripts", "sample_for_labelling")["N_HW_TYPE"], _cfg("scripts", "sample_for_labelling")["N_OTHER_TYPE"], _cfg("scripts", "sample_for_labelling")["N_SECOND"]
MAX_CHARS = _cfg("scripts", "sample_for_labelling")["MAX_CHARS"]
HW_PROBA = _cfg("scripts", "sample_for_labelling")["HW_PROBA"]

ISSUE_DEFS = {
    "Disk / Storage": "The PC's own drive is full, failing, very slow, or reports storage errors.",
    "Crash / Freeze": "Windows or an application crashes, blue-screens, hangs or stops responding.",
    "Performance / Slowness": "The PC is slow or laggy overall (high CPU, memory or disk use), without a crash.",
    "Boot / Power": "The PC will not start, turn on or stay on, restarts or shuts down by itself, or has a "
                    "battery / charging fault.",
    "Hardware Fault": "A component inside the PC fails: fan, overheating, motherboard, internal hardware or its "
                      "driver. Not external accessories.",
    "Peripheral / Accessory": "An external device: printer, scanner, keyboard, mouse, monitor, dock, headset, "
                              "webcam, signature pad, cables.",
    "Network": "Connectivity: Wi-Fi, wired network, VPN, DNS, no internet, outages.",
    "Access / Account": "Passwords, MFA / 2-step verification, account lockout, permissions, enrolment.",
    "Software / Application": "Installing, licensing, configuring or using an application (Outlook, Teams, "
                              "OneDrive, line-of-business apps) when the PC itself is healthy.",
    "Other": "None of the above, or the ticket does not say enough to decide.",
}
ROOT_CAUSE_DEFS = {
    "Hardware replaced / repaired": "A part or the whole device was replaced, repaired, reseated or sent to depot.",
    "Reimage / rebuild": "The operating system was reimaged, rebuilt or wiped and reinstalled.",
    "Disk cleanup": "Disk space was freed (temp files, caches, old profiles).",
    "Restart / power cycle": "A restart or power cycle fixed it.",
    "Driver / patch update": "A driver, BIOS, firmware or Windows update fixed it.",
    "Software fix / reinstall": "An application was reinstalled, repaired or reconfigured, or a cache / profile / "
                                "certificate was fixed.",
    "Access / account fix": "A password, MFA, permission, group or account change fixed it.",
    "Network fix": "A network, cable, port, Wi-Fi, DNS or VPN fix.",
    "Auto-cleared / monitoring": "A monitoring alert that cleared by itself.",
    "Known problem / workaround": "Linked to a known problem record, or a workaround was applied.",
    "User guidance / no fault": "The user was guided, or no fault was found, or it was a duplicate.",
    "Unresolved / other": "No fix is described, the notes are empty, or none of the above fits.",
}


def check_classes():
    issue = {n for n, _ in L.ISSUE_RULES} | {"Peripheral / Accessory", "Other"}
    res = {n for n, _ in L.RESOLUTION_RULES} | {"Unresolved / other"}
    assert issue == set(ISSUE_DEFS), f"issue classes changed in labels.py: {issue ^ set(ISSUE_DEFS)}"
    assert res == set(ROOT_CAUSE_DEFS), f"root-cause classes changed in labels.py: {res ^ set(ROOT_CAUSE_DEFS)}"


def mask(text, inc_row):
    """Hide e-mail addresses, phone-like numbers and the ticket's own host / serial from the labelling text."""
    t = re.sub(r"\S+@\S+", "<email>", str(text or ""))
    t = re.sub(r"\+?\d[\d\s\-()]{8,}\d", "<number>", t)
    for v in (inc_row.get("host"), inc_row.get("u_serial_number")):
        if isinstance(v, str) and len(v) >= 4:
            t = re.sub(re.escape(v), "<device>", t, flags=re.I)
    return t[:MAX_CHARS]


def draw(pool, n, rng):
    """Up to n rows, about half linked to an Orion device when available."""
    linked, other = pool[pool["linked"]], pool[~pool["linked"]]
    k = min(len(linked), n // 2)
    k2 = min(len(other), n - k)
    k = min(len(linked), n - k2)
    return pd.concat([linked.sample(k, random_state=rng), other.sample(k2, random_state=rng)])


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true",
                    help="overwrite an existing gold sample (the old files are kept as *.bak-<time>.csv)")
    args = ap.parse_args()
    outs = [OUT / n for n in ("gold_sample_400.csv", "gold_sample_100_second.csv", "gold_key.csv")]
    existing = [p for p in outs if p.exists()]
    if existing and not args.force:
        raise SystemExit("refusing to overwrite the gold sample (labels may already be entered): "
                         + ", ".join(p.name for p in existing) + ". Use --force to replace it (old files are backed up).")
    if existing:
        stamp = pd.Timestamp.now().strftime("%Y%m%d-%H%M%S")
        for p in existing:
            p.rename(p.with_name(f"{p.stem}.bak-{stamp}{p.suffix}"))
    check_classes()
    rng = C.RANDOM_STATE
    inc = pd.read_parquet(C.INCIDENTS)
    inc = inc[inc["short_description"].fillna("").str.strip().str.len() > 0].drop_duplicates("number")
    monitored = set(pd.read_parquet(C.DEVICES, columns=["host"])["host"])
    inc["linked"] = inc["host"].isin(monitored)

    text = L.ticket_text(inc)
    hw_words = np.zeros(len(inc), bool)
    for name, regs in L._ISSUE_RE:
        if name in C.HW_ISSUE_TYPES:
            hw_words |= np.array([any(r.search(t) for r in regs) for t in text])
    not_hw = ~inc["issue_type"].isin(C.HW_ISSUE_TYPES).to_numpy()
    cand = not_hw & (hw_words | inc["resolution"].isin(L.HW_RES).to_numpy())
    proba = np.full(len(inc), np.nan)
    proba[cand] = L.text_hardware_proba(inc[cand])
    inc["text_hw_proba"] = proba
    inc["ambiguous"] = cand & ((proba >= HW_PROBA) | inc["resolution"].isin(L.HW_RES).to_numpy())

    parts = [draw(inc[inc["ambiguous"]], N_AMBIGUOUS, rng).assign(stratum="ambiguous")]
    rest = inc[~inc["ambiguous"]]
    for t in ISSUE_DEFS:
        n = N_HW_TYPE if t in C.HW_ISSUE_TYPES else N_OTHER_TYPE
        parts.append(draw(rest[rest["issue_type"] == t], n, rng).assign(stratum=t))
    s = pd.concat(parts).sample(frac=1, random_state=rng).reset_index(drop=True)
    s["ticket_key"] = [A.key(n, "tkt") for n in s["number"]]

    recs = s.to_dict("records")
    sheet = pd.DataFrame({"ticket_key": s["ticket_key"],
                          "title": [mask(r["short_description"], r) for r in recs],
                          "description": [mask(r["description"], r) for r in recs],
                          "close_notes": [mask(r["close_notes"], r) for r in recs],
                          "gold_issue_type": "", "gold_root_cause": "", "labeller": "", "notes": ""})
    second_keys = (s.groupby("stratum", group_keys=False)
                   .apply(lambda g: g.sample(max(1, round(N_SECOND * len(g) / len(s))), random_state=rng))
                   ["ticket_key"])
    second_keys = second_keys.sample(min(N_SECOND, len(second_keys)), random_state=rng + 1)
    second = sheet.set_index("ticket_key").loc[second_keys].reset_index().sample(frac=1, random_state=rng + 2)
    key = s[["ticket_key", "stratum", "issue_type", "resolution", "is_hardware", "linked", "text_hw_proba"]].rename(
        columns={"issue_type": "keyword_issue_type", "resolution": "keyword_root_cause",
                 "is_hardware": "keyword_device_health"})
    key["in_second_sample"] = key["ticket_key"].isin(set(second_keys))

    OUT.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(OUT / "gold_sample_400.csv", index=False, encoding="utf-8-sig")
    second.to_csv(OUT / "gold_sample_100_second.csv", index=False, encoding="utf-8-sig")
    key.to_csv(OUT / "gold_key.csv", index=False)
    write_guide(len(s))
    print(f"[T29] {len(s)} tickets ({int(s['linked'].sum())} linked to Orion devices) -> {OUT.relative_to(C.ROOT)}/")
    print(s["stratum"].value_counts().to_string())
    print(f"  second labeller: {len(second)} tickets | guide: {GUIDE.relative_to(C.ROOT)}")


def write_guide(n):
    hw = [t for t in ISSUE_DEFS if t in C.HW_ISSUE_TYPES]
    lines = [
        "# Labelling guide: gold labels for Orion tickets", "",
        f"*Generated by `scripts/sample_for_labelling.py` from the classes in `src/orion_ew/labels/labels.py`. Sample: {n} "
        "tickets in `outputs/labelling/gold_sample_400.csv`; a second person labels the 100 tickets in "
        "`gold_sample_100_second.csv` without seeing the first person's labels.*", "",
        "## How to label", "",
        "1. Read the title, the description and the close notes.",
        "2. **`gold_issue_type`**: what was wrong, as the user experienced it. Pick exactly one class from the "
        "table below, copied exactly.",
        "3. **`gold_root_cause`**: what fixed it, from the close notes. Pick exactly one class; if the notes do not "
        "say, use `Unresolved / other`.",
        "4. Put your initials in `labeller`. Use `notes` for anything unclear, for example: \"could be Boot / Power "
        "or Hardware Fault\".",
        "5. Label from the ticket text only. Do not look up the device or other tickets. Do not try to guess what "
        "an automatic rule would say.", "",
        "**Tie-breaks**",
        "- Several symptoms: choose the one the user reported first, or the one the fix addressed.",
        "- Software that fails *because* the PC is unhealthy (full disk, crashes on every app): choose the "
        "device-health class, not Software / Application.",
        "- External accessories are always Peripheral / Accessory, even when a driver was involved.",
        f"- The first {len(hw)} classes ({', '.join(hw)}) count as **device-health**. "
        "Take extra care on the line between them and the other classes.", "",
        "## Issue type (`gold_issue_type`)", "",
        "| Class | Definition | Example 1 (fill in) | Example 2 (fill in) |", "|---|---|---|---|",
        *[f"| {t} | {d} | _ | _ |" for t, d in sorted(ISSUE_DEFS.items(), key=lambda kv: kv[0] not in hw)], "",
        "## Root cause (`gold_root_cause`)", "",
        "| Class | Definition | Example 1 (fill in) | Example 2 (fill in) |", "|---|---|---|---|",
        *[f"| {t} | {d} | _ | _ |" for t, d in ROOT_CAUSE_DEFS.items()], "",
        "## Privacy", "",
        "The sheets contain real ticket text with e-mail addresses, phone numbers and the device name masked. "
        "Keep them inside the company. Only aggregated results go into the thesis.", "",
    ]
    GUIDE.parent.mkdir(exist_ok=True)
    GUIDE.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
