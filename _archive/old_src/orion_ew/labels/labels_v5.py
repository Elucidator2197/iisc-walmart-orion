"""Label version v5 (docs/LABELS.md): the v4 label plus the rules below, chosen on W35-W39 tickets only.

  physical damage (liquid spill, cracked or broken screen, dropped device): own flag physical_damage - neither device
      health nor healthy for the prediction model, hardware for the ticket side (ticket_side_hardware);
  not the PC: v4 device-health tickets about chargers, self-checkout, cash recyclers, POS card readers, phones,
      security cameras or video recorders are not device health;
  (6) replacement / request tickets (whole-unit replacement, hardware replacement, loaner, new-device set-up):
      a routine refresh, new-starter or asset request is NOT device health whatever the fix; one that names a failure
      symptom IS device health;
  (7) tie rule: when the issue-type keyword hits tie between a device-health class and Network (v4 gives the tie to
      Network) and the fix section shows hardware work, the ticket is device health - unless it is about network
      infrastructure or access (as rule c);
  (c) hardware work in the fix section or the work notes - hardware replaced or repaired, reimaged, BIOS / firmware
      updated, device driver updated, disk cleaned up - makes the ticket device health unless it is about a
      peripheral or another store device; (d) a restart or a Windows / app update is not hardware work;
  (a) a network fault on the PC itself (network adapter / NIC / Ethernet port, Wi-Fi card or wireless adapter, network
      driver) is device health; (b) network infrastructure and access (VPN, outages, DNS, DHCP, access points, store or
      site network, passwords, access requests) are not.

Work notes, close notes and close codes may decide a label here; they are never model inputs (config
LABEL_ONLY_FIELDS; models read labels.model_text and telemetry only).
"""

import re

import pandas as pd

from orion_ew.common import config as C
from orion_ew.common.config import module_settings as _cfg
from orion_ew.labels import labels as L

S = _cfg("labels", "labels_v5")
HW_WORK = [(name, [re.compile(p) for p in pats]) for name, pats in S["HW_WORK"]]
NET_PC_RE, NET_INFRA_RE = S["NET_PC_RE"], S["NET_INFRA_RE"]
NEG_RE, OBJ_RE, PERIPH_RE = S["HW_WORK_NEG_RE"], S["HW_WORK_OBJECT_NOT_PC_RE"], S["PERIPHERAL_V5_RE"]
REPL_RE, STRONG_RE, WEAK_RE, FAIL_RE = S["REPLACEMENT_RE"], S["ROUTINE_STRONG_RE"], S["ROUTINE_WEAK_RE"], S["FAILURE_RE"]
REPL_NOT_PC_RE = S["REPLACEMENT_NOT_PC_RE"]
NOT_PC_DEVICE_RE, DAMAGE_RE = S["NOT_PC_DEVICE_RE"], S["PHYSICAL_DAMAGE_RE"]
# rules v5 keeps (runs/2026-10-15_label_check/DECISION.md); a ticket changed by any other rule keeps its v4 label
KEEP_RULES = list(S.get("KEEP_RULES") or [])
SENT = re.compile(r"(?<=[.!?;>\n])\s+|\s+-\s+|\s*\|\s*")
WINDOW = 40
DH_V4 = C.HW_ISSUE_TYPES
RULES = ["physical damage", "not the PC: store device", "replacement: routine request", "replacement: failure",
         "tie: hardware fix", "fix: hardware work", "work notes: hardware work", "network fault on the PC"]
ADDS = ["replacement: failure", "tie: hardware fix", "fix: hardware work", "work notes: hardware work",
        "network fault on the PC"]
REMOVES = ["not the PC: store device", "replacement: routine request"]


def hardware_work(text):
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


def issue_hits(text):
    """{issue type: keyword hits} with the v4 text clean-up (labels._best_issue)."""
    text = L.NOT_DEVICE_WORDS.sub(" ", text)
    return {name: sum(1 for r in regs if r.search(text)) for name, regs in L._ISSUE_RE}


def network_tie(text, v4_type):
    """True when v4 called the ticket Network only because of the tie rule (a device-health class tied with it)."""
    if v4_type != "Network":
        return False
    h = issue_hits(text)
    top = max(h.values())
    return top > 0 and h["Network"] == top and any(h[c] == top for c in DH_V4)


def _dh_type(text):
    """Device-health issue type for a ticket v5 turns into device health: the device-health class with the most
    keyword hits, else Hardware Fault."""
    h = issue_hits(text)
    best = max(DH_V4, key=lambda c: (h[c], c == "Hardware Fault"))
    return best if h[best] > 0 else "Hardware Fault"


def replacement_class(title, text, fix, notes):
    """Rule 6 for replacement / request tickets: (class, evidence). class = 'failure' (a failure symptom is named),
    'routine' (refresh, new starter, asset request, or an age / spec reason with no failure named), 'unclear', or ''
    (not a replacement ticket, or a peripheral named in the title - e.g. a printer whole-unit replacement - or printer
    work in the text; a monitor or keyboard plugged into the PC may be mentioned)."""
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


def label_one(title, text, fix, notes, v4_type, v4_dh):
    """(issue_type_v5, is_device_health_v5, rule, evidence, replacement_class) for one ticket. rule = the first v5
    rule that changes the v4 label ('' if none); evidence = the phrase it fired on (kept local, never shared unmasked)."""
    periph = bool(PERIPH_RE.search(text)) or v4_type == "Peripheral / Accessory"
    # physical damage to the PC (liquid spill, cracked or broken screen, dropped device): own flag, never device health
    # for the prediction model (rule is set whatever v4 said; physical_damage = rule == "physical damage")
    dmg = DAMAGE_RE.search(f"{text} {fix}")
    if dmg and not periph:
        return "Physical damage", False, "physical damage", dmg.group(0), ""
    # devices that are not the PC (self-checkout, cash recycler, POS card reader, charger, phone, camera, recorder)
    if v4_dh:
        dev = NOT_PC_DEVICE_RE.search(text)
        if dev:
            return "Not the PC (store device)", False, "not the PC: store device", dev.group(0), ""
    # (6) replacement / request tickets
    rc, rc_ev = replacement_class(title, text, fix, notes)
    if rc == "routine":
        return "Request / refresh", False, ("replacement: routine request" if v4_dh else ""), rc_ev, rc
    if rc == "failure" and not v4_dh:
        return _dh_type(text), True, "replacement: failure", rc_ev, rc
    r = _label_rest(text, fix, notes, v4_type, v4_dh, periph)
    return (*r, rc)


def _label_rest(text, fix, notes, v4_type, v4_dh, periph):
    if v4_dh:
        return v4_type, True, "", ""
    # (7) tie between a device-health class and Network, fix section shows hardware work - not for network
    # infrastructure or access tickets (as rule c)
    hw_fix = hardware_work(fix)
    if hw_fix and network_tie(text, v4_type) and not NET_INFRA_RE.search(text):
        return _dh_type(text), True, "tie: hardware fix", hw_fix[1]
    # (c) hardware work in the fix section, else in the work notes - not for peripherals / other store devices, nor for
    # tickets about network infrastructure or access, which (b) keeps out of device health
    if not periph and not NET_INFRA_RE.search(text):
        if hw_fix:
            return _dh_type(text), True, "fix: hardware work", hw_fix[1]
        hw_notes = hardware_work(notes)
        if hw_notes:
            return _dh_type(text), True, "work notes: hardware work", hw_notes[1]
    # (a) network fault on the PC itself, (b) unless it is about network infrastructure or access
    net = NET_PC_RE.search(text)
    if net and not NET_INFRA_RE.search(text) and not periph:
        return "Network adapter (PC)", True, "network fault on the PC", net.group(0)
    return v4_type, False, "", ""


def label_v5(t):
    """t: ticket frame with short_description, description, category, subcategory, close_notes, close_code,
    work_notes, issue_type (v4) and is_device_health (v4). Returns a frame (same index) with issue_type_v5,
    is_device_health_v5, rule_v5, evidence_v5, replacement_class (rule 6) and network_tie_v4 (v4 gave a device-health /
    Network tie to Network).
    description and close_notes are cut to 1,500 characters as for v4."""
    s = lambda c: t[c].fillna("").astype(str)                                  # noqa: E731
    text = (s("short_description") + " " + s("description").str.slice(0, 1500) + " " + s("category") + " "
            + s("subcategory")).str.lower()
    notes = s("close_notes").str.slice(0, 1500)
    fix = [(L.fix_section(n) + " " + c).lower() if L.fix_section(n) or not n.strip() else ""
           for n, c in zip(notes, s("close_code"))]
    wn = s("work_notes").str.lower()
    out = [label_one(ti, a, b, c, d, bool(e)) for ti, a, b, c, d, e in
           zip(s("short_description").str.lower(), text, fix, wn, t["issue_type"].astype(str), t["is_device_health"])]
    res = pd.DataFrame(out, columns=["issue_type_v5", "is_device_health_v5", "rule_v5", "evidence_v5",
                                     "replacement_class"], index=t.index)
    res["is_device_health_v5"] = res["is_device_health_v5"].astype(bool)
    if KEEP_RULES:            # only the kept rules change the v4 label; every other change is undone
        v4_type, v4_dh = t["issue_type"].astype(str).to_numpy(), t["is_device_health"].astype(bool).to_numpy()
        undo = ~res["rule_v5"].isin(KEEP_RULES).to_numpy()
        res["candidate_rule_v5"] = res["rule_v5"].where(undo, "")          # what an unkept rule would have done
        res.loc[undo, "issue_type_v5"] = v4_type[undo]
        res.loc[undo, "is_device_health_v5"] = v4_dh[undo]
        res.loc[undo, "rule_v5"] = ""
        res.loc[undo, "evidence_v5"] = ""
    res["physical_damage"] = res["rule_v5"].eq("physical damage")
    # ticket side (text model target, likely fix): hardware = v4 device health (store-device hardware work included)
    # or physical damage; the PC-only v5 rules apply to the prediction model only
    res["ticket_side_hardware"] = t["is_device_health"].astype(bool).to_numpy() | res["is_device_health_v5"] \
        | res["physical_damage"]
    res["network_tie_v4"] = [network_tie(a, d) for a, d in zip(text, t["issue_type"].astype(str))]
    return res


def long_table(t, res):
    """Both label versions per ticket, one row per (ticket, label_version): what data/tickets/labels/ stores."""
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

