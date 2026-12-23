#!/usr/bin/env python3
"""Label version v5 beside v4 (docs/LABELS.md). Does not rebuild examples or train anything.

  python3 scripts/build_labels_v5.py [--out runs/<date>_labels_v5]

  * labels every ticket in data/tickets/ with v5 (src/orion_ew/labels/labels_v5.py; rules in configs/labels.yaml) and
    stores both versions per ticket in data/tickets/labels/<week>.parquet (number, label_version, issue_type,
    is_device_health, label_rule); the pipeline keeps reading v4 (LABEL_VERSION) until v5 is approved;
  * --out (no identifiers): counts.json, review_examples.md (anonymised W35-W39 examples per v5 rule and for the
    replacement split); the blind label check is scripts/build_label_check.py;
  * docs/LABELS.md.
Rules were chosen on W35-W39 tickets; W40-W41 counts are reported for the record only.
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.common import privacy as PV  # noqa: E402
from orion_ew.common.textmask import masker  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.labels import labels_v5 as V  # noqa: E402

SPL = C.cfg("splits")["v5"]
DEV, REC = list(SPL["final_training_weeks"]), list(SPL["locked_test_weeks"])
CUTOFF = pd.Timestamp(SPL["label_cutoff"])
COLS = ["number", "short_description", "description", "category", "subcategory", "close_notes", "close_code",
        "work_notes", "issue_type", "is_device_health", "opened_at_ts", "pc_key_v5"]
N_EX, SEED = 30, 42
ADD_RULES = V.ADDS
WHOLE_UNIT = "ncr - windows hardware - whole unit replacement"


def label_weeks(out_dir):
    usable = ST.usable_pcs_v5(("main",))
    keep, cand, docs = [], [], []
    for f in sorted(C.TICKETS_STORE.glob("*.parquet")):
        t = pd.read_parquet(f, columns=COLS)
        for c in COLS:
            if str(t[c].dtype) == "string":
                t[c] = t[c].fillna("").astype(str)
        r = V.label_v5(t)
        lt = V.long_table(t, r)
        assert (lt.loc[lt["label_version"] == "v4", "is_device_health"].to_numpy() == t["is_device_health"].to_numpy()).all()
        (C.TICKETS_STORE / "labels").mkdir(exist_ok=True)
        lt.to_parquet(C.TICKETS_STORE / "labels" / f.name, index=False, compression="zstd")
        s = pd.DataFrame({"number": t["number"], "week": f.stem, "opened_at": t["opened_at_ts"],
                          "pc_key": t["pc_key_v5"], "linked": t["pc_key_v5"].isin(usable),
                          "title": t["short_description"], "v4_type": t["issue_type"].astype(str),
                          "v4": t["is_device_health"].astype(bool)}).join(r.drop(columns="evidence_v5"))
        s["whole_unit"] = t["short_description"].str.lower().str.strip().str.contains(WHOLE_UNIT, regex=False)
        keep.append(s)
        if f.stem in DEV:     # text kept only for W35-W39 review candidates (and the masking vocabulary)
            c = t[["number", "short_description", "description", "close_notes", "close_code", "work_notes",
                   "issue_type", "is_device_health"]].join(r)
            c["week"], c["linked"] = f.stem, t["pc_key_v5"].isin(usable)
            cand.append(c[(c["rule_v5"] != "") | c["replacement_class"].isin(["failure", "routine"])])
            docs.append((t["short_description"] + " " + t["description"].str.slice(0, 600)).str.lower())
        print(f"  {f.stem}: {len(t):,} tickets | v4 device health {int(s['v4'].sum()):,} | v5 "
              f"{int(s['is_device_health_v5'].sum()):,}", flush=True)
    return pd.concat(keep, ignore_index=True), pd.concat(cand, ignore_index=True), pd.concat(docs, ignore_index=True)


# ---------------------------------------------------------------------------------------------------- counts
def kinds(d):
    return {"tickets": int(len(d)), "device_health_v4": int(d["v4"].sum()), "device_health_v5": int(d["is_device_health_v5"].sum()),
            "added_by_v5": int((~d["v4"] & d["is_device_health_v5"]).sum()),
            "removed_by_v5": int((d["v4"] & ~d["is_device_health_v5"]).sum())}


def counts(s):
    res = {"per_week": {}, "per_type": {}, "by_rule": {}, "replacement": {}, "network_tie_v4": {}, "pcs": {}}
    for scope, d in (("all", s), ("linked", s[s["linked"]])):
        res["per_week"][scope] = {w: kinds(g) for w, g in d.groupby("week")}
        for per, weeks in (("W35-W39", DEV), ("W40-W41", REC)):
            g = d[d["week"].isin(weeks)]
            res["per_week"][scope][per] = kinds(g)
            t4 = g.groupby("v4_type").agg(tickets=("v4", "size"), device_health=("v4", "sum"))
            t5 = g.groupby("issue_type_v5").agg(tickets=("is_device_health_v5", "size"),
                                                device_health=("is_device_health_v5", "sum"))
            res["per_type"].setdefault(scope, {})[per] = {
                "v4": {k: {kk: int(vv) for kk, vv in v.items()} for k, v in t4.to_dict("index").items()},
                "v5": {k: {kk: int(vv) for kk, vv in v.items()} for k, v in t5.to_dict("index").items()}}
            ch = g[g["rule_v5"] != ""]
            res["by_rule"].setdefault(scope, {})[per] = {
                k: {"tickets": int(len(x)), "added": int((~x["v4"] & x["is_device_health_v5"]).sum()),
                    "removed": int((x["v4"] & ~x["is_device_health_v5"]).sum()),
                    "v4_types": x["v4_type"].value_counts().head(6).to_dict()} for k, x in ch.groupby("rule_v5")}
            rp = g[g["replacement_class"] != ""]
            res["replacement"].setdefault(scope, {})[per] = {
                "whole_unit_tickets": int(g["whole_unit"].sum()),
                "by_class": {f"{'whole-unit' if wu else 'other replacement / request'}": {
                    c: {"tickets": int(len(x)), "device_health_v4": int(x["v4"].sum()),
                        "device_health_v5": int(x["is_device_health_v5"].sum())} for c, x in grp.groupby("replacement_class")}
                    for wu, grp in rp.groupby("whole_unit")},
                "other_patterns_top_titles": {c: x.loc[~x["whole_unit"], "title"].str.lower().str.replace(r"\d+", "#", regex=True)
                                              .str.strip().value_counts().head(8).to_dict() for c, x in rp.groupby("replacement_class")}}
            nt = g[g["network_tie_v4"]]
            res["network_tie_v4"].setdefault(scope, {})[per] = {
                "tickets_v4_sent_to_network_by_tie": int(len(nt)), "of_which_whole_unit": int(nt["whole_unit"].sum()),
                "device_health_under_v5": int(nt["is_device_health_v5"].sum()),
                "whole_unit_device_health_under_v5": int(nt.loc[nt["whole_unit"], "is_device_health_v5"].sum()),
                "v5_rule_for_these": nt["rule_v5"].replace("", "unchanged").value_counts().to_dict()}
    for scope, d in (("all", s), ("linked", s[s["linked"]])):
        pdg = d[d["physical_damage"]]
        res.setdefault("physical_damage", {})[scope] = {
            **{w: int(n) for w, n in pdg.groupby("week").size().items()},
            **{per: {"tickets": int(pdg["week"].isin(wk).sum()),
                     "were_device_health_in_v4": int((pdg["week"].isin(wk) & pdg["v4"]).sum()),
                     "pcs": int(pdg.loc[pdg["week"].isin(wk), "pc_key"].replace("", pd.NA).dropna().nunique())
                     if scope == "linked" else None} for per, wk in (("W35-W39", DEV), ("W40-W41", REC))}}
    # PCs (item 9): W35-W39 tickets opened by the cut-off on usable PCs
    d = s[s["linked"] & s["week"].isin(DEV) & (s["opened_at"] < CUTOFF + pd.Timedelta(days=1))]
    pc = d.groupby("pc_key").agg(v4=("v4", "any"), v5=("is_device_health_v5", "any"), n=("v4", "size"))
    res["pcs"] = {"pcs_with_a_ticket": int(len(pc)), "pcs_all_tickets_non_device_health_v4": int((~pc["v4"]).sum()),
                  "of_which_device_health_under_v5": int((~pc["v4"] & pc["v5"]).sum()),
                  "pcs_device_health_v4": int(pc["v4"].sum()),
                  "pcs_device_health_v4_not_v5": int((pc["v4"] & ~pc["v5"]).sum()),
                  "pcs_device_health_v5": int(pc["v5"].sum()),
                  "pcs_left_out_of_training_physical_damage": int(d.loc[d["physical_damage"], "pc_key"].nunique())}
    return res


# ------------------------------------------------------------------------------------------------- anonymising
def snippet(row, ev, mask, width=70):
    """Masked text around the phrase the rule fired on (ticket text, fix section or work notes)."""
    fix = L.fix_section(str(row["close_notes"])[:1500])
    for src in (str(row["short_description"]) + " " + str(row["description"])[:1500], fix, str(row["work_notes"])):
        low = re.sub(r"\s+", " ", src).lower()
        i = low.find(str(ev).lower()) if ev else -1
        if i >= 0:
            return mask(low[max(0, i - width):i + len(ev) + width])
    return mask(re.sub(r"\s+", " ", str(row["description"]))[:2 * width].lower())


def examples(cand, mask):
    groups = [(f"v5 rule: {r}", cand["rule_v5"] == r) for r in ADD_RULES + V.REMOVES + ["physical damage"]]
    groups += [("replacement split: failure-driven (counts as device health)", cand["replacement_class"] == "failure"),
               ("replacement split: routine refresh / new starter / asset request (does not count)",
                cand["replacement_class"] == "routine")]
    out = {}
    for name, sel in groups:
        g = cand[sel]
        pool = pd.concat([g[g["linked"]].sample(frac=1, random_state=SEED), g[~g["linked"]].sample(frac=1, random_state=SEED)])
        rows = []
        for _, r in pool.iterrows():
            title = mask(r["short_description"])
            ev = snippet(r, r["evidence_v5"], mask)
            if sum(PV.scan_text(f"{title} {ev}").values()):
                continue                                          # anything that still looks like an identifier: skip
            rows.append({"id": A.key(r["number"], "inc"), "week": r["week"][-3:], "linked": "yes" if r["linked"] else "no",
                         "v4": f"{r['issue_type']} ({'DH' if r['is_device_health'] else 'not DH'})",
                         "v5": f"{r['issue_type_v5']} ({'DH' if r['is_device_health_v5'] else 'not DH'})",
                         "title": title, "evidence": ev})
            if len(rows) == N_EX:
                break
        out[name] = {"available": int(len(g)), "available_linked": int(g["linked"].sum()), "rows": rows}
    return out


def write_examples(ex, path):
    lines = ["# v5 label review: anonymised W35-W39 examples", "",
             "Hashed IDs (`inc_` + salted hash; the key stays on this laptop), masked title and the text around the phrase "
             "the rule fired on. Masking keeps only frequent ticket words that are not names, hostnames or serial "
             "numbers (`▪` = a masked word, `#` = a number). Linked PCs first (random order, seed 42), then unlinked "
             "tickets if a group has fewer than 30 linked ones. Every row passed the privacy scan.", ""]
    for name, g in ex.items():
        lines += [f"## {name}", "", f"{g['available']:,} W35-W39 tickets in this group ({g['available_linked']:,} on a "
                  f"linked PC); {len(g['rows'])} shown.", "",
                  "| # | id | week | linked | v4 | v5 | title | evidence |", "|---:|---|---|---|---|---|---|---|"]
        for i, r in enumerate(g["rows"], 1):
            lines.append(f"| {i} | {r['id']} | {r['week']} | {r['linked']} | {r['v4']} | {r['v5']} | {r['title']} | "
                         f"{r['evidence']} |")
        lines.append("")
    path.write_text("\n".join(lines))


# --------------------------------------------------------------------------------------------------- LABELS.md
def table_week(res, scope):
    pw = res["per_week"][scope]
    lines = ["| week | tickets | device health v4 | device health v5 | added by v5 | removed by v5 |",
             "|---|---:|---:|---:|---:|---:|"]
    for w in DEV + ["W35-W39"] + REC + ["W40-W41"]:
        k = pw[w]
        b = "**" if w.startswith("W") else ""
        lines.append(f"| {b}{w}{b} | {k['tickets']:,} | {k['device_health_v4']:,} | {k['device_health_v5']:,} | "
                     f"{k['added_by_v5']:,} | {k['removed_by_v5']:,} |")
    return "\n".join(lines)


def table_type(res, scope, per):
    t = res["per_type"][scope][per]
    types = sorted(set(t["v4"]) | set(t["v5"]), key=lambda k: -t["v5"].get(k, t["v4"].get(k, {})).get("tickets", 0))
    dh4, dh5 = C.HW_ISSUE_TYPES, C.HW_ISSUE_TYPES_V5
    lines = ["| issue type | v4 tickets | v4 device health | v5 tickets | v5 device health |", "|---|---:|---:|---:|---:|"]
    for k in types:
        a, b = t["v4"].get(k, {"tickets": 0, "device_health": 0}), t["v5"].get(k, {"tickets": 0, "device_health": 0})
        tag = " (DH type)" if k in dh5 else ""
        lines.append(f"| {k}{tag} | {a['tickets']:,} | {a['device_health']:,} | {b['tickets']:,} | {b['device_health']:,} |")
    lines.append(f"\nDH types: v4 {', '.join(sorted(dh4))}; v5 adds Network adapter (PC). In v5 a ticket of another "
                 "type can be device health through rules c, 6 and 7 (its v5 type is then its best device-health "
                 "keyword class, else Hardware Fault).")
    return "\n".join(lines)


def table_rules(res, per):
    lines = ["| v5 rule (first that fires) | linked: added | linked: removed | all tickets: added | all tickets: removed |",
             "|---|---:|---:|---:|---:|"]
    lk, al = res["by_rule"]["linked"][per], res["by_rule"]["all"][per]
    for r in V.RULES:
        a, b = lk.get(r, {"added": 0, "removed": 0}), al.get(r, {"added": 0, "removed": 0})
        lines.append(f"| {r} | {a['added']:,} | {a['removed']:,} | {b['added']:,} | {b['removed']:,} |")
    return "\n".join(lines)


def write_labels_md(res, path, out_rel, ex):
    lk, al = res["per_week"]["linked"]["W35-W39"], res["per_week"]["all"]["W35-W39"]
    rp = res["replacement"]["linked"]["W35-W39"]["by_class"]
    rpa = res["replacement"]["all"]["W35-W39"]["by_class"]
    nt, nta = res["network_tie_v4"]["linked"]["W35-W39"], res["network_tie_v4"]["all"]["W35-W39"]
    pcs = res["pcs"]

    def rc(d, grp, cls, key="tickets"):
        return d.get(grp, {}).get(cls, {}).get(key, 0)
    rep_rows = []
    for grp in ("whole-unit", "other replacement / request"):
        for cls in ("failure", "routine", "unclear"):
            rep_rows.append(f"| {grp} | {cls} | {rc(rp, grp, cls):,} | {rc(rp, grp, cls, 'device_health_v4'):,} | "
                            f"{rc(rp, grp, cls, 'device_health_v5'):,} | {rc(rpa, grp, cls):,} |")
    path.write_text(f"""# Ticket labels: v4 and v5

*Code: `src/orion_ew/labels/labels.py` (v4), `src/orion_ew/labels/labels_v5.py` (v5); rules in `configs/labels.yaml`.
Built by `python3 scripts/build_labels_v5.py` ({date.today()}; counts in `{out_rel}/counts.json`). **v4 is the label
the pipeline reads** (`LABEL_VERSION: v4`) until v5 is approved; nothing was retrained and no example was rebuilt.*

## Where the labels are

`data/tickets/labels/<week>.parquet`: one row per ticket and label version - `number`, `label_version` (v4 / v5),
`issue_type`, `is_device_health`, `label_rule` (the v5 rule that changed the v4 label, empty otherwise),
`physical_damage` and `ticket_side_hardware` (device health or physical damage: hardware for the text model and the
likely fix; the ticket-side models are not retrained here). The v4 rows
equal the `issue_type` / `is_device_health` columns of `data/tickets/<week>.parquet` (checked for every ticket).
`store.tickets_v5(labels=...)` reads a version (argument, else env `ORION_LABEL_VERSION`, else `LABEL_VERSION`); the
v4 path is the code as before.

**Work notes decide labels only.** v5 may read the work notes, the close notes and the close code; models never do:
every model reads ticket text only through `labels.model_text` (title + description, config `MODEL_TEXT_FIELDS`), which
refuses the label-only fields (`LABEL_ONLY_FIELDS`: work notes, close notes, close code, comments); `tickets_v5` does
not even return the work notes. The text model's inputs are unchanged.

## v4 rules (unchanged)

- Issue type = the class with the most keyword hits over title, description, category and subcategory (8 classes).
  Product names and app restarts are removed first ("Power BI", "restart Outlook"); a peripheral word makes the ticket
  Peripheral / Accessory; "live caption" tickets are Software / Application.
- **Tie rule (V1):** on a tie between a device-health class and another class, the other class wins.
- Device health = issue type in Disk / Storage, Performance / Slowness, Crash / Freeze, Boot / Power, Hardware Fault.
  The fix (resolution) is used only for the text model's target, never for the label.

## v5 rules

Applied on top of v4, in this order (the first rule that fires names the change; decisions of 2026-10-15 included):

0. **Physical damage.** Liquid spill, water damage, cracked / broken / damaged screen or display, dropped device,
   "physical damage" (in the ticket text or the fix section; not for peripherals) -> issue type **Physical damage**,
   flag `physical_damage`. **Prediction model:** neither device health nor healthy - the PC is left out of any example
   whose label window holds the ticket (`v5_dataset.assign`, active only with v5 labels; training: opened by the
   cut-off; locked test: 28 Sep - 10 Oct). **Ticket side** (text model target, likely fix): counts as hardware
   (`ticket_side_hardware`).
1. **Not the PC.** A ticket v4 calls device health that is about a charger, self-checkout, cash recycler, POS card
   reader (card / debit reader, ICC slot, PIN pad), phone, security camera or video recorder is not device health in v5
   (this includes v4's self-checkout cash-recycler tickets). POS registers in general are not on this list.
2. **Replacement / request tickets (6).** Titles or text such as whole-unit replacement, hardware replacement, loaner
   replacement, new PC / laptop set-up, refresh - unless the title names a peripheral (printer whole-unit replacements
   stay peripheral). A **routine** refresh, end-of-life or under-spec swap, new-starter set-up, asset request,
   relocation or remodel is **not device health**, whatever the fix (age / spec reasons count as routine only when no
   failure symptom is named). One that names a **failure** symptom (does not power on or boot, slow, freezing, crash,
   blue screen, overheating, noise, damaged, disk / storage, battery, boot loop, ...) **is device health**. Neither:
   left to the rules below.
3. **Tie rule (7).** When v4's keyword hits tie between a device-health class and Network (v4 gives it to Network) and
   the fix section shows hardware work, the ticket is device health - unless it is about network infrastructure or
   access (as rule c).
4. **Hardware work (c).** The fix section, else the work notes, says the hardware was replaced or repaired, the PC was
   reimaged, the BIOS / firmware or a device driver was updated, or the disk was cleaned up -> device health, unless
   the ticket is about a peripheral or another store device (printer, monitor, dock, mouse, keyboard, scanner, headset,
   charger, self-checkout, POS, phone, camera / NVR) or about network infrastructure or access (rule b). Only
   completed work counts: a sentence that advises, requests, plans or reports failing the work is skipped, and work
   whose object (40 characters around) is a peripheral, cable, switch, app or account is not hardware work on the PC.
   **(d)** A restart or a Windows / app update is not hardware work and changes nothing.
5. **Network fault on the PC (a).** The ticket names the PC's own network hardware: network adapter, NIC, Ethernet
   port, Wi-Fi card or wireless adapter (incl. "Wi-Fi icon / option missing", "no Wi-Fi adapter"), network driver ->
   device health, issue type **Network adapter (PC)**. **(b)** Not when the ticket is about network infrastructure or
   access: VPN, outages, DNS, DHCP, access points, store / site network, passwords, access requests, mapped network
   drives (not the "DNS: <name>" field of store ticket templates, nor "AP" = asset protection).

The rules were chosen and checked on **W35-W39 tickets only**; review examples and hand-check samples come only from
W35-W39. W40-W41 counts below are for the record, computed once after the rules were fixed.

## Counts per week

Linked = tickets on a usable PC (v5 link: exactly one non-virtual, non-ambiguous machine) - the ones that make labels.

**Linked tickets**

{table_week(res, "linked")}

**All tickets**

{table_week(res, "all")}

## What each new rule adds (W35-W39)

{table_rules(res, "W35-W39")}

v5 adds **{lk['added_by_v5']:,}** linked device-health tickets in W35-W39 (v4 {lk['device_health_v4']:,} -> v5
{lk['device_health_v5']:,}) and removes {lk['removed_by_v5']:,} (store devices, routine requests and physical damage v4
called device health); over all tickets {al['added_by_v5']:,} added and {al['removed_by_v5']:,} removed. Each ticket is
counted under the first rule that fires.

**Physical damage:** {res['physical_damage']['linked']['W35-W39']['tickets']:,} linked W35-W39 tickets
({res['physical_damage']['linked']['W35-W39']['were_device_health_in_v4']:,} of them device health in v4) on
{res['physical_damage']['linked']['W35-W39']['pcs']:,} PCs; {res['physical_damage']['all']['W35-W39']['tickets']:,} over all
tickets. W40-W41 (record): {res['physical_damage']['linked']['W40-W41']['tickets']:,} linked,
{res['physical_damage']['all']['W40-W41']['tickets']:,} over all tickets. Under v5 the PCs with such a ticket by the
cut-off ({pcs['pcs_left_out_of_training_physical_damage']:,}) would be left out of training.

W40-W41, for the record:

{table_rules(res, "W40-W41")}

## Counts per issue type (linked tickets)

**W35-W39**

{table_type(res, "linked", "W35-W39")}

**W40-W41 (record)**

{table_type(res, "linked", "W40-W41")}

## Whole-unit replacements and similar requests (rule 6, W35-W39)

"{WHOLE_UNIT}" has {res['replacement']['linked']['W35-W39']['whole_unit_tickets']:,} linked W35-W39 tickets
({res['replacement']['all']['W35-W39']['whole_unit_tickets']:,} over all tickets; the 543 in DATA_INVENTORY.md were counted
with v4's link on the data that inventory covered). Split (printer whole-unit replacements are left out as peripherals):

| pattern | class | linked tickets | device health v4 | device health v5 | all tickets |
|---|---|---:|---:|---:|---:|
{chr(10).join(rep_rows)}

**v4's tie rule sent {nt['tickets_v4_sent_to_network_by_tie']:,} linked W35-W39 tickets to Network** (a device-health
class tied with Network; {nta['tickets_v4_sent_to_network_by_tie']:,} over all tickets), **{nt['of_which_whole_unit']:,}
of them whole-unit replacements**. Under v5, {nt['device_health_under_v5']:,} of the {nt['tickets_v4_sent_to_network_by_tie']:,}
are device health ({nt['whole_unit_device_health_under_v5']:,} of the whole-unit ones); by rule:
{', '.join(f"{k} {v:,}" for k, v in nt['v5_rule_for_these'].items())}.

## PCs whose label changes (W35-W39)

Of {pcs['pcs_with_a_ticket']:,} PCs with a linked ticket opened in W35-W39, {pcs['pcs_all_tickets_non_device_health_v4']:,}
had only non-device-health tickets under v4 (other-ticket PCs). **{pcs['of_which_device_health_under_v5']:,} of them
become device-health PCs under v5.** {pcs['pcs_device_health_v4_not_v5']:,} PCs lose their only device-health ticket
(store devices, routine requests or physical damage). Device-health PCs: v4 {pcs['pcs_device_health_v4']:,}, v5 {pcs['pcs_device_health_v5']:,}. These
are other-ticket PCs - the group the pull check found busier (CPU) than clean PCs. Examples were not rebuilt.

## Review and hand check

- Anonymised W35-W39 examples of every v5 rule and of the replacement split: `{out_rel}/review_examples.md`
  ({sum(len(g['rows']) for g in ex.values())} rows, hashed IDs, masked text, privacy-scanned).
- Blind label check (decides v4 vs v5 and which v5 rules stay): `scripts/build_label_check.py` ->
  `runs/<date>_label_check/` (label sheet, second-rater sheet, guide, draft gold-protocol amendment); scored by
  `scripts/score_label_check.py` after the sheets are filled.
""")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_labels_v5"))
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    print("[labels v5] labelling every ticket", flush=True)
    s, cand, docs = label_weeks(out)
    res = counts(s)
    res["rules_chosen_on"], res["record_only"] = DEV, REC
    print("[labels v5] review examples (W35-W39 only)", flush=True)
    mask = masker(docs)
    del docs
    ex = examples(cand, mask)
    write_examples(ex, out / "review_examples.md")
    res["review_examples"] = {k: {"available": v["available"], "shown": len(v["rows"])} for k, v in ex.items()}
    (out / "counts.json").write_text(json.dumps(res, indent=1, default=str))
    write_labels_md(res, ROOT / "docs" / "LABELS.md", out.relative_to(ROOT), ex)
    print(json.dumps({"W35-W39 linked": res["per_week"]["linked"]["W35-W39"], "pcs": res["pcs"],
                      "network_tie_v4": res["network_tie_v4"]["linked"]["W35-W39"]}, indent=1))
    print(f"saved {out} and docs/LABELS.md")


if __name__ == "__main__":
    main()
