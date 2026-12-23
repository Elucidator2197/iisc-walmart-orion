"""ALLPC_EDA_V1, part 3b: where an issue rule misfires or misses on a PC type, and the proposed changes with counts before and after.

The rules file docs/eda/issues/scripts/issue_rules.py is NOT changed. The proposed versions are written here as functions over the same inputs (category, subcategory, CI class, lower-case
title). Evidence: (1) for each device issue and PC type, the non-device rules its tickets also fit (a title that another rule explains), (2) device words per PC type and whether any device
rule catches them, (3) per proposed change the tickets removed from / added to the issue, per PC type and block. Ticket text is read inside the script only; only counts are written.
Writes reports/allpc_eda_v1/p3b_*.csv, configs/issue_rules_proposal.yaml and the scratch table results/allpc_eda_v1/_tmp/p_cand.parquet (the candidate issue flags for parts 4 and 5).

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p3b_proposal.py
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
import yaml

import common as C
import p3_issues as P3

_rx = None


def load():
    F = pd.read_parquet(C.TMP / "p_flags.parquet")
    need = set(F["number"])
    parts = []
    for f in sorted(glob.glob(str(C.TICKETS / "2026-W*.parquet"))):
        x = pd.read_parquet(f, columns=["number", "short_description"])
        parts.append(x[x["number"].isin(need)])
    F = F.merge(pd.concat(parts), on="number", how="left")
    F["t"] = F["short_description"].fillna("").astype(str).str.lower()
    return F.drop(columns=["short_description"])


def main() -> None:
    global _rx
    C.guard("start p3b")
    mod = P3.load_rules()
    _rx = mod._rx
    F = load()
    cat = F["category"].fillna("").astype(str)
    sub = F["subcategory"].fillna("").astype(str)
    t = F["t"]
    has = lambda *w: t.str.contains(_rx(*w), regex=True)
    rc = [c for c in F.columns if c.startswith("r::")]
    rule_names = [c[3:] for c in rc]
    fam = {r[0]: r[1] for r in mod.build(cat, sub, F["u_ci_class_name"].fillna("").astype(str), t)}
    OLD = {n: F["r::" + n].to_numpy() for n in rule_names}
    ptype = F["ptype"].to_numpy()
    block = F["block"].to_numpy()
    groups = {"ALL PCs": np.isin(ptype, C.WORK), **{p: ptype == p for p in C.WORK + C.OTHER_TYPES}}
    show_groups = ["ALL PCs"] + C.WORK + ["retired"]

    # ------------------------------------------------------------------------------------------ (1) co-fit of device issues with non-device rules
    nd = [n for n in rule_names if n not in C.DEVICE15]
    rows = []
    for g in ["ALL PCs"] + C.WORK:
        gm = groups[g]
        for d in C.DEVICE15:
            md = OLD[d] & gm
            n = int(md.sum())
            if n < 30:
                continue
            for o in nd:
                k = int((md & OLD[o]).sum())
                if k >= 25 and k / n >= 0.08:
                    rows.append({"ptype": g, "device_issue": d, "issue_tickets": n, "also_fits_rule": o, "also_fits_family": fam[o], "tickets_in_both": k, "share_of_issue_tickets": round(k / n, 4)})
    C.write_csv(pd.DataFrame(rows).sort_values(["device_issue", "ptype", "share_of_issue_tickets"], ascending=[True, True, False]), "p3b_cofit_device_vs_nondevice.csv")

    # ------------------------------------------------------------------------------------------ (2) device words per PC type and whether a device rule catches them
    d15 = np.any([OLD[n] for n in C.DEVICE15], axis=0)
    other_hw = [n for n in rule_names if fam[n] == "Hardware" and n not in C.DEVICE15]
    anyhw = np.any([OLD[n] for n in C.DEVICE15 + other_hw], axis=0)
    terms = [("not responding", ["not responding"]), ("unresponsive", ["unresponsive"]), ("power on / won't turn on", ["power on", "powering on", "won.t turn on", "not turn", "will not turn on"]),
             ("black / blank screen", ["black screen", "blank screen"]), ("display", ["display"]), ("screen", ["screen"]), ("keyboard", ["keyboard", "teclado"]),
             ("trackpad / touchpad / touch id", ["trackpad", "track pad", "touchpad", "touch pad", "touch id", "touchid"]), ("charging / charger", ["charging", "charger"]), ("adaptor / adapter", ["adaptor", "adapter"]),
             ("battery", ["battery", "bateria"]), ("overheating / fan / hot", ["overheat", "fan!", "hot!"]), ("camera / webcam", ["camera", "webcam"]), ("speaker / audio / sound", ["speaker", "audio", "sound"]),
             ("bluetooth", ["bluetooth"]), ("usb", ["usb"]), ("dock / hdmi", ["dock!", "hdmi"]), ("broken / cracked / damage", ["broken", "cracked", "damage"]), ("spill / liquid", ["spill", "liquid"]),
             ("restart / reboot", ["restart", "reboot"]), ("freezing / hanging", ["freez", "froze", "hang"]), ("slow", ["slow"]), ("blue screen / crash", ["blue screen", "bsod", "crash"]),
             ("kernel panic", ["kernel panic"]), ("stuck", ["stuck"]), ("reimage / rebuild", ["reimage", "re-image", "rebuild"]), ("macOS / operating system", ["macos", "operating system"]),
             ("update / upgrade", ["update!", "updates!", "upgrade"]), ("replacement", ["replacement", "replace!"]), ("Wi-Fi", ["wifi", "wi-fi", "wireless"]), ("disk / storage", ["disk", "storage", "space!"])]
    rows = []
    for lab, ws in terms:
        h = has(*ws).to_numpy()
        for g in ["ALL PCs"] + C.WORK:
            m = h & groups[g]
            rows.append({"term": lab, "ptype": g, "tickets_with_term": int(m.sum()), "fit_one_of_the_15": int((m & d15).sum()), "fit_one_of_the_8": int((m & np.any([OLD[n] for n in C.TARGETS], axis=0)).sum()),
                         "fit_no_device_rule_at_all": int((m & ~anyhw).sum()), "fit_only_other_hardware_rule": int((m & ~d15 & anyhw).sum())})
    C.write_csv(pd.DataFrame(rows), "p3b_device_terms_by_type.csv")

    # ------------------------------------------------------------------------------------------ (3) the proposed changes
    vpn = has("vpn!", "anyconnect").to_numpy()
    hangup = has("hang up", "hangs up", "hung up", "hanging up", "hangup").to_numpy()
    freeze_other = has("freez", "froze", "not responding").to_numpy()
    cloud = has("onedrive", "one drive", "sharepoint", "shared drive", "network drive", "file share", "mailbox", "sitio").to_numpy() | has("nas!").to_numpy()
    disk_hw = ((sub == "Capacity") & cat.isin(["Hardware", "End user equipment"])).to_numpy()
    power_prod = has("power bi", "power apps", "power automate", "power platform", "power query", "power user", "power point", "power pivot", "power shell", "power virtual").to_numpy()
    boot_other = has("boot", "power on", "powering on", "not turning on", "won.t start", "power supply").to_numpy()
    nonhw_screen = has("screen share", "screen sharing", "share screen", "screenshot", "screen shot", "display name", "display protocol", "login screen", "sign-in screen", "sign in screen", "log in screen",
                       "lock screen", "splash screen", "welcome screen").to_numpy()
    mon_word = has("monitor!", "monitors!").to_numpy()
    wl_periph = has("wireless (mouse|keyboard|headset|printer|scanner|dock|display|adapter|charger|handheld|phone|device)").to_numpy()
    wifi_word = has("wifi", "wi-fi").to_numpy()
    appnet = has("vpn!", "internet", "network", "wifi", "wi-fi", "website", "browser", "chrome", "outlook", "email", "teams!", "zoom!", "webex", "onedrive", "sharepoint", "download", "upload", "citrix", "login",
                 "log in", "printer", "print").to_numpy()
    slow_hw = ((sub == "Performance") & cat.isin(["Hardware", "Application", "End user equipment"])).to_numpy()

    NEW = {}
    NEW["Network connectivity"] = OLD["Network connectivity"] & ~vpn
    NEW["Freezing / hanging"] = OLD["Freezing / hanging"] & ~(hangup & ~freeze_other)
    NEW["Disk space / storage"] = OLD["Disk space / storage"] & ~(cloud & ~disk_hw)
    NEW["Boot / power"] = OLD["Boot / power"] & ~(power_prod & ~boot_other)
    NEW["Monitor / display / screen"] = OLD["Monitor / display / screen"] & ~(nonhw_screen & ~mon_word)
    NEW["Wi-Fi"] = OLD["Wi-Fi"] & ~(wl_periph & ~wifi_word)
    NEW["Battery / charger"] = OLD["Battery / charger"] | has("charging", "adaptor", "power adapter", "ac adapter").to_numpy()
    NEW["Keyboard / mouse / dock"] = OLD["Keyboard / mouse / dock"] | has("trackpad", "touchpad", "touch pad", "touch id", "touchid").to_numpy()
    NEW["Slow / unresponsive"] = OLD["Slow / unresponsive"] & ~(appnet & ~slow_hw)
    refresh_tmpl = has("hardware standards", "hardware replacement", "whole unit", "hardware issue validation", "peripherals validation").to_numpy()
    fault_word = has("not powering", "not power", "powering on", "won.t turn on", "not working", "broken", "cracked", "damage", "liquid", "spill", "failed", "failure", "dead", "no power", "not turning on").to_numpy()
    NEW["Component failure"] = OLD["Component failure"] & ~(refresh_tmpl & ~fault_word)

    CH = [
        ("C1", "Network connectivity", "exclude", "the title names VPN or AnyConnect (VPN is its own issue)", "has('vpn!','anyconnect') removes the ticket from Network connectivity",
         "'connectivity' in a VPN title fires the network rule: VPN titles are {rm_Mac} of the {bf_Mac:,} Mac tickets and {rm_Windows} of the {bf_Windows:,} Windows tickets of the issue"),
        ("C2", "Freezing / hanging", "exclude", "the title only says hang up / hung up (a phone call), with no freezing, froze or not responding word", "title has 'hang up', 'hangs up', 'hung up', 'hanging up' or 'hangup' and none of freez / froze / not responding",
         "'hang' fires on telephone 'hang up' titles: {rm_VM} of the {bf_VM} VM tickets of the issue, {rm_Mac} of {bf_Mac} on Macs, {rm_Windows} of {bf_Windows:,} on Windows (nearly all fit the desk-phone rule too)"),
        ("C3", "Disk space / storage", "exclude", "the title names OneDrive, SharePoint, a shared or network drive, a file share, a mailbox or NAS (cloud or shared storage, not the PC's disk), unless the subcategory is Capacity under Hardware / End user equipment",
         "title has onedrive / one drive / sharepoint / shared drive / network drive / file share / mailbox / sitio / NAS, and not (subcategory Capacity and category Hardware or End user equipment)",
         "'storage' fires on cloud and shared-storage titles: {rm_Windows} of the {bf_Windows:,} Windows tickets of the issue, {rm_Mac} of {bf_Mac} on Macs, {rm_VM} of {bf_VM} on VMs"),
        ("C4", "Boot / power", "exclude", "the title is about a Microsoft Power product (Power BI, Power Apps, Power Automate, Power Platform, Power Query, Power User, PowerPoint written as two words, Power Shell) and has no boot / power-on word",
         "title has 'power bi' / 'power apps' / 'power automate' / 'power platform' / 'power query' / 'power user' / 'power point' / 'power pivot' / 'power shell' / 'power virtual', and none of boot / power on / powering on / not turning on / won't start / power supply",
         "the whole word 'power' fires on Power products: {rm_VM} of the {bf_VM} VM tickets of the issue, {rm_Windows} of {bf_Windows} on Windows, {rm_Mac} of {bf_Mac} on Macs"),
        ("C5", "Monitor / display / screen", "exclude", "the title only names a screen that is not hardware (screen share, screenshot, display name, display protocol, login / sign-in / lock / splash / welcome screen) and not a monitor",
         "title has one of those phrases and not the whole word monitor / monitors",
         "'display' and 'screen' fire on session and software titles (display protocol of the virtual desktop, screen share, screenshot, display name, login screen): {rm_VM} of the {bf_VM} VM tickets of the issue, {rm_Windows} of {bf_Windows:,} on Windows, {rm_Mac} of {bf_Mac} on Macs"),
        ("C6", "Wi-Fi", "exclude", "the title says 'wireless' with a peripheral (mouse, keyboard, headset, printer, scanner, dock, display, adapter, charger, handheld, phone, device) and no wifi / wi-fi word",
         "title has 'wireless <peripheral>' and neither 'wifi' nor 'wi-fi'", "'wireless' fires on wireless peripherals: {rm_Windows} of {bf_Windows} Windows and {rm_Mac} of {bf_Mac} Mac tickets of the issue"),
        ("C7", "Battery / charger", "add", "the title has charging, adaptor, power adapter or ac adapter", "add title words charging, adaptor, power adapter, ac adapter to the rule",
         "charging-cable and charger-adaptor tickets fit no device rule today (Hardware category): {ad_Mac} Mac and {ad_Windows} Windows tickets would be added"),
        ("C8", "Keyboard / mouse / dock", "add", "the title has trackpad, touchpad, touch pad or touch id", "add title words trackpad, touchpad, touch pad, touch id to the rule",
         "trackpad titles fit no hardware rule today (the rule has keyboard, mouse, dock, teclado only): {ad_Mac} Mac and {ad_Windows} Windows tickets would be added"),
        ("C10", "Component failure", "exclude", "the title is the hardware-refresh request template (hardware standards, hardware replacement, whole unit, validation) with no fault word (not powering, not working, broken, cracked, damage, liquid, failed, dead)",
         "title has 'hardware standards' / 'hardware replacement' / 'whole unit' / 'hardware issue validation' / 'peripherals validation' and none of not powering / powering on / won't turn on / not working / broken / cracked / damage / liquid / spill / failed / failure / dead / no power",
         "category Hardware, subcategory Component Failure carries the refresh template: {rm_Windows} of the {bf_Windows:,} Windows, {rm_Mac} of the {bf_Mac:,} Mac and {rm_VM} of the {bf_VM} VM tickets of the issue; they are requests, not part failures"),
        ("C9", "Slow / unresponsive", "exclude (optional)", "the title also names a network or application service (VPN, internet, network, Wi-Fi, website, browser, Outlook, email, Teams, Zoom, Webex, OneDrive, SharePoint, download, upload, Citrix, login, printer, print), unless the subcategory is Performance",
         "title has any of those words and not (subcategory Performance under Hardware / Application / End user equipment)",
         "slowness of a service, not of the PC (step 21f found Mac 'slow' titles that are not a fault; this is the only title-only test for it, so it is marked optional): removes {rm_Mac} of {bf_Mac} Mac, {rm_Windows} of {bf_Windows:,} Windows and {rm_VM} of {bf_VM} VM tickets of the issue"),
    ]
    CH = sorted(CH, key=lambda x: int(x[0][1:]))
    rows, ych = [], []
    for cid, issue, kind, plain, code, why in CH:
        old, new = OLD[issue], NEW[issue]
        for g in show_groups:
            gm = groups[g]
            for b in C.BLOCKS + ["whole period"]:
                bm = (block == b) if b in C.BLOCKS else np.ones(len(F), bool)
                m = gm & bm
                rows.append({"change": cid, "issue": issue, "ptype": g, "block": b, "tickets_before": int((old & m).sum()), "tickets_after": int((new & m).sum()), "removed": int((old & ~new & m).sum()),
                             "added": int((~old & new & m).sum())})
        ych.append((cid, issue, kind, plain, code, why))
    CHG = pd.DataFrame(rows)
    C.write_csv(CHG, "p3b_proposed_changes_before_after.csv")

    # effect on the classes (device 15 / no issue) of all changes together, per PC type
    new15 = np.any([NEW.get(n, OLD[n]) for n in C.DEVICE15], axis=0)
    anyr_old = np.any([OLD[n] for n in rule_names], axis=0)
    anyr_new = np.any([NEW.get(n, OLD[n]) for n in rule_names], axis=0)
    eff = []
    for g in show_groups:
        gm = groups[g]
        for b in C.BLOCKS + ["whole period"]:
            bm = (block == b) if b in C.BLOCKS else np.ones(len(F), bool)
            m = gm & bm
            eff.append({"ptype": g, "block": b, "P_tickets": int(m.sum()), "device15_before": int((d15 & m).sum()), "device15_after": int((new15 & m).sum()), "no_issue_before": int((~anyr_old & m).sum()),
                        "no_issue_after": int((~anyr_new & m).sum()), "device_or_other_hardware_before": int((anyhw & m).sum())})
    C.write_csv(pd.DataFrame(eff), "p3b_proposed_changes_effect_on_classes.csv")

    # ------------------------------------------------------------------------------------------ the candidate issues (parts 4 and 5)
    cand_cols, meta = {}, []
    hw_generic = (cat == "Hardware").to_numpy() & ~d15 & ~np.any([OLD[n] for n in other_hw], axis=0)
    hw_generic_nonmac_sw = hw_generic
    cur = list(C.DEVICE15) + [n for n in other_hw if OLD[n].sum() >= C.MIN_N]
    for n in cur:
        origin = "predicted (8)" if n in C.TARGETS else "left out (7)" if n in C.EXCLUDED else "other hardware-family rule"
        cand_cols[n] = OLD[n]
        meta.append({"candidate": n, "version": "current rules", "origin": origin, "base_issue": n})
    for cid, issue, kind, *_ in CH:
        nm = f"{issue} (proposed {cid})"
        cand_cols[nm] = NEW[issue]
        meta.append({"candidate": nm, "version": f"proposed {cid}", "origin": "proposed change", "base_issue": issue})
    cand_cols["Hardware category, no fault word in the title (new)"] = hw_generic_nonmac_sw
    meta.append({"candidate": "Hardware category, no fault word in the title (new)", "version": "new", "origin": "new candidate", "base_issue": ""})
    # split and merge variants of the current issues (evaluated beside them in parts 4-6; they never replace an issue in the proposed set by themselves)
    app_named = has("outlook", "excel", "word!", "teams!", "chrome", "edge!", "browser", "app!", "apps!", "application", "software", "powerpoint", "zoom!", "connexus", "ulearn", "sap!", "citrix", "onedrive",
                    "office", "program", "launch", "webex", "sharepoint").to_numpy()
    crash_word = has("crash").to_numpy()
    sys_word = has("blue screen", "bsod", "restart", "reboot").to_numpy()
    crash_app = OLD["Crash / blue screen / restart"] & crash_word & app_named & ~sys_word
    variants = {"Crash: application crash only (split of Crash / blue screen / restart)": crash_app,
                "Crash: system crash, blue screen or restart (split of Crash / blue screen / restart)": OLD["Crash / blue screen / restart"] & ~crash_app,
                "Slow or freezing (merge of Slow / unresponsive and Freezing / hanging)": OLD["Slow / unresponsive"] | OLD["Freezing / hanging"],
                "Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue)": OLD["Slow / unresponsive"] | OLD["Freezing / hanging"] | OLD["Windows OS issue"]}
    base_of = {"Crash: application crash only (split of Crash / blue screen / restart)": "Crash / blue screen / restart", "Crash: system crash, blue screen or restart (split of Crash / blue screen / restart)": "Crash / blue screen / restart",
               "Slow or freezing (merge of Slow / unresponsive and Freezing / hanging)": "Slow / unresponsive", "Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue)": "Slow / unresponsive"}
    for k, v in variants.items():
        cand_cols[k] = v
        meta.append({"candidate": k, "version": "variant", "origin": "split or merge variant", "base_issue": base_of[k]})
    out = F[["number", "pc", "ptype", "block", "wk", "opened", "resolved", "h", "category", "subcategory"]].copy()
    for k, v in cand_cols.items():
        out["c::" + k] = v
    out.to_parquet(C.TMP / "p_cand.parquet", index=False)
    C.write_csv(pd.DataFrame(meta), "p3b_candidates.csv")
    C.log(f"candidates: {len(cand_cols)} ({len(cur)} current-rule, {len(CH)} proposed versions, 1 new)")

    # ------------------------------------------------------------------------------------------ the YAML proposal
    prop = {"contest": "allpc_eda_v1", "status": "PROPOSAL ONLY. Not applied: docs/eda/issues/scripts/issue_rules.py and configs/contests/*.yaml are unchanged. The owner decides.",
            "written": "2026-11-01", "evidence": "docs/build_log/ALLPC_EDA_V1.md section 3 and reports/allpc_eda_v1/p3b_*.csv", "population": "P (131,689 tickets, every registry group); counts below are for ALL PCs = Windows + Mac + VM, then per type",
            "changes": []}
    for cid, issue, kind, plain, code, why in ych:
        d = CHG[(CHG["change"] == cid) & (CHG["block"] == "whole period")].set_index("ptype")
        fm = {f"{k}_{g}": int(d.loc[g, col]) for g in ["Mac", "Windows", "VM", "ALL PCs"] for k, col in (("rm", "removed"), ("bf", "tickets_before"), ("ad", "added"))}
        fm.update({f"{k}_ALL": int(d.loc["ALL PCs", col]) for k, col in (("rm", "removed"), ("bf", "tickets_before"), ("ad", "added"))})
        why = why.format_map(fm)
        db = CHG[(CHG["change"] == cid) & (CHG["ptype"] == "ALL PCs") & (CHG["block"].isin(C.BLOCKS))].set_index("block")
        prop["changes"].append({
            "id": cid, "issue": issue, "kind": kind, "rule_change": plain, "as_code": code, "why": why,
            "tickets_whole_period": {g: {"before": int(d.loc[g, "tickets_before"]), "after": int(d.loc[g, "tickets_after"]), "removed": int(d.loc[g, "removed"]), "added": int(d.loc[g, "added"])} for g in show_groups},
            "tickets_all_pcs_by_block": {b: {"before": int(db.loc[b, "tickets_before"]), "after": int(db.loc[b, "tickets_after"])} for b in C.BLOCKS}})
    e = pd.DataFrame(eff)
    ew = e[e["block"] == "whole period"].set_index("ptype")
    prop["all_changes_together_whole_period"] = {g: {"device15_before": int(ew.loc[g, "device15_before"]), "device15_after": int(ew.loc[g, "device15_after"]), "no_issue_before": int(ew.loc[g, "no_issue_before"]),
                                                      "no_issue_after": int(ew.loc[g, "no_issue_after"])} for g in show_groups}
    prop["not_proposed"] = [
        "Mac 'not responding' is not a missed word: it already fires Freezing / hanging (237 of the 360 Mac tickets of the issue); 'power on' and 'powering on' fire Boot / power; 'display' and 'screen' fire Monitor / display / screen.",
        "Application crashes (a named application with 'crash': 34% of Windows, 35% of Mac, 29% of VM Crash tickets) are kept: Orion has application-crash readings.",
        "'PC offline' fits Windows only (2,678 of 2,685 tickets; 2 on Macs): the rule is a Windows template, not a rule that misfires.",
        "The tickets titled 'drivers disabled on laptop (Wi-Fi, Bluetooth, USB)' (about 350) fit Driver reinstall and Wi-Fi together and the access rule 'Account locked / disabled'; the access rule misfires on them, the device issues are right.",
        "Short-name links: a different layer (tickets to PCs), see section 2: P without the 1,141 Mac tickets linked by the short-name rule is reported as a sensitivity row.",
    ]
    (C.ROOT / "configs" / "issue_rules_proposal.yaml").write_text(yaml.safe_dump(prop, sort_keys=False, allow_unicode=True, width=200))
    C.log("proposal written")
    C.log(f"free disk {C.free_text()}")


if __name__ == "__main__":
    main()
