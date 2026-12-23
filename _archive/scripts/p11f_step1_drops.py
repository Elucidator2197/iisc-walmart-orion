#!/usr/bin/env python3
"""Prompt 11f step 1: every place data is dropped, from the raw files to the served model, with what it removes per
week (W23-W39 only; W40-W43 never read: tickets from the W23-W39 week files cut at the 27 Sep label cut-off,
telemetry from the W23-W39 week files).

Measured here (the raw parse stage is scripts/p11f_step1_raw.py):
  tickets per week: raw rows and unique tickets per raw week folder, the store, the W34 gap (as found, from the
      replaced file), labels (v4 device health, the store-device removal, physical damage, v5 device health),
      link outcome per kind for all tickets and for device-health tickets, why device-health tickets stay unlinked;
  registry groups: PCs, PC-days per week, linked tickets and device-health tickets per week per group;
  example stage: Prompt 11c's frame rebuilt (R0, scripts/p11f_common.py) - per week device-health cases found,
      with 7 days of data, healthy candidates, sampled, dropped for coverage; the v6 part's one-example-per-PC,
      clean-PC hold-out, sampling-before-coverage and physical-damage counts; the Saturday label windows that reach
      into a validation week; the known-problem share;
  serving: what the daily list leaves out.
Every drop point gets its file and line (found by searching the code, so the line is exact), what it does, the
reason recorded and whether it was tested. Writes runs/2026-10-24_11f/step1_drop_ledger.csv (one row per drop point),
step1_drop_per_week.csv (drop point, week, measure, value) and step1_drops.json; one results row per measured value.
"""

import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402

RUN = P.RUN
WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]
PW = []          # (id, week, measure, value)
LEDGER = []


def loc(path, pattern, nth=0):
    """'path:line' of the nth line matching pattern (regex)."""
    lines = (ROOT / path).read_text().splitlines()
    hits = [i + 1 for i, s in enumerate(lines) if re.search(pattern, s)]
    return f"{path}:{hits[nth]}" if len(hits) > nth else f"{path} (pattern not found: {pattern})"


def pw(i, week, measure, value):
    PW.append({"id": i, "week": week, "measure": measure, "value": value})


def ledger(i, stage, where, what, removes, reason, tested, result="", note=""):
    LEDGER.append({"id": i, "stage": stage, "file_line": where, "what_it_does": what, "removes_total": removes,
                   "reason_recorded": reason, "tested_or_judgement": tested, "test_result": result, "note": note})


def week_of(ts):
    return P.iso_week(ts)


def main():
    tm = P.Timer("11f step 1 drop ledger rerun 2")
    t = P.tickets()
    t["week"] = week_of(t["opened_at"])
    reg = P.registry()
    grp = reg.set_index("pc_key")["exclusion"]
    t["group"] = t["pc_key"].map(grp).fillna("(not linked)")
    res = {}

    # ── tickets: raw copies, de-duplication, the W34 gap ──────────────────────────────────────────────────────────
    con = P.duck()
    raw = []
    for wk in WEEKS:
        for f in sorted((ROOT / "data/raw/snow/incidents" / wk).glob("snow_*.jsonl*")):
            r = con.execute(f"""SELECT count(*) AS rows, count(DISTINCT number) AS uniq,
                    count(*) FILTER (WHERE substr(opened_at, 1, 10) < '2026-09-28') AS rows_by_cutoff
                    FROM read_json('{f}', format='newline_delimited', columns={{'number': 'VARCHAR', 'opened_at': 'VARCHAR'}},
                    ignore_errors=true)""").df().iloc[0]
            raw.append({"week": wk, "file": f.name, "rows": int(r["rows"]), "unique": int(r["uniq"])})
    raw = pd.DataFrame(raw)
    store_n = t.groupby("source_week").size()
    for wk, g in raw.groupby("week"):
        pw("S8", wk, "raw rows (all files of the week folder)", int(g["rows"].sum()))
        pw("S8", wk, "duplicate rows inside a file", int((g["rows"] - g["unique"]).sum()))
        pw("S8", wk, "tickets kept in the store from this folder", int(store_n.get(wk, 0)))
    res["raw_ticket_files"] = raw.to_dict("records")
    old34 = pd.read_parquet(RUN / "replaced/tickets__2026-W34.parquet", columns=["number"])
    fx = json.loads((RUN / "fix_w34_tickets.json").read_text())
    w34 = t[t["week"] == "2026-W34"]
    pw("S7", "2026-W34", "tickets in the store before Prompt 11f", int(len(old34)))
    pw("S7", "2026-W34", "tickets in the store after the fix", int(len(w34)))
    pw("S7", "2026-W34", "device-health tickets (v5) missing before the fix", int(w34["dh_v5"].sum()))
    pw("S7", "2026-W34", "linked device-health tickets (v5, v6 links) missing before the fix",
       int((w34["dh_v5"] & w34["link"].isin(P.V6_LINKS)).sum()))
    ledger("S7", "ticket store", "scripts/integrate_11d2_incremental.py (AFFECTED_WEEKS) and the 24 Oct 01:28-01:35 history "
           "build of data/tickets/2026-W23..W33.parquet; W34 never written",
           "data/tickets/2026-W34.parquet kept the 22 Oct file (6 spill-over tickets of 23 Aug); the ~100,600 W34 tickets "
           "of data/raw/snow/incidents/2026-W34/snow_history.jsonl.gz never reached the store, the labels or the links",
           f"{fx['tickets_after'] - fx['tickets_before']:,} tickets, {fx['device_health_v5']:,} device-health (v5), "
           f"{int((w34['dh_v5'] & w34['link'].isin(P.V6_LINKS)).sum())} of them linked to a fleet PC",
           "none (an omission, not a rule): Prompt 11d2's count check compared the API with the raw files, not the store",
           "bug, fixed in Prompt 11f", "after the fix the store holds 8,825-17,039 tickets a day 17-23 Aug, within 4 of the "
           "API count every day (runs/2026-10-24_11f/fix_w34_tickets.json)",
           "every study since Prompt 11d (11d, 11d2, 11e, 11c) ran without them: 11c's W32-W34 examples lost 102 / 125 / 22 "
           "device-health cases (see E-rows)")
    ledger("S8", "ticket store", loc("scripts/integrate_11d2.py", r"if rank >= rank_of.get\(num, -1\)"),
           "one copy per ticket number: a refresh / completeness copy beats the weekly pull, which beats a gap-day copy; "
           "duplicate rows inside a file dropped",
           f"{int((raw['rows'] - raw['unique']).sum()):,} duplicate rows inside W23-W39 files (no ticket lost)",
           "DECISIONS 2026-10-22 'Ticket copies'", "rule (no information lost: same ticket number)",
           "", "copies differ only in later edits; the newest copy wins")
    ledger("S9", "ticket store", loc("scripts/integrate_11d2_incremental.py", r"spill = df\[df\[\"week\"\] != target_wk\]"),
           "the per-week rebuild writes only the tickets whose opened day falls in the folder's own week; spill-over "
           "tickets (opened in another week) are logged, not written",
           f"{sum(fx['rebuild']['spillover'].values())} W34-folder tickets opened in W33 (W33's own file holds its days)",
           "none recorded", "judgement (code comment: 'will be handled by reading the existing parquet')",
           "", "negligible: <= 6 tickets per week boundary")

    # ── labels ────────────────────────────────────────────────────────────────────────────────────────────────────
    for wk, g in t.groupby("week"):
        if wk not in WEEKS:
            continue
        lk = g["link"].isin(P.V6_LINKS)
        pop = g["group"].isin(["in", "retired"])
        pw("LB", wk, "tickets", int(len(g)))
        pw("LB", wk, "device health v4", int(g["dh_v4"].sum()))
        pw("LB", wk, "removed by 'not the PC: store device' (v4 device health -> not)", int((g["label_rule"] == "not the PC: store device").sum()))
        pw("LB", wk, "physical damage flag", int(g["physical_damage"].sum()))
        pw("LB", wk, "device health v5", int(g["dh_v5"].sum()))
        pw("LB", wk, "device health v4, linked to a population PC", int((g["dh_v4"] & lk & pop).sum()))
        pw("LB", wk, "device health v5, linked to a population PC", int((g["dh_v5"] & lk & pop).sum()))
        pw("LB", wk, "store-device removals, linked to a population PC", int(((g["label_rule"] == "not the PC: store device") & lk & pop).sum()))
        pw("LB", wk, "physical damage, linked to a population PC", int((g["physical_damage"] & lk & pop).sum()))
    tw = t[t["week"].isin(WEEKS)]
    lkp = tw["link"].isin(P.V6_LINKS) & tw["group"].isin(["in", "retired"])
    sd = tw["label_rule"] == "not the PC: store device"
    ledger("LB1", "labels", loc("src/orion_ew/labels/labels.py", r"HW_ISSUE_TYPES|_best_issue"),
           "device health = the v4 issue-type classes of HW_ISSUE_TYPES from keyword hits in title / description / "
           "category (ties to Network)", f"{int((~tw['dh_v4']).sum()):,} of {len(tw):,} W23-W39 tickets are not device health",
           "v4 label rule (DECISIONS V1 option A)", "tested: hand check (gold protocol, label check)",
           "v4 vs v5 decided by a blind check of changed tickets (runs/2026-10-15_label_check/DECISION.md); the 300-ticket "
           "accuracy check is still open (docs/thesis/hand_check/)")
    ledger("LB2", "labels", loc("src/orion_ew/labels/labels_v5.py", r"\"not the PC: store device\", dev.group"),
           "v4 device-health tickets about chargers, self-checkout, cash recyclers, POS card readers, phones, cameras "
           "or recorders are not device health",
           f"{int(sd.sum()):,} tickets W23-W39 ({sd.sum() / max(tw['dh_v4'].sum(), 1):.1%} of v4 device health); "
           f"{int((sd & lkp).sum()):,} linked to a population PC ({(sd & lkp).sum() / max((tw['dh_v4'] & lkp).sum(), 1):.1%} of its v4 device health)",
           "DECISIONS 2026-10-22 (label check): upper end of the truly-device-health share below 0.25",
           "tested: blind hand check of 30 store-device removals", "kept (runs/2026-10-15_label_check/DECISION.md)")
    pdm = tw["physical_damage"]
    ledger("LB3", "labels", loc("src/orion_ew/labels/labels_v5.py", r"return \"Physical damage\", False"),
           "liquid spill / cracked or broken screen / dropped device: own flag, never device health",
           f"{int(pdm.sum()):,} tickets W23-W39; {int((pdm & lkp).sum()):,} linked to a population PC",
           "DECISIONS 2026-10-15 'Rule choices': damage is not a failure telemetry can foresee",
           "judgement (the rule's precision was hand-checked; leaving its PCs out was not trained with and without)",
           "", "tested in Prompt 11f step 5 (E-phys)")
    ledger("LB4", "labels", loc("scripts/p11c_step1_examples.py", r"is_device_health\"\] == True"),
           "Prompt 11c's W23-W34 examples read the ticket store's is_device_health column, which is the v4 label "
           "(identical to v4 on all 1.7M tickets); W35-W39 (data/examples_v6) use v5",
           f"W23-W34: v4 marks {int((tw['dh_v4'] & lkp & (tw['week'] <= '2026-W34')).sum()):,} linked population tickets as "
           f"device health, v5 {int((tw['dh_v5'] & lkp & (tw['week'] <= '2026-W34')).sum()):,}",
           "none (not recorded: the docstring says 'DH tickets')", "inconsistency, not a decision",
           "", "tested in Prompt 11f step 5 (T-labels)")
    ledger("LB5", "labels", loc("src/orion_ew/labels/labels_v5.py", r"KEEP_RULES = list"),
           "v5 keeps only the store-device removal and the physical-damage flag; every add rule and the routine-request "
           "removal are undone", "-", "DECISIONS 2026-10-22: add rules failed their Wilson lower-end test",
           "tested: blind hand check", "add rules dropped, routine-request removal not applied")
    ledger("LB6", "labels", loc("src/orion_ew/labels/labels_v5.py", r"description\"\)\.str\.slice\(0, 1500\)"),
           "description and close notes cut to 1,500 characters before labelling", "text beyond 1,500 characters",
           "as v4 (ingest)", "judgement (inherited)", "", "affects only the keyword label; not measured")

    # ── links ─────────────────────────────────────────────────────────────────────────────────────────────────────
    for wk, g in tw.groupby("week"):
        for k, n in g["link"].value_counts().items():
            pw("L1", wk, f"tickets, link '{k}'", int(n))
        for k, n in g.loc[g["dh_v5"], "link"].value_counts().items():
            pw("L1", wk, f"device-health tickets (v5), link '{k}'", int(n))
        pw("L1", wk, "device-health tickets (v5), no link under the rule in use (none + caller)", int((g["dh_v5"] & ~g["link"].isin(P.V6_LINKS)).sum()))
    dh = tw[tw["dh_v5"]]
    allr = pd.read_csv(ROOT / "data/incoming/retired_pcs/all_retired_hosts.csv.gz")
    allr["host"] = allr["host"].astype(str).str.lower().str.strip()
    retired_other = set(allr.loc[~allr["host"].isin(set(reg["host"])), "host"])
    fl = pd.read_csv(ROOT / "data/raw/orion/_pulls/2026-10-23/pc_lists/fleet_uniform/fleet_pcs.csv.gz")
    fl_hosts = set(fl["host"].astype(str).str.lower())
    junk = set(__import__("orion_ew.data.ingest", fromlist=["JUNK_SERIALS"]).JUNK_SERIALS)

    def why_none(r):
        ci = str(r["cmdb_ci"]).strip().lower()
        ci = "" if ci in ("", "none", "nan", "<na>") else ci
        sn = str(r["u_serial_number"]).strip().lower()
        sn = "" if sn in ("", "none", "nan", "<na>") else sn
        if not ci:
            return "no CI name; serial junk / empty" if (not sn or sn in junk) else "no CI name; serial not in the fleet"
        h = ci.split(".")[0]
        if h in fl_hosts:
            return "CI name on the fleet list but not in the registry"
        if h in retired_other:
            return "CI name = a retired VM / Mac / other PC (not in the registry)"
        return "CI name not an Orion PC of 27 Jul - 21 Oct nor a retired one (non-PC item or unmonitored)"
    none = dh[~dh["link"].isin(P.V6_LINKS)].copy()          # no link under the rule in use (caller rows are not links)
    none["why"] = [why_none(r) for _, r in none.iterrows()]
    for wk, g in none.groupby("week"):
        for k, n in g["why"].value_counts().items():
            pw("L9", wk, f"unlinked device-health tickets (v5): {k}", int(n))
    cls = none.groupby("why")["u_ci_class_name"].agg(lambda s: s.value_counts().head(5).to_dict())
    res["unlinked_dh_why"] = none["why"].value_counts().to_dict()
    res["unlinked_dh_ci_class_top5"] = cls.to_dict()
    nl = (~dh["link"].isin(P.V6_LINKS)).sum()
    nlinked = (dh["link"].isin(P.V6_LINKS)).sum()
    ledger("L1", "links", loc("scripts/build_fleet_store.py", r"def links\("),
           "ticket -> fleet PC: exact full name, else a short name or serial matching exactly one non-ambiguous PC, "
           "else a PC name in the text matching exactly one PC", f"{int(nl):,} of {len(dh):,} v5 device-health tickets "
           f"W23-W39 ({nl / len(dh):.1%}) link to no PC under the rule in use (the caller links are not used)",
           "DECISIONS 2026-10-14 (link only when exactly one machine matches)", "rule (a wrong PC is worse than none)",
           "text-name precision 50/50 (DECISIONS 2026-10-22)", "reasons per week in step1_drop_per_week.csv (L9)")
    ledger("L2", "links", loc("scripts/build_fleet_store.py", r"if s and s not in junk"),
           "serial numbers in ingest.JUNK_SERIALS (placeholders such as 'to be filled by o.e.m.') never link",
           f"{int(dh['u_serial_number'].str.lower().str.strip().isin(junk).sum()):,} device-health tickets carry a junk serial",
           "placeholders match many machines", "rule", "")
    ledger("L3", "links", loc("scripts/build_fleet_store.py", r"why = \"serial matches several machines\""),
           "a serial shared by several fleet PCs links to none", f"{int((dh['link'] == 'serial matches several machines').sum()):,} "
           f"device-health tickets W23-W39", "exactly-one-machine rule", "rule", "")
    ledger("L4", "links", loc("scripts/build_fleet_store.py", r"why = \"ambiguous machine\""),
           "a CI name whose case variants carry disjoint serials (10 PCs) links to none",
           f"{int((tw['link'] == 'ambiguous machine').sum())} ticket(s)", "exactly-one-machine rule", "rule", "")
    ledger("L5", "links", loc("scripts/build_fleet_store.py", r"str.len\(\) >= 6\) & nm\[\"h\"\].str.contains"),
           "text-name links only for PC names of >= 6 characters with a digit that match exactly one PC",
           f"{int((dh['link'] == 'text name').sum()):,} device-health tickets W23-W39 linked this way "
           f"({(dh['link'] == 'text name').sum() / max(nlinked, 1):.1%} of linked)",
           "DECISIONS 2026-10-22 text-name links (precision 50/50, >= 90% bar)", "tested: precision hand check",
           "50/50 correct on already-linked tickets", "trained with and without in Prompt 11f step 5 (T-text)")
    ncall = int((t["link"] == "caller").sum())
    ledger("L6", "links", loc("src/orion_ew/data/store.py", r"t\[\"link_v5\"\] = num.map\(lk\[\"link_fleet\"\]\)"),
           "store.tickets_v5 (fleet) mapped EVERY link kind of data/fleet/ticket_links.parquet, including the 273,183 "
           "'caller' links Prompt 11d2 wrote, although Prompt 11c dropped the caller link",
           f"{ncall:,} caller links (W23-W39 by the cut-off) would have entered any V5.build run under the fleet",
           "Prompt 11c C0b: caller link dropped (CI includes 0)", "bug, fixed in Prompt 11f",
           "store.FLEET_LINK_KINDS now limits the links to full name / short name / serial / text name",
           "no frozen model or saved example set used them (examples_v6 predate the caller links; 11c built its own)")
    ledger("L7", "links", loc("src/orion_ew/data/store.py", r"tickets on VMs / ambiguous PCs: unlinked"),
           "tickets linked to a PC outside the population are treated as unlinked",
           "see S11 per group", "D10 / population decision", "see S11", "")
    ledger("L8", "links", loc("scripts/p11c_step1_examples.py", r"isin\(\[\"full name\", \"text name\", \"short name\"\]\)"),
           "Prompt 11c's W23-W34 examples use name links only (no serial links); W35-W39 (data/examples_v6) use serial too",
           f"{int(((dh['link'] == 'serial') & dh['group'].isin(['in', 'retired']) & (dh['week'] <= '2026-W34')).sum()):,} "
           "serial-linked population device-health tickets W23-W34",
           "none recorded ('name links' named in the docstring)", "inconsistency, not a decision", "",
           "tested in Prompt 11f step 5 (T-serial)")

    # ── registry groups ───────────────────────────────────────────────────────────────────────────────────────────
    fl_tel = [str(ROOT / f"data/fleet/telemetry/{wk}.parquet") for wk in WEEKS]
    con.register("R", reg[["pc_key", "exclusion"]])
    g = con.execute(f"""SELECT strftime(t.date, '%G-W%V') AS week, coalesce(R.exclusion, '(not in registry)') AS grp,
                         count(*) AS pc_days, count(DISTINCT t.pc_key) AS pcs
                         FROM read_parquet({fl_tel}) t LEFT JOIN R USING (pc_key) WHERE t.date < DATE '2026-09-28'
                         GROUP BY 1, 2 ORDER BY 1, 2""").df()
    for _, r in g.iterrows():
        pw("S11", r["week"], f"PC-days, group '{r['grp']}'", int(r["pc_days"]))
        pw("S11", r["week"], f"PCs with data, group '{r['grp']}'", int(r["pcs"]))
    lt = tw[tw["link"].isin(P.V6_LINKS)]
    for (wk, gr), x in lt.groupby(["week", "group"]):
        pw("S11", wk, f"linked tickets, group '{gr}'", int(len(x)))
        pw("S11", wk, f"linked device-health tickets (v5), group '{gr}'", int(x["dh_v5"].sum()))
    tot = lt.groupby("group").agg(tickets=("number", "size"), dh=("dh_v5", "sum"), dh_pcs=("pc_key", lambda s: s[lt.loc[s.index, "dh_v5"]].nunique()))
    res["linked_by_group_W23_W39"] = tot.reset_index().to_dict("records")
    gpd = g.groupby("grp")["pc_days"].sum()
    for gr, txt, why, tst, rr in [
        ("Mac", "Macs (macOS or Apple): different telemetry, own model planned", "DECISIONS v6 run: no store-PC counterpart",
         "judgement; Mac data checked in 11c C5b (14 of 15 readings)", "joins Prompt 11c2 (separate Mac model)"),
        ("virtual machine", "is_virtual = 'Yes'", "D10 (10 Oct): VMs out (+0.002 then, on the old store population)",
         "tested on the store population only (results/d10_d11_negatives.md)", "retested on the fleet in Prompt 11f step 5 (T-vm)"),
        ("chassis type not among store PCs", "Windows PCs whose chassis type has < 20 store PCs (Detachable, Low Profile "
         "Desktop, Tower, Tablet, docking variants, sensor errors)", "DECISIONS v6 run: the product targets store Windows PCs",
         "judgement", "tested in Prompt 11f step 5 (T-other)"),
        ("not Windows", "operating system not 'windows' (all 113: sensor errors or '[no results]', not another OS)",
         "as above", "judgement", "tested with T-other"),
        ("ambiguous name (case variants with disjoint serials)", "two machines under one name", "exactly-one-machine rule",
         "rule", "10 PCs")]:
        n = int((reg["exclusion"] == gr).sum())
        tr = tot.loc[gr] if gr in tot.index else {"tickets": 0, "dh": 0, "dh_pcs": 0}
        ledger(f"S11 {gr}", "registry / population", loc("scripts/build_fleet_store.py", r"\[\"ambiguous name \(case variants"),
               txt, f"{n:,} PCs, {int(gpd.get(gr, 0)):,} PC-days W23-W39, {int(tr['tickets']):,} linked tickets, "
               f"{int(tr['dh']):,} device-health tickets on {int(tr['dh_pcs']):,} PCs (by 27 Sep)", why, tst, "", rr)
    ch = reg.loc[reg["exclusion"] == "chassis type not among store PCs", "chassis_type"].value_counts().head(12).to_dict()
    res["chassis_rule_out"] = ch
    ledger("S11 chassis rule", "registry / population", loc("scripts/build_fleet_store.py", r"chassis = sorted\(c for c, k in ch.items\(\) if c and k >= 20\)"),
           "chassis types kept = those with >= 20 store PCs (Desktop, Notebook, Convertible, Mini PC, All-in-One, Mini "
           "Tower, Space Saving, Laptop, Lunch Box)", f"{int((reg['exclusion'] == 'chassis type not among store PCs').sum()):,} PCs",
           "none recorded for the 20", "judgement (the 20 was not tested)", "", "the group is tested in step 5 (T-other)")
    ledger("S11 retired", "registry / population", loc("scripts/integrate_11d2.py", r"\"exclusion\": \"retired\""),
           "Windows desktops and laptops active 1 Feb - 26 Jul but not on the fleet list: added (in_population True); "
           "10,786 retired VMs not pulled; 7,823 retired Macs / others pulled by Prompt D but not added to the registry",
           f"{len(retired_other):,} retired non-registry hosts; "
           f"{int(none['why'].str.startswith('CI name = a retired').sum()):,} unlinked device-health tickets W23-W39 name one",
           "DECISIONS D2.3 (unbiased: by readings, not tickets)", "rule", "", "Mac part joins Prompt 11c2")
    amb = reg[(reg["names_for_short_host"] > 1) & reg["in_population"]]
    ledger("S12", "registry", loc("scripts/build_fleet_store.py", r"names_for_short_host"),
           "PCs whose short host name is shared by several full names: the short-host keyed tables (fleet_agg drivers / "
           "apps / system events, users) are not joined for them, and a ticket naming only the short host links to none",
           f"{len(amb):,} population PCs; {int(lt['pc_key'].isin(set(amb['pc_key'])).sum()):,} linked tickets W23-W39 on them",
           "a short-host key cannot tell the machines apart", "rule", "",
           f"{len(amb) / reg['in_population'].sum():.2%} of the population: under the 1% bar")
    ledger("S10", "registry", loc("scripts/build_fleet_store.py", r"def registry\(wks"),
           "the registry is built from device_daily_detail of W31-W39 (+ the retired PCs): PCs with only performance "
           "rows, or first seen after 27 Sep, have no registry row, so they are neither linked nor scored",
           "see step 4 (fleet-list hosts not in the registry)", "DECISIONS v6 run: W31-W39 only (test weeks not read)",
           "judgement (by design for training)", "", "serving consequence in V4")
    ledger("S13", "registry", loc("scripts/build_fleet_store.py", r"arg_max\(chassis_type, load_date\) AS chassis_type"),
           "a PC's group (Mac / VM / chassis) is its latest profile up to 27 Sep (not as of each window)",
           "PCs whose profile changed group within W31-W39 (counted in step 4)", "none recorded", "judgement", "")

    # ── example stage: R0 = Prompt 11c's frame rebuilt ───────────────────────────────────────────────────────────
    f0, x0, st0 = P.build({}, "R0")
    a_old = pd.concat([pd.read_parquet(p, columns=["host", "week", "label_hw"]) for p in sorted((ROOT / "data/examples_11c").glob("*.parquet"))])
    for wk, s in st0["sat"].items():
        for k, v in s.items():
            pw("E-sat", wk, k, v)
        pw("E-sat", wk, "device-health cases in data/examples_11c (before the W34 fix)", int(a_old.loc[a_old["week"] == wk, "label_hw"].sum()))
    for wk, v in st0["dropped_low_coverage_42d"].items():
        pw("E7", wk, "rows dropped: < 7 days in the 42-day span", v)
    sv = st0["v6"]
    for wk, s in sv["sampling"]["weeks"].items():
        pw("E6", wk, "v6 part: device health before sampling", s["device_health"])
        pw("E6", wk, "v6 part: others before sampling", s["others"])
        pw("E6", wk, "v6 part: sampling rate", s["rate"])
    res["R0"] = {"rows": int(len(f0)), "device_health": int(f0["label_hw"].sum()),
                 "per_week": f0.groupby("week").agg(rows=("host", "size"), dh=("label_hw", "sum")).reset_index().to_dict("records"),
                 "v6_part_stats": {k: v for k, v in sv.items() if k != "sampling"}}
    # one example per PC (v6 part): later device-health tickets of the same PC ignored
    pop = P.population((), "in")
    v6t = t[t["pc_key"].isin(pop) & t["link"].isin(P.V6_LINKS) & (t["opened_at"] >= P.V6_TICKETS_FROM)]
    d6 = v6t[v6t["dh_v5"]].sort_values("opened_at")
    later = d6[d6.duplicated("pc_key")]
    later_w = later.drop_duplicates(["pc_key", "week"])
    for wk, x in later_w.groupby("week"):
        pw("E2", wk, "later device-health tickets ignored (one example per PC), distinct PC-weeks", int(len(x)))
    ledger("E2", "examples (v6 design, W35-W39)", loc("src/orion_ew/features/v5_dataset.py", r"first_hw = before\[before\[\"is_hardware\"\]"),
           "one training example per PC: its first device-health ticket by the cut-off; later device-health tickets "
           "of the same PC are not examples",
           f"{len(later_w):,} later device-health PC-weeks (of {d6.drop_duplicates(['pc_key', 'week']).shape[0]:,}) W35-W39",
           "DECISIONS 2026-10-14 (one training week per PC)", "judgement (never trained with and without)", "",
           "tested in step 5 (T-allDH)")
    held = sv.get("clean_to_test_pool", 0)
    ledger("E3", "examples (v6 design)", loc("src/orion_ew/features/v5_dataset.py", r"to_test = \{h for h in clean if _u"),
           "half the PCs with no ticket by the cut-off are held out for the test pool and never used in development",
           f"{held:,} of {sv.get('clean_at_freeze', 0):,} clean PCs", "DECISIONS 2026-10-14 (unseen-PC test)",
           "judgement (share 0.5 by design)", "", "tested in step 5 (T-share: 0.0 and 0.5)")
    ledger("E4", "examples (v6 design)", loc("src/orion_ew/features/v5_dataset.py", r"first_any = first_any\[~first_any"),
           "a PC with only non-device-health tickets is a negative at its first ticket", "-",
           "D11", "tested (results/d10_d11_negatives.md, v4 era)", "AUC vs all +0.000 (D10+D11), kept for the ticket-side contrast", "")
    ledger("E5", "examples (v6 design)", "data/examples_v6 (built 23 Oct); scripts/p11c_step4_*.py read it as-is",
           "the W35-W39 rows were built when the ticket store began on 23 Aug: 'first device-health ticket' ignores "
           "June-August tickets, so a PC already positive in W23-W34 can be a W35-W39 positive again",
           f"{int(d6['pc_key'].isin(set(f0.loc[(f0['part'] == 'sat') & (f0['label_hw'] == 1), 'host'])).sum()):,} W35-W39 "
           "device-health tickets on PCs that are also W23-W34 positives", "none recorded", "inconsistency",
           "", "kept as the reference (it is what 11c used); a repeat failure is a real case")
    # sampling before the coverage filter
    ledger("E6", "examples", loc("src/orion_ew/features/v5_dataset.py", r"rows, st\[\"sampling\"\] = sample_healthy\(rows\)"),
           "50 healthy per case per week (rate = 50 x cases / others), hash 'v6-sample'; in the v6 part the rate is "
           "computed before the coverage filter, so rows later dropped for < 7 days count in the denominator",
           "~74% of W35-W39 others and ~96% of W23-W34 healthy candidates are not sampled",
           "DECISIONS v6 run; 11d S4 / 11d2 D2.7c", "tested: 20:1 to 167:1 within 0.008", "", "")
    # the Saturday hash is not salted by week
    sat = f0[f0["part"] == "sat"]
    hn = sat[sat["label_hw"] == 0]
    ledger("E8", "examples (Saturday design, W23-W34)", loc("scripts/p11c_step1_examples.py", r"_u\(h, \"v6-sample\"\) < rate"),
           "the healthy sample uses the same hash salt every week, so the same ~4% of PCs are the healthy examples "
           "of every week", f"{len(hn):,} healthy rows W23-W34 on only {hn['host'].nunique():,} distinct PCs "
           f"({len(hn) / max(hn['host'].nunique(), 1):.1f} rows per PC)", "none recorded", "judgement (implicit)",
           "", "tested in step 5 (T-salt)")
    ledger("E9", "examples (Saturday design)", loc("scripts/p11c_step1_examples.py", r"start_day = end_day - LOOKBACK_SPAN"),
           "eligibility counts days in [end - 45, end] (46 days) while the served 45-day window is the 43 days "
           "[end - 42, end]", f"{sum(v for k, v in st0['dropped_low_coverage_42d'].items() if k <= '2026-W34'):,} W23-W34 rows "
           "dropped when the inputs are computed on 43 days", "none", "inconsistency (off by 3 days)", "", "")
    # Saturday label windows reaching into a validation week
    leak = {}
    for v in P.VAL_WEEKS:
        mon = pd.Timestamp(pd.Timestamp(f"{v}-1").to_pydatetime()) if False else pd.to_datetime(f"{v}-1", format="%G-W%V-%u")
        s_ = sat[(sat["ref_date"] < mon) & (sat["ref_date"] + pd.Timedelta(days=13) >= mon)]
        pos_after = s_[(s_["label_hw"] == 1) & (pd.to_datetime(s_["ticket_opened"]) >= mon)]
        val_pos = f0[(f0["week"] == v) & (f0["label_hw"] == 1)]
        same = set(pos_after["incident_number"]) & set(val_pos["incident_number"])
        leak[v] = {"saturday_rows_whose_window_reaches_V": int(len(s_)), "their_positives_from_tickets_in_or_after_V": int(len(pos_after)),
                   "same_ticket_is_a_validation_positive": len(same), "validation_positives": int(len(val_pos))}
        for k, n in leak[v].items():
            pw("E10", v, k, n)
    res["saturday_overlap"] = leak
    ledger("E10", "examples / folds", loc("runs/2026-10-24_11c/step3_wide_windows.py", r"tr = idx\[w_arr < vw\]"),
           "Prompt 11c's folds train on every week before the validation week; a Saturday row's 14-day label window can "
           "reach into the validation week (W34's window 22 Aug - 4 Sep covers 31 Aug - 4 Sep of W36)",
           "; ".join(f"{v}: {d['same_ticket_is_a_validation_positive']} validation positives' tickets are training labels"
                     for v, d in leak.items()), "none recorded", "leak check missing",
           "", "tested in step 5 (T-purge: those rows left out of the fold's training)")
    # known problem
    kp = {}
    lk2 = t[t["link"].isin(P.V6_LINKS)][["pc_key", "day"]]
    q = f0[["host", "ref_date", "week", "label_hw"]].assign(asof=f0["ref_date"] - pd.Timedelta(days=P.GAP)).reset_index()
    m = q.merge(lk2, left_on="host", right_on="pc_key")
    hit = m[(m["day"] > m["asof"] - pd.Timedelta(days=14)) & (m["day"] <= m["asof"])]["index"].unique()
    q["known"] = q["index"].isin(hit)
    for wk, x in q.groupby("week"):
        pw("E11", wk, "rows a 14-day known-problem rule would hide", int(x["known"].sum()))
        pw("E11", wk, "device-health rows it would hide", int((x["known"] & (x["label_hw"] == 1)).sum()))
    ledger("E11", "serving / examples", loc("src/orion_ew/features/features.py", r"def recent_ticket_hosts"),
           "a PC with any ticket in the 14 days up to its window end is a known problem: never alerted (not applied "
           "to training rows)", f"{int(q['known'].sum()):,} of {len(q):,} R0 rows; {int((q['known'] & (q['label_hw'] == 1)).sum()):,} "
           f"of {int(q['label_hw'].sum()):,} device-health rows", "V2-V7 one known-problem rule; 11d S8",
           "tested (11d S8: 7 / 14 / 30 days, < 0.2% of the fleet, no material effect)", "kept 14 days", "")
    ledger("E1", "examples", loc("configs/splits.yaml", r"label_cutoff:"),
           "nothing opened, labelled or measured after 27 Sep reaches training or tuning", "W40-W43 (the tests)",
           "DECISIONS 2026-10-14 weekly splits v5", "design (the locked test)", "", "")
    ledger("E12", "examples", loc("src/orion_ew/common/config.py", r"GAP\b"), "3 days between window end and the reference day",
           "the 3 days before each reference day", "11d S3 / 11d2 D2.7a", "tested (1-14 days)", "keep 3", "")
    ledger("E7", "examples", loc("src/orion_ew/features/v5_dataset.py", r"keep = cov >= min_coverage"),
           ">= 7 days of data in the window", f"{sum(st0['dropped_low_coverage_42d'].values()):,} R0 rows",
           "window contests v6 / 11c", "tested (min coverage 3 / 7 / 14 / 21)", "7 kept", "")
    ledger("E13", "examples", "scripts/pull/snow_history.py (cap 1 Jun); scripts/p11c_step1_examples.py WEEKS = range(23, 35)",
           "no example before W23: tickets begin 1 Jun", "W05-W22 telemetry has no labels", "11b: requested caps",
           "design (no tickets)", "", "a ServiceNow pull for Feb-May would add 17 weeks of examples (NEXT_DOWNLOADS)")
    ledger("F3", "model selection", loc("configs/splits.yaml", r"Random Forest: \{clf__class_weight: balanced, clf__max_depth: 10"),
           "the window contests (v6 and 11c step 3) run Random Forest with max_depth 10; the served v6 forest has no "
           "depth limit", "-", "configs/splits.yaml window block", "inconsistency (contest vs served setting)", "",
           "11c's 'Extra Trees beats Random Forest at long windows' compares a depth-10 forest with unlimited trees")

    # ── serving ───────────────────────────────────────────────────────────────────────────────────────────────────
    ledger("V1", "serving", loc("scripts/v5_production.py", r"hosts = sorted\(set\(store.index\) & ST.usable_pcs_v5"),
           "the daily list scores population PCs (registry in_population) with >= 7 days of data", "Macs, VMs, other "
           "chassis, PCs not in the registry", "population decision", "see S11", "", "")
    ledger("V3", "serving", loc("configs/serving.yaml", r"ALERT_CAPACITY|LIST_CADENCE"),
           "weekly list of 50 on Mondays (10 High, 40 Elevated), 14-day horizon", "PCs ranked below 50",
           "DECISIONS v6 final: list design", "tested (v6 list design, few hits: indicative)", "", "")
    ledger("V4", "serving", loc("scripts/build_fleet_store.py", r"--weeks\", default=\"2026-W31..2026-W39\""),
           "PCs first seen after 27 Sep are not in the registry, so the served list never scores them until the "
           "registry is rebuilt", "see step 4", "none recorded", "gap (not a decision)", "",
           "the registry should be rebuilt with the serving weeks before each list")
    con.close()

    pd.DataFrame(LEDGER).to_csv(RUN / "step1_drop_ledger.csv", index=False)
    pd.DataFrame(PW).to_csv(RUN / "step1_drop_per_week.csv", index=False)
    res["ledger_rows"] = len(LEDGER)
    P.save("step1_drops", res)
    P.add_rows([P.row("11f step 1 drop ledger (rerun 2)", f"{r['id']}", r["measure"], r["week"], "count", r["value"], "measured",
                      "runs/2026-10-24_11f/step1_drop_per_week.csv", pop="uniform fleet W23-W39") for r in PW])
    tm.done({"ledger_rows": len(LEDGER), "per_week_rows": len(PW)})


if __name__ == "__main__":
    main()
