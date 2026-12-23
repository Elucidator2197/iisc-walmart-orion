"""Decide which tickets are Orion-related (device health): issue type, fix class and the v5 label.

Ported from _archive/old_src/orion_ew/labels/labels.py (v4 keyword rules) and labels_v5.py (v5 rules:
disk, slowness, crashes and freezes, blue screens, boot or power, battery; physical damage is flagged and
left out). Every keyword list lives in configs/labels.yaml; nothing is typed here.

Work notes, close notes and close codes may decide a label; they are never model inputs
(labels.yaml core.LABEL_ONLY_FIELDS).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ew.core import config


def _rx(spec: Dict[str, Any]) -> "re.Pattern[str]":
    return re.compile(spec["pattern"], int(spec.get("flags", 0)))


_CFG = config.load_section("labels")
_CORE, _V4, _V5 = _CFG["core"], _CFG["labels"], _CFG["labels_v5"]

HW_ISSUE_TYPES = set(_CORE["HW_ISSUE_TYPES"])
_ISSUE_RE = [(name, [re.compile(p) for p in pats]) for name, pats in _V4["ISSUE_RULES"]]
_RES_RE = [(name, [re.compile(p) for p in pats]) for name, pats in _V4["RESOLUTION_RULES"]]
PERIPHERAL_RE = _rx(_V4["PERIPHERAL_RE"])
NOT_DEVICE_RE = _rx(_V4["NOT_DEVICE_RE"])
NOT_DEVICE_WORDS = _rx(_V4["NOT_DEVICE_WORDS"])
FIX_MARKERS = _rx(_V4["FIX_MARKERS"])
FIX_TAIL_CHARS = int(_V4["FIX_TAIL_CHARS"])
HW_RES = set(_V4["HW_RES"])
SW_RES = set(_V4["SW_RES"])

HW_WORK = [(name, [re.compile(p) for p in pats]) for name, pats in _V5["HW_WORK"]]
NET_PC_RE, NET_INFRA_RE = _rx(_V5["NET_PC_RE"]), _rx(_V5["NET_INFRA_RE"])
NEG_RE, OBJ_RE = _rx(_V5["HW_WORK_NEG_RE"]), _rx(_V5["HW_WORK_OBJECT_NOT_PC_RE"])
PERIPH_RE = _rx(_V5["PERIPHERAL_V5_RE"])
REPL_RE, REPL_NOT_PC_RE = _rx(_V5["REPLACEMENT_RE"]), _rx(_V5["REPLACEMENT_NOT_PC_RE"])
STRONG_RE, WEAK_RE, FAIL_RE = _rx(_V5["ROUTINE_STRONG_RE"]), _rx(_V5["ROUTINE_WEAK_RE"]), _rx(_V5["FAILURE_RE"])
NOT_PC_DEVICE_RE, DAMAGE_RE = _rx(_V5["NOT_PC_DEVICE_RE"]), _rx(_V5["PHYSICAL_DAMAGE_RE"])
KEEP_RULES = list(_V5.get("KEEP_RULES") or [])
SENT = re.compile(r"(?<=[.!?;>\n])\s+|\s+-\s+|\s*\|\s*")
WINDOW = 40  # characters around a hardware-work phrase checked for a non-PC object


# ------------------------------------------------------------------------------------------------- v4
def fix_section(note: Optional[str]) -> str:
    """The part of a close note that says what fixed it; long notes also describe the symptoms."""
    note = re.sub(r"\s+", " ", note or "").strip()
    if re.search(r"dispatch status: cancel", note, re.I) and not re.search(r"resolution notes", note, re.I):
        return ""
    hits = list(FIX_MARKERS.finditer(note))
    if hits:
        return note[hits[-1].end():].strip()
    if len(note) <= FIX_TAIL_CHARS:
        return note
    tail = note[-FIX_TAIL_CHARS:]
    cut = max(tail.find(". "), tail.find(" -"))
    return tail[cut + 2:].strip() if cut >= 0 else tail[tail.find(" ") + 1:].strip()


def _best(text: str, rules, default: str) -> str:
    best, best_hits = default, 0
    for name, regs in rules:
        hits = sum(1 for r in regs if r.search(text))
        if hits > best_hits:
            best, best_hits = name, hits
    return best


def best_issue(text: str) -> str:
    """Issue type with the most keyword hits; on a tie the non-device-health class wins."""
    text = NOT_DEVICE_WORDS.sub(" ", text)
    hits = [(name, sum(1 for r in regs if r.search(text))) for name, regs in _ISSUE_RE]
    top = max(h for _, h in hits)
    if top == 0:
        return "Other"
    tied = [name for name, h in hits if h == top]
    return next((n for n in tied if n not in HW_ISSUE_TYPES), tied[0])


def ticket_text(df: pd.DataFrame) -> pd.Series:
    """Title, description, category and subcategory in lower case (the text the issue rules read)."""
    return (df["short_description"].fillna("") + " " + df["description"].fillna("") + " "
            + df["category"].fillna("") + " " + df["subcategory"].fillna("")).str.lower()


def label_incidents(inc: pd.DataFrame) -> pd.DataFrame:
    """v4 labels: adds issue_type, resolution and is_hardware (= device health under v4)."""
    text = ticket_text(inc)
    res_text = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
                for n, c in zip(inc["close_notes"].fillna(""), inc["close_code"].fillna(""))]
    out = inc.copy()
    out["issue_type"] = ["Software / Application" if NOT_DEVICE_RE.search(t) else
                         "Peripheral / Accessory" if PERIPHERAL_RE.search(t) else best_issue(t) for t in text]
    out["resolution"] = [_best(t, _RES_RE, "Unresolved / other") if t.strip() else "Unresolved / other"
                         for t in res_text]
    out["is_hardware"] = out["issue_type"].isin(HW_ISSUE_TYPES)
    return out


# ------------------------------------------------------------------------------------------------- v5
def hardware_work(text: str) -> Optional[Tuple[str, str]]:
    """(kind, matched phrase) of the first completed hardware work on the PC in `text`, or None."""
    if not text:
        return None
    for sent in SENT.split(text):
        if NEG_RE.search(sent):
            continue
        for kind, regs in HW_WORK:
            for r in regs:
                for mt in r.finditer(sent):
                    around = sent[max(0, mt.start() - WINDOW):mt.end() + WINDOW]
                    if not OBJ_RE.search(around):
                        return kind, mt.group(0)
    return None


def issue_hits(text: str) -> Dict[str, int]:
    """{issue type: keyword hits} with the v4 text clean-up."""
    text = NOT_DEVICE_WORDS.sub(" ", text)
    return {name: sum(1 for r in regs if r.search(text)) for name, regs in _ISSUE_RE}


def network_tie(text: str, v4_type: str) -> bool:
    """True when v4 called the ticket Network only because of the tie rule (a device-health class tied with it)."""
    if v4_type != "Network":
        return False
    h = issue_hits(text)
    top = max(h.values())
    return top > 0 and h["Network"] == top and any(h[c] == top for c in HW_ISSUE_TYPES)


def _dh_type(text: str) -> str:
    """Device-health issue type for a ticket v5 turns into device health."""
    h = issue_hits(text)
    best = max(HW_ISSUE_TYPES, key=lambda c: (h.get(c, 0), c == "Hardware Fault"))
    return best if h.get(best, 0) > 0 else "Hardware Fault"


def replacement_class(title: str, text: str, fix: str, notes: str) -> Tuple[str, str]:
    """Rule 6: ('failure' | 'routine' | 'unclear' | '', evidence) for replacement / request tickets."""
    if not REPL_RE.search(text) or PERIPH_RE.search(title) or REPL_NOT_PC_RE.search(text):
        return "", ""
    allt = f"{text} {fix} {notes}"
    strong, fail = STRONG_RE.search(allt), FAIL_RE.search(allt)
    if strong:
        return "routine", strong.group(0)
    if fail:
        return "failure", fail.group(0)
    weak = WEAK_RE.search(allt)
    return ("routine", weak.group(0)) if weak else ("unclear", "")


def _label_rest(text, fix, notes, v4_type, v4_dh, periph):
    if v4_dh:
        return v4_type, True, "", ""
    hw_fix = hardware_work(fix)
    if hw_fix and network_tie(text, v4_type) and not NET_INFRA_RE.search(text):
        return _dh_type(text), True, "tie: hardware fix", hw_fix[1]
    if not periph and not NET_INFRA_RE.search(text):
        if hw_fix:
            return _dh_type(text), True, "fix: hardware work", hw_fix[1]
        hw_notes = hardware_work(notes)
        if hw_notes:
            return _dh_type(text), True, "work notes: hardware work", hw_notes[1]
    net = NET_PC_RE.search(text)
    if net and not NET_INFRA_RE.search(text) and not periph:
        return "Network adapter (PC)", True, "network fault on the PC", net.group(0)
    return v4_type, False, "", ""


def label_one(title, text, fix, notes, v4_type, v4_dh):
    """(issue_type_v5, is_device_health_v5, rule, evidence, replacement_class) for one ticket."""
    periph = bool(PERIPH_RE.search(text)) or v4_type == "Peripheral / Accessory"
    dmg = DAMAGE_RE.search(f"{text} {fix}")
    if dmg and not periph:
        return "Physical damage", False, "physical damage", dmg.group(0), ""
    if v4_dh:
        dev = NOT_PC_DEVICE_RE.search(text)
        if dev:
            return "Not the PC (store device)", False, "not the PC: store device", dev.group(0), ""
    rc, rc_ev = replacement_class(title, text, fix, notes)
    if rc == "routine":
        return "Request / refresh", False, ("replacement: routine request" if v4_dh else ""), rc_ev, rc
    if rc == "failure" and not v4_dh:
        return _dh_type(text), True, "replacement: failure", rc_ev, rc
    return (*_label_rest(text, fix, notes, v4_type, v4_dh, periph), rc)


def label_v5(t: pd.DataFrame) -> pd.DataFrame:
    """v5 labels for a ticket frame with short_description, description, category, subcategory, close_notes,
    close_code, work_notes, issue_type (v4) and is_device_health (v4). Same index in, same index out."""
    s = lambda c: t[c].fillna("").astype(str)  # noqa: E731
    text = (s("short_description") + " " + s("description").str.slice(0, 1500) + " " + s("category") + " "
            + s("subcategory")).str.lower()
    notes = s("close_notes").str.slice(0, 1500)
    fix = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
           for n, c in zip(notes, s("close_code"))]
    wn = s("work_notes").str.lower()
    out = [label_one(ti, a, b, c, d, bool(e)) for ti, a, b, c, d, e in
           zip(s("short_description").str.lower(), text, fix, wn, t["issue_type"].astype(str), t["is_device_health"])]
    res = pd.DataFrame(out, columns=["issue_type_v5", "is_device_health_v5", "rule_v5", "evidence_v5",
                                     "replacement_class"], index=t.index)
    res["is_device_health_v5"] = res["is_device_health_v5"].astype(bool)
    if KEEP_RULES:  # only the kept rules change the v4 label; every other change is undone
        v4_type, v4_dh = t["issue_type"].astype(str).to_numpy(), t["is_device_health"].astype(bool).to_numpy()
        undo = ~res["rule_v5"].isin(KEEP_RULES).to_numpy()
        res["candidate_rule_v5"] = res["rule_v5"].where(undo, "")
        res.loc[undo, "issue_type_v5"] = v4_type[undo]
        res.loc[undo, "is_device_health_v5"] = v4_dh[undo]
        res.loc[undo, "rule_v5"] = ""
        res.loc[undo, "evidence_v5"] = ""
    res["physical_damage"] = res["rule_v5"].eq("physical damage")
    res["ticket_side_hardware"] = t["is_device_health"].astype(bool).to_numpy() | res["is_device_health_v5"] \
        | res["physical_damage"]
    res["network_tie_v4"] = [network_tie(a, d) for a, d in zip(text, t["issue_type"].astype(str))]
    return res


def long_table(t: pd.DataFrame, res: pd.DataFrame) -> pd.DataFrame:
    """Both label versions per ticket, one row per (ticket, label_version): what the labels/ folder of the ticket store holds."""
    v4dh = t["is_device_health"].astype(bool).to_numpy()
    v4 = pd.DataFrame({"number": t["number"].astype(str).to_numpy(), "label_version": "v4",
                       "issue_type": t["issue_type"].astype(str).to_numpy(), "is_device_health": v4dh,
                       "label_rule": "", "physical_damage": False, "ticket_side_hardware": v4dh})
    v5 = pd.DataFrame({"number": t["number"].astype(str).to_numpy(), "label_version": "v5",
                       "issue_type": res["issue_type_v5"].astype(str).to_numpy(),
                       "is_device_health": res["is_device_health_v5"].to_numpy(),
                       "label_rule": res["rule_v5"].astype(str).to_numpy(),
                       "physical_damage": res["physical_damage"].to_numpy(),
                       "ticket_side_hardware": res["ticket_side_hardware"].to_numpy()})
    return pd.concat([v4, v5], ignore_index=True)
