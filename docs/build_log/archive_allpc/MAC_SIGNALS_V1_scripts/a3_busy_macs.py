"""A3: busy PCs. The Mac PC with 20 validation tickets and every other PC with many 8-issue tickets: repeat callers or wrong links? (counts only; no PC, caller, host or serial value is written)

A PC is shown as 'Mac PC 1, 2, ...' in order of its tickets; callers are only counted (distinct values, share of the most frequent one). Evidence per PC, from the ticket store fields:
- how the ticket was tied to the PC (link rule: serial, full name, short name, name in the text);
- whether the ticket's own CI field names the linked PC, another host, or nothing;
- whether the ticket's serial field matches the linked PC;
- how many different callers and how concentrated;
- ticket kind: contact type Alert, category Monitoring, CI class that is not a computer.
Verdict rules (written in the output): wrong link when at least half of the PC's tickets are alerts / Monitoring / non-computer CI classes, or when the CI field names another host on at least half of the
tickets that have one and the callers are many (4 or more, none above 40%); repeat caller when at most 2 callers or one caller above 60%; otherwise mixed.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/a3_busy_macs.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

BLOCKS = ["train", "validation", "train+validation"]
PLATS = ["Mac", "Windows"]
COMPUTER_CI = ["Computer", "Laptop", "Hardware", "Business Application", "Software"]
LINKS = ["serial", "full name", "short name", "text name"]


def sh(a, b):
    return float(a) / float(b) if b else np.nan


def sel(df: pd.DataFrame, plat: str, block: str) -> pd.DataFrame:
    d = df[df["cls"] == plat]
    return d if block == "train+validation" else d[d["block"] == block]


def per_pc_row(d: pd.DataFrame, label: str, plat: str) -> dict:
    n = len(d)
    callers = d.loc[d["caller_h"] != 0, "caller_h"]
    top = int(callers.value_counts().iloc[0]) if len(callers) else 0
    h = d["hours"].dropna()
    ci = d[d["ci_state"].isin(["CI names the linked PC", "CI names another host"])]
    rec = {"pc_label": label, "platform": plat, "tickets": n, "tickets_train": int((d["block"] == "train").sum()), "tickets_validation": int((d["block"] == "validation").sum()),
           "weeks_with_tickets": int(d["wk"].nunique()), "max_tickets_in_one_week": int(d.groupby("wk").size().max()),
           "distinct_callers": int(callers.nunique()), "tickets_without_caller": int((d["caller_h"] == 0).sum()), "top_caller_tickets": top, "top_caller_share": sh(top, n)}
    for i, s in enumerate(C.SHORT):
        rec[f"issue_{s}"] = int((d["prim"] == i).sum())
    for lk in LINKS:
        rec[f"link_{lk.replace(' ', '_')}"] = int((d["link_fleet"] == lk).sum())
    rec["ci_names_linked_pc"] = int((d["ci_state"] == "CI names the linked PC").sum())
    rec["ci_names_another_host"] = int((d["ci_state"] == "CI names another host").sum())
    rec["ci_not_named"] = int((d["ci_state"] == "no CI named").sum())
    rec["serial_matches_linked_pc"] = int((d["serial_state"] == "serial matches the linked PC").sum())
    rec["serial_names_another_device"] = int((d["serial_state"] == "serial names another device").sum())
    rec["serial_not_named"] = int((d["serial_state"] == "no serial named").sum())
    rec["contact_alert"] = int((d["contact_type"] == "Alert").sum())
    rec["contact_self_service"] = int((d["contact_type"] == "Self-service").sum())
    rec["contact_phone"] = int((d["contact_type"] == "Phone").sum())
    rec["contact_walk_in"] = int((d["contact_type"] == "Walk-in").sum())
    rec["category_monitoring"] = int((d["category"] == "Monitoring").sum())
    rec["category_hardware"] = int((d["category"] == "Hardware").sum())
    rec["category_application"] = int((d["category"] == "Application").sum())
    rec["category_access"] = int((d["category"] == "Access").sum())
    rec["ci_class_not_a_computer"] = int((~d["u_ci_class_name"].isin(COMPUTER_CI) & d["u_ci_class_name"].notna()).sum())
    alertish = ((d["contact_type"] == "Alert") | (d["category"] == "Monitoring") | (~d["u_ci_class_name"].isin(COMPUTER_CI) & d["u_ci_class_name"].notna())).sum()
    rec["alert_or_monitoring_or_non_computer_ci"] = int(alertish)
    rec["share_alert_or_monitoring_or_non_computer_ci"] = sh(alertish, n)
    rec["median_hours"] = float(h.median()) if len(h) else np.nan
    rec["share_closed_within_1h_of_resolved"] = sh((h <= 1).sum(), len(h))
    rec["share_with_frame_row"] = sh(d["has_row"].sum(), n)
    lab = d[d["class_known"] | d["ft_known"]]
    rec["share_not_a_device_fault_of_labelled"] = sh(lab["nondev"].sum(), len(lab))
    other_host_share = sh(rec["ci_names_another_host"], rec["ci_names_another_host"] + rec["ci_names_linked_pc"])
    rec["share_ci_names_another_host_of_tickets_with_ci"] = other_host_share
    if rec["share_alert_or_monitoring_or_non_computer_ci"] >= 0.5 or (rec["distinct_callers"] >= 4 and rec["top_caller_share"] < 0.4 and pd.notna(other_host_share) and other_host_share >= 0.5):
        v = "wrong link"
    elif rec["distinct_callers"] <= 2 or rec["top_caller_share"] >= 0.6:
        v = "repeat caller"
    else:
        v = "mixed (several callers, ticket kind is device-like)"
    rec["verdict"] = v
    return rec


def main() -> None:
    C.guard("a3 start")
    T = pd.read_parquet(C.TMP / "tickets8.parquet")
    T = T[T["cls"].isin(PLATS)].copy()

    # ---------------------------------------------------------------- 1. tickets per PC, and PC-weeks with 5 or more tickets
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            n = d.groupby("pc").size()
            pw = d.groupby(["pc", "wk"]).size()
            big = pw[pw >= 5]
            rec = {"block": b, "platform": p, "pcs_with_a_ticket": len(n), "tickets": len(d), "tickets_per_pc": sh(len(d), len(n)), "max_tickets_on_one_pc": int(n.max()),
                   "pcs_with_1_ticket": int((n == 1).sum()), "pcs_with_2": int((n == 2).sum()), "pcs_with_3_or_4": int(n.between(3, 4).sum()), "pcs_with_5_to_9": int(n.between(5, 9).sum()),
                   "pcs_with_10_to_19": int(n.between(10, 19).sum()), "pcs_with_20_or_more": int((n >= 20).sum()), "pcs_with_5_or_more": int((n >= 5).sum()),
                   "tickets_on_pcs_with_5_or_more": int(n[n >= 5].sum()), "share_of_tickets_on_pcs_with_5_or_more": sh(n[n >= 5].sum(), len(d)),
                   "pc_weeks_with_5_or_more_tickets": len(big), "pcs_with_a_week_of_5_or_more": int(big.reset_index()["pc"].nunique()) if len(big) else 0,
                   "tickets_in_those_pc_weeks": int(big.sum()), "max_tickets_on_one_pc_in_one_week": int(pw.max())}
            rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a3_tickets_per_pc.csv")

    # ---------------------------------------------------------------- 2. the busy PCs, one row each (Macs with 5 or more tickets in the period or in a week; the busiest Windows PCs for comparison)
    rows = []
    for p, thr in (("Mac", 5), ("Windows", 5)):
        d = T[T["cls"] == p]
        n = d.groupby("pc").size().sort_values(ascending=False)
        wkmax = d.groupby(["pc", "wk"]).size().groupby("pc").max()
        pcs = [x for x in n.index if n[x] >= thr or wkmax[x] >= 5]
        for k, pc in enumerate(pcs, 1):
            rows.append(per_pc_row(d[d["pc"] == pc], f"{p} PC {k}", p))
    busy = pd.DataFrame(rows)
    C.write_csv(busy, "a3_busy_pcs.csv")

    # ---------------------------------------------------------------- 3. what the busiest Mac PC does to the Mac numbers: tickets, issues, and what the Mac tables look like without it
    mac = T[T["cls"] == "Mac"]
    top_pc = mac[mac["block"] == "validation"].groupby("pc").size().sort_values(ascending=False).index[0]
    rows = []
    for b in BLOCKS:
        d = sel(T, "Mac", b)
        x = d[d["pc"] == top_pc]
        rest = d[d["pc"] != top_pc]
        for lab, dd in (("all Mac tickets", d), ("the busiest Mac PC", x), ("all Mac tickets without it", rest)):
            h = dd["hours"].dropna()
            rec = {"block": b, "set": lab, "tickets": len(dd), "share_of_mac_tickets": sh(len(dd), len(d)), "median_hours": float(h.median()) if len(h) else np.nan, "share_closed_within_1h_of_resolved": sh((h <= 1).sum(), len(h))}
            for i, s in enumerate(C.SHORT):
                rec[f"issue_{s}"] = int((dd["prim"] == i).sum())
            rec["share_of_boot_power_tickets"] = sh((dd["prim"] == 3).sum(), (d["prim"] == 3).sum())
            rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a3_busiest_mac_effect.csv")

    # ---------------------------------------------------------------- 4. link rules by platform: how the tickets of all PCs were tied (Macs against Windows)
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            for lk in LINKS:
                k = int((d["link_fleet"] == lk).sum())
                rec = {"block": b, "platform": p, "link_rule": lk, "tickets": k, "share_of_platform_tickets": sh(k, len(d))}
                dd = d[d["link_fleet"] == lk]
                rec["share_ci_names_another_host"] = sh((dd["ci_state"] == "CI names another host").sum(), len(dd))
                rec["share_serial_names_another_device"] = sh((dd["serial_state"] == "serial names another device").sum(), len(dd))
                rec["share_contact_alert"] = sh((dd["contact_type"] == "Alert").sum(), len(dd))
                rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a3_link_rules.csv")

    # same table without the busiest Mac PC
    rows = []
    d0 = T[T["cls"] == "Mac"]
    d0 = d0[d0["pc"] != top_pc]
    for lk in LINKS:
        k = int((d0["link_fleet"] == lk).sum())
        rows.append({"set": "Mac tickets without the busiest Mac PC", "link_rule": lk, "tickets": k, "share_of_tickets": sh(k, len(d0))})
    C.write_csv(pd.DataFrame(rows), "a3_link_rules_without_busiest.csv")

    # ---------------------------------------------------------------- 5. does the ticket's own text-side evidence contradict the link? (all tickets, Mac against Windows; the PCs of the busy-PC table are shown apart)
    busy_macs = set()
    d = T[T["cls"] == "Mac"]
    n = d.groupby("pc").size()
    wkmax = d.groupby(["pc", "wk"]).size().groupby("pc").max()
    busy_macs = {x for x in n.index if n[x] >= 5 or wkmax[x] >= 5}
    rows = []
    for b in BLOCKS:
        for lab, plat, excl in (("Mac", "Mac", False), ("Mac without the busy Mac PCs", "Mac", True), ("Windows", "Windows", False)):
            d = sel(T, plat, b)
            if excl:
                d = d[~d["pc"].isin(busy_macs)]
            non_comp = (~d["u_ci_class_name"].isin(COMPUTER_CI)) & d["u_ci_class_name"].notna()
            ser = d["serial_state"] == "serial names another device"
            cih = d["ci_state"] == "CI names another host"
            anyc = ser | cih | non_comp
            rec = {"block": b, "set": lab, "tickets": len(d), "link_serial": int((d["link_fleet"] == "serial").sum()), "link_full_name": int((d["link_fleet"] == "full name").sum()),
                   "link_short_name": int((d["link_fleet"] == "short name").sum()), "link_text_name": int((d["link_fleet"] == "text name").sum()),
                   "serial_names_another_device": int(ser.sum()), "ci_names_another_host": int(cih.sum()), "ci_class_not_a_computer": int(non_comp.sum()),
                   "any_of_the_three": int(anyc.sum()), "share_any_of_the_three": sh(anyc.sum(), len(d)),
                   "share_serial_names_another_device": sh(ser.sum(), len(d)), "share_ci_names_another_host": sh(cih.sum(), len(d)), "share_ci_class_not_a_computer": sh(non_comp.sum(), len(d))}
            rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a3_link_evidence.csv")

    # the Mac tickets of the 'text name' and 'short name' rules: what their own fields say
    rows = []
    for lk in ("short name", "text name", "serial", "full name"):
        d = T[(T["cls"] == "Mac") & (T["link_fleet"] == lk)]
        non_comp = (~d["u_ci_class_name"].isin(COMPUTER_CI)) & d["u_ci_class_name"].notna()
        rows.append({"platform": "Mac", "link_rule": lk, "tickets": len(d), "pcs": int(d["pc"].nunique()), "ci_class_not_a_computer": int(non_comp.sum()), "serial_names_another_device": int((d["serial_state"] == "serial names another device").sum()),
                     "ci_names_another_host": int((d["ci_state"] == "CI names another host").sum()), "contact_alert": int((d["contact_type"] == "Alert").sum()), "category_monitoring": int((d["category"] == "Monitoring").sum()),
                     "on_the_busy_mac_pcs": int(d["pc"].isin(busy_macs).sum())})
    C.write_csv(pd.DataFrame(rows), "a3_mac_link_rules_evidence.csv")

    # what the Mac (and Windows) ticket mix looks like when tickets whose link is doubtful are taken out
    rows = []
    for plat in PLATS:
        for b in BLOCKS:
            d0 = sel(T, plat, b)
            non_comp0 = (~d0["u_ci_class_name"].isin(COMPUTER_CI)) & d0["u_ci_class_name"].notna()
            contra0 = (d0["serial_state"] == "serial names another device") | (d0["ci_state"] == "CI names another host") | non_comp0
            sets = [("all tickets", d0)]
            if plat == "Mac":
                sets.append(("without the busy Mac PCs", d0[~d0["pc"].isin(busy_macs)]))
                sets.append(("without tickets linked by short name", d0[d0["link_fleet"] != "short name"]))
            sets.append(("without tickets whose own serial, CI host or CI class disagrees with the link", d0[~contra0]))
            for lab, dd in sets:
                h = dd["hours"].dropna()
                rec = {"platform": plat, "block": b, "set": lab, "tickets": len(dd), "median_hours": float(h.median()) if len(h) else np.nan, "share_closed_within_1h_of_resolved": sh((h <= 1).sum(), len(h)),
                       "share_with_frame_row": sh(dd["has_row"].sum(), len(dd))}
                for i, s in enumerate(C.SHORT):
                    rec[f"share_{s}"] = sh((dd["prim"] == i).sum(), len(dd))
                rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a3_issue_mix_after_removing_doubtful_links.csv")
    C.log(f"a3 done; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
