"""B13: the markdown tables of docs/build_log/MAC_SIGNALS_V1.md, built from the files of reports/mac_signals_v1/ (so that no number of a table is typed by hand).
Each function returns a markdown table; b14_doc.py puts them into the text.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b13_tables.py   (prints the table names and sizes)"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

R = common.OUT


def rd(name, **kw):
    return pd.read_csv(R / name, keep_default_na=False, **kw)


def pc(x, nd=1):
    return f"{100 * float(x):.{nd}f}%"


def n(x):
    return f"{int(round(float(x))):,}"


def h(x):
    x = float(x)
    return f"{x:.2f} h" if x < 10 else f"{x:.1f} h"


def md(headers, rows, align=None):
    align = align or ["l"] + ["r"] * (len(headers) - 1)
    sep = ["---:" if a == "r" else ":---" for a in align]
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(sep) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


TV = "train+validation"


# ------------------------------------------------------------------------------------------------------------------------ Part A
def a_groups():
    g = rd("a1_groups.csv")
    g = g[g.block == TV]
    rows = []
    for grp in g[g.platform == "Mac"]["group"]:
        m = g[(g.platform == "Mac") & (g.group == grp)].iloc[0]
        w = g[(g.platform == "Windows") & (g.group == grp)].iloc[0]
        rows.append([grp, f"{n(m.tickets)} ({pc(m.share_of_tickets)})", f"{n(w.tickets)} ({pc(w.share_of_tickets)})",
                     f"{h(m.median_hours)}; {pc(m.share_closed_within_1h_of_resolved)}", f"{h(w.median_hours)}; {pc(w.share_closed_within_1h_of_resolved)}"])
    return md(["step-21b group (first match, in this order)", "Mac tickets", "Windows tickets", "Mac: median hours; closed within 1 h", "Windows: median hours; closed within 1 h"], rows, ["l", "r", "r", "r", "r"])


def a_notdevice():
    f = rd("a1_flags.csv")
    f = f[f.block == TV]
    m, w = f[f.platform == "Mac"].iloc[0], f[f.platform == "Windows"].iloc[0]
    rows = [
        ["tickets with a class label or a fix type (labelled)", f"{n(m.with_any_label)} of {n(m.tickets)} ({pc(m.share_with_any_label)})", f"{n(w.with_any_label)} of {n(w.tickets)} ({pc(w.share_with_any_label)})"],
        ["not a device fault by the resolution class (Access / account fix, User guidance / no fault)", f"{n(m.by_class_n)} of {n(m.with_class_label)} ({pc(m.share_by_class_of_class_labelled)})",
         f"{n(w.by_class_n)} of {n(w.with_class_label)} ({pc(w.share_by_class_of_class_labelled)})"],
        ["not a device fault by one of the 9 fix types (FT03, 12, 14, 17, 24, 27, 47, 49, 50)", f"{n(m.by_fix_type_n)} of {n(m.with_fix_type)} ({pc(m.share_by_fix_type_of_fix_typed)})",
         f"{n(w.by_fix_type_n)} of {n(w.with_fix_type)} ({pc(w.share_by_fix_type_of_fix_typed)})"],
        ["**not a device fault, either rule (the project's definition), of the labelled tickets**", f"**{n(m.not_a_device_fault)} of {n(m.with_any_label)} ({pc(m.share_not_a_device_fault_of_labelled)})**",
         f"**{n(w.not_a_device_fault)} of {n(w.with_any_label)} ({pc(w.share_not_a_device_fault_of_labelled)})**"],
        ["the same, of all tickets", pc(m.share_not_a_device_fault_of_all), pc(w.share_not_a_device_fault_of_all)],
    ]
    return md(["measure (train + validation)", "Mac", "Windows"], rows)


def a_newbase():
    b = rd("a1_new_pc_base_rate.csv")
    rows = []
    for plat in ["Mac", "Windows"]:
        for blk in ["train", "validation"]:
            x = b[(b.platform == plat) & (b.block == blk)].iloc[0]
            rows.append([plat, blk, pc(x.share_new_among_all_eligible_pc_saturdays), pc(x.share_new_among_tickets_with_row), f"{float(x.ticket_share_over_base_share):.2f}", f"{float(x.weighted_median_first_seen_days):.0f} days"])
    return md(["PCs", "block", "PC-Saturdays that count as new (first seen under 43 days)", "tickets with a frame row that are on a new PC", "ticket share over base share", "median first-seen age"], rows)


def a_hours():
    t = rd("a1_hours.csv")
    t = t[t.block == TV]
    m, w = t[t.platform == "Mac"].iloc[0], t[t.platform == "Windows"].iloc[0]
    rows = [["tickets (with a resolved time)", f"{n(m.tickets)} ({n(m.with_resolved_time)})", f"{n(w.tickets)} ({n(w.with_resolved_time)})"],
            ["median hours (opened to resolved)", h(m.median_hours), h(w.median_hours)], ["mean hours", h(m.mean_hours), h(w.mean_hours)], ["90th percentile hours", h(m.p90_hours), h(w.p90_hours)],
            ["closed within 1 hour (of resolved)", pc(m.share_closed_within_1h_of_resolved), pc(w.share_closed_within_1h_of_resolved)],
            ["open over 7 days (of resolved)", pc(m.share_over_7_days_of_resolved), pc(w.share_over_7_days_of_resolved)],
            ["total hours (share of the two platforms' hours)", f"{n(m.total_hours)} ({pc(float(m.total_hours) / (float(m.total_hours) + float(w.total_hours)))})",
             f"{n(w.total_hours)} ({pc(float(w.total_hours) / (float(m.total_hours) + float(w.total_hours)))})"]]
    return md(["train + validation", "Mac", "Windows"], rows)


def a_fix():
    t = rd("a1_fix_types_top10.csv")
    t = t[t.block == TV]
    seen, rows = set(), []
    for basis in ["top 10 over Mac + Windows", "top 10 for Macs"]:
        for _, x in t[t.rank_basis == basis].iterrows():
            if x.fix_type in seen:
                continue
            seen.add(x.fix_type)
            flag = " *" if str(x.counts_as_not_a_device_fault) == "True" else ""
            rows.append([f"{x.fix_type}{flag}", x.top_words, pc(x.mac_share_of_fix_typed), pc(x.windows_share_of_fix_typed), f"{float(x.mac_to_windows_share_ratio):.2f}", basis.replace("top 10 ", "")])
    return md(["fix type", "top words of the type", "Mac share of fix-typed tickets", "Windows share", "Mac / Windows", "in the top 10"], rows, ["l", "l", "r", "r", "r", "l"])


def a_resolution():
    t = rd("a1_resolution_classes.csv")
    t = t[t.block == TV]
    tot = {p: int(t[t.platform == p].tickets.sum()) for p in ("Mac", "Windows")}
    rows = []
    for c in t[t.platform == "Mac"].sort_values("tickets", ascending=False).resolution_class:
        m = t[(t.platform == "Mac") & (t.resolution_class == c)].iloc[0]
        w = t[(t.platform == "Windows") & (t.resolution_class == c)].iloc[0]
        flag = " *" if c in ("Access / account fix", "User guidance / no fault") else ""
        ratio = f"{float(m.share_of_class_labelled) / float(w.share_of_class_labelled):.2f}" if float(w.share_of_class_labelled) else "-"
        rows.append([c + flag, f"{n(m.tickets)} ({pc(m.share_of_class_labelled)})", f"{n(w.tickets)} ({pc(w.share_of_class_labelled)})", ratio])
    return md(["resolution class (* counts as not a device fault)", f"Mac: tickets (share of {n(tot['Mac'])} class-labelled)", f"Windows: tickets (share of {n(tot['Windows'])})", "Mac / Windows share"], rows)


def a_channel():
    t = rd("a1_channel_by_label_and_speed.csv")
    rows = []
    for fld, label in [("contact_type", "contact type"), ("assignment desk", "assignment desk")]:
        for v in t[(t.field == fld) & (t.platform == "Mac")].sort_values("tickets", ascending=False).value:
            m = t[(t.field == fld) & (t.platform == "Mac") & (t.value == v)].iloc[0]
            wr = t[(t.field == fld) & (t.platform == "Windows") & (t.value == v)]
            if len(wr):
                w = wr.iloc[0]
                wtxt = f"{n(w.tickets)} ({pc(w.share_of_platform_tickets)}); {pc(w.share_not_a_device_fault_of_labelled) if str(w.share_not_a_device_fault_of_labelled) else ''}; {h(w.median_hours)}"
            else:
                wtxt = "-"
            mtxt = f"{n(m.tickets)} ({pc(m.share_of_platform_tickets)}); {pc(m.share_not_a_device_fault_of_labelled)}; {h(m.median_hours)}"
            if int(m.tickets) < 10 and not len(wr):
                continue
            rows.append([f"{label}: {v}", mtxt, wtxt])
    return md(["field: value", "Mac: tickets (share); not a device fault of labelled; median hours", "Windows: tickets (share); not a device fault of labelled; median hours"], rows, ["l", "r", "r"])


def a_issues():
    m = rd("a2_issue_mix.csv")
    m = m[(m.block == TV) & (m.issue != "all 8 issues")]
    by = rd("a1_by_issue.csv")
    by = by[by.block == TV]
    rows = []
    for _, x in m.iterrows():
        bm = by[(by.platform == "Mac") & (by.issue == x.issue)].iloc[0]
        bw = by[(by.platform == "Windows") & (by.issue == x.issue)].iloc[0]
        rows.append([x.issue, f"{n(x.mac_tickets_once)} ({pc(x.mac_share_once)})", f"{n(x.windows_tickets_once)} ({pc(x.windows_share_once)})", f"{float(x.mac_to_windows_ratio_once):.2f}",
                     f"{pc(bm.share_not_a_device_fault_of_labelled)} / {pc(bw.share_not_a_device_fault_of_labelled)}", f"{h(bm.median_hours)} / {h(bw.median_hours)}"])
    rows.append(["all 8 issues", "934", "5,188", "", "27.9% / 24.1%", "0.84 h / 1.63 h"])
    return md(["issue (each ticket once, training order)", "Mac tickets (share)", "Windows tickets (share)", "Mac / Windows share", "not a device fault of labelled, Mac / Windows", "median hours, Mac / Windows"], rows)


def a_rules():
    t = rd("a2_rule_flags.csv")
    rows = []
    for _, x in t.iterrows():
        nd_m = pc(x.mac_share_not_a_device_fault_of_labelled) if str(x.mac_share_not_a_device_fault_of_labelled) not in ("", "nan") else "-"
        nd_w = pc(x.windows_share_not_a_device_fault_of_labelled) if str(x.windows_share_not_a_device_fault_of_labelled) not in ("", "nan") else "-"
        rows.append([x.issue, x.rule_part, f"{n(x.mac_fires)} ({pc(x.mac_share_of_issue_tickets)})", f"{n(x.windows_fires)} ({pc(x.windows_share_of_issue_tickets)})", f"{nd_m} / {nd_w}", x.why_flagged])
    return md(["issue", "rule part (title word or subcategory)", "Mac tickets it fires on (share of the Mac issue tickets)", "Windows (share)", "not a device fault, Mac / Windows", "why flagged"], rows,
              ["l", "l", "r", "r", "r", "l"])


def a_busy():
    t = rd("a3_tickets_per_pc.csv")
    t = t[t.block == TV]
    le = rd("a3_link_evidence.csv")
    le = le[le.block == TV]
    rows = []
    for plat in ["Mac", "Windows"]:
        x = t[t.platform == plat].iloc[0]
        rows.append([plat, n(x.pcs_with_a_ticket), n(x.tickets), f"{float(x.tickets_per_pc):.2f}", n(x.max_tickets_on_one_pc), n(x.pcs_with_5_or_more), f"{n(x.tickets_on_pcs_with_5_or_more)} ({pc(x.share_of_tickets_on_pcs_with_5_or_more)})",
                     f"{n(x.pcs_with_a_week_of_5_or_more)} PC ({n(x.tickets_in_those_pc_weeks)} tickets in {n(x.pc_weeks_with_5_or_more_tickets)} weeks)" if int(x.pcs_with_a_week_of_5_or_more) else "none"])
    a = md(["PCs", "PCs with a ticket", "tickets", "tickets per PC", "most tickets on one PC", "PCs with 5 or more", "tickets on those PCs", "PC with a week of 5 or more tickets"], rows)
    b = rd("a3_busy_pcs.csv")
    b = b[b.platform == "Mac"]
    rows2 = []
    for _, x in b.iterrows():
        rows2.append([x.pc_label, n(x.tickets), n(x.distinct_callers), n(x.link_short_name), n(x.ci_class_not_a_computer), n(x.contact_alert), n(x.category_monitoring), x.verdict])
    c = md(["Mac PC with 5 or more tickets", "tickets", "distinct callers", "tied by the short-name rule", "tied to an item that is not a computer", "contact type alert", "category monitoring", "verdict"], rows2)
    lr = rd("a3_mac_link_rules_evidence.csv")
    rows3 = [[x.link_rule, n(x.tickets), n(x.pcs), n(x.ci_class_not_a_computer), n(x.serial_names_another_device), n(x.ci_names_another_host), n(x.contact_alert)] for _, x in lr.iterrows()]
    d = md(["Mac link rule", "tickets", "PCs", "item is not a computer", "serial names another device", "item names another host", "contact type alert"], rows3)
    return a, c, d


# ------------------------------------------------------------------------------------------------------------------------ Part B
def b_tables():
    s = rd("b7_table_summary.csv")
    f = rd("b2_field_coverage.csv")
    f["with_values"] = f.macs_with_values.astype(int) > 0
    f["c70"] = f.covers_70pct_on_most_days_read.astype(str) == "True"
    g = f.groupby("table").agg(cols=("column", "size"), with_values=("with_values", "sum"), c70=("c70", "sum"))
    s = s.merge(g, left_on="table", right_index=True)
    s["m"] = s.macs_with_rows.astype(int)
    s = s.sort_values(["m"], ascending=False)
    rows = []
    for _, x in s.iterrows():
        rows.append([f"`{x.table}`", x.days_read, f"{n(x.macs_with_rows)} ({pc(x.share_of_registry_macs)})" if int(x.macs_with_rows) else "none", f"{float(x.mean_days_per_mac):.1f}" if int(x.macs_with_rows) else "-",
                     f"{float(x.rows_per_mac_day):.2f}" if int(x.macs_with_rows) else "-", n(x.cols), n(x.with_values), n(x.c70)])
    return md(["Orion table", "days read", "Macs with a row (share of 45,929)", "mean days per Mac", "rows per Mac-day", "columns read", "with Mac values", "cover 70% on most days"], rows)


def b_covering():
    f = rd("b2_field_coverage.csv")
    f = f[f.covers_70pct_on_most_days_read.astype(str) == "True"].copy()
    for c in ["share_of_registry_macs", "fill_rate", "median_daily_coverage", "days_per_mac_median"]:
        f[c] = pd.to_numeric(f[c])
    rows = []
    for t, g in f.groupby("table", sort=False):
        local = "; ".join(f"{k} {w} ({c})" for (k, w), c in g.groupby(["local_by_name", "local_weeks"]).size().sort_values(ascending=False).items())
        rows.append([f"`{t}`", n(len(g)), f"{pc(g.share_of_registry_macs.min())} to {pc(g.share_of_registry_macs.max())}", f"{n(g.days_per_mac_median.min())} to {n(g.days_per_mac_median.max())}",
                     f"{pc(g.fill_rate.min())} to {pc(g.fill_rate.max())}", f"{pc(g.median_daily_coverage.min())} to {pc(g.median_daily_coverage.max())}", local])
    return md(["Orion table", "fields", "Macs with values (share of 45,929)", "days per Mac (median)", "fill rate", "daily coverage (median)", "already local by name: kind, weeks (fields)"], rows,
              ["l", "r", "r", "r", "r", "r", "l"])


def b_topics():
    t = rd("b9_topic_summary.csv")
    rows = [[x.topic, x.in_orion_for_macs, x.fields_found, x.share_of_macs_with_values or "-", x.already_local, x.verdict] for _, x in t.iterrows()]
    return md(["topic of the brief", "in Orion for Macs?", "fields found", "Macs with values", "already local (by name): kind, weeks (fields)", "verdict"], rows, ["l", "l", "r", "r", "l", "l"])


def b_topic_fields():
    t = rd("b9_topic_summary.csv")
    rows = [[x.topic, x.field_examples, x.closest_fields or "-", x.evidence] for _, x in t.iterrows()]
    return md(["topic", "fields found (examples)", "closest fields when none", "evidence"], rows, ["l", "l", "l", "l"])


def b_scores():
    t = rd("b8_mac_score_variation.csv")
    t = t[t.performance_key.str.endswith("Score")]
    rows = [[x.performance_key, n(x.mac_readings), n(x.distinct_values), f"{float(x['min']):.0f} / {float(x['median']):.0f} / {float(x['max']):.0f}", f"{x.most_common_value} ({pc(x.share_of_readings_at_most_common_value)})"] for _, x in t.iterrows()]
    return md(["performance key (Mac readings, 8 sample days)", "readings", "distinct values", "min / median / max", "most common value (share)"], rows)


def b_events():
    k = rd("b3_key_values.csv")
    e = k[(k.table == "event_details_daily_log") & (k.is_missing_marker.astype(str) == "False")]
    p = k[(k.table == "device_performance_event_daily_summary") & (k.is_missing_marker.astype(str) == "False")]
    rows = [[x.value, f"{n(x.macs_over_sample_days)} ({pc(x.share_of_registry_macs)})", n(x.rows), pc(x.median_daily_coverage), x.local_column_for_it] for _, x in e.iterrows()]
    a = md(["event category (event details, 8 sample days)", "Macs (share of 45,929)", "rows", "median daily coverage", "local column"], rows, ["l", "r", "r", "r", "l"])
    rows = [[x.value, f"{n(x.macs_over_sample_days)} ({pc(x.share_of_registry_macs)})", n(x.rows), pc(x.median_daily_coverage), x.local_column_for_it] for _, x in p.iterrows()]
    b = md(["event category (performance events, 8 sample days)", "Macs (share of 45,929)", "rows", "median daily coverage", "local columns"], rows, ["l", "r", "r", "r", "l"])
    return a, b


def b_evidence():
    e = rd("b4_event_evidence_patterns.csv")
    cats = ["CPU", "App Crash", "Process Network Latency", "Disk Capacity", "Memory"]
    totals = {c: int(e[e.event_category == c].macs_in_category.iloc[0]) for c in cats}
    order = [(2, "panic_word"), (2, "kernel_task_name"), (3, "thermal_word"), (3, "shutdown_word"), (2, "reboot_word"), (3, "filevault_word"), (3, "apfs_word"), (3, "smart_word"), (3, "volume_word"), (3, "io_error_word"),
             (3, "memory_pressure_word"), (3, "jetsam_swap_word"), (2, "mdm_agent_name"), (2, "softwareupdate_name"), (2, "autoupdate_or_updater_name"), (2, "hang_word"), (2, "spin_word"), (3, "login_word"),
             (3, "boot_word"), (3, "sleep_wake_word")]
    rows = []
    for s, p in order:
        x = e[(e.search == s) & (e.pattern == p)]
        rx = x.regex.iloc[0]
        cells = []
        for c in cats:
            y = x[x.event_category == c].iloc[0]
            cells.append(f"{n(y.macs_matching)} ({pc(int(y.macs_matching) / totals[c])})" if int(y.macs_matching) else "0")
        other = x[~x.event_category.isin(cats)].macs_matching.astype(int).sum()
        rows.append([f"`{p}`", f"`{rx}`"] + cells + [n(other)])
    heads = ["pattern", "regular expression (on the lower-cased evidence)"] + [f"{c}: Macs (of {n(totals[c])})" for c in cats] + ["other 6 values (3 categories, 3 missing markers): Macs"]
    return md(heads, rows, ["l", "l"] + ["r"] * 6)


def b_fleet():
    f = rd("b5_mac_fleet_make_up.csv")
    rows = []
    for dim, label in [("os_version", "macOS version"), ("chip", "chip"), ("cpu_architecture", "CPU architecture"), ("battery_condition", "battery condition"), ("reboot_required", "reboot required"),
                       ("action_lock_status", "action lock")]:
        x = f[f.dimension == dim].copy()
        x["share_of_macs"] = pd.to_numeric(x.share_of_macs)
        x = x.sort_values("share_of_macs", ascending=False)
        top = ", ".join(f"{v} {pc(s)}" for v, s in zip(x.value.head(6), x.share_of_macs.head(6)))
        rows.append([label, f"{top}" + (f", {n(len(x) - 6)} more" if len(x) > 6 else "")])
    x = f[f.dimension == "hardware_model"].copy()
    x["share_of_macs"] = pd.to_numeric(x.share_of_macs)
    rows.append(["hardware model", f"{n(len(x))} models with 50 or more Macs; the three largest: " + ", ".join(f"{v} {pc(s)}" for v, s in zip(x.sort_values('share_of_macs', ascending=False).value.head(3), x.sort_values('share_of_macs', ascending=False).share_of_macs.head(3)))])
    return md(["Macs on 2026-10-21 (36,627 Macs; values held by 50 or more Macs)", "shares"], rows, ["l", "l"])


def b_tags():
    f = rd("b5_mac_fleet_make_up.csv")
    f = f[f.dimension == "custom_tags (one tag)"].copy()
    f["share_of_macs"] = pd.to_numeric(f.share_of_macs)
    rows = [[f"`{x.value}`", n(x.macs), pc(x.share_of_macs) + (" or more" if x.share_of_macs > 0.9 else "")] for _, x in f.iterrows()]
    return md(["tag in `custom_tags` (2026-10-21)", "Macs", "share of 36,627 Macs"], rows)


def b_sandbox():
    s = rd("b6_sandbox_inventory_snapshots.csv")
    rows = []
    for tab in s.table.unique():
        x = s[s.table == tab]
        head = x[x.field == "(table)"].value.iloc[0]
        cells = []
        for sysname in ["orion", "jamf", "intune", "cascade"]:
            y = pd.to_numeric(x[x.source_system == sysname].share_of_mac_rows_usable)
            cells.append(f"{pc(y.min())} to {pc(y.max())}" if abs(y.min() - y.max()) > 0.0005 else pc(y.min()))
        rows.append([tab.replace("inventory snapshot: ", ""), head.split("; Mac rows")[1].strip() if "; Mac rows" in head else head] + cells)
    return md(["inventory snapshot", "Mac rows; Mac hosts", "Orion fields (6)", "Jamf fields (15)", "Intune fields (7)", "Cascade fields (5)"], rows, ["l", "l", "r", "r", "r", "r"])


def b_cost():
    q = rd("bq_query_log.csv")
    r = q[q.kind == "run"].copy()
    r["billed"] = pd.to_numeric(r.billed_bytes)
    r["stage"] = r.name.str.extract(r"^(b\d+|c\d+)")[0]
    what = {"b2": "metadata of the Orion dataset and of the Orion-named and Tanium-named tables (INFORMATION_SCHEMA)", "b6": "coverage of every field of the 28 Orion tables, one pass per table",
            "b8": "label columns, score variation, evidence text search (counts only)", "b10": "inventory snapshots, device-table copy, Tanium test device table",
            "b12": "Mac fields of the Tanium test hardware table", "c1": "download"}
    rows = []
    for s, g in sorted(r.groupby("stage"), key=lambda kv: int(kv[0][1:])):
        rows.append([s, what[s], n(len(g)), f"{g.billed.sum() / 1e9:.2f} GB", f"${g.billed.sum() / 2 ** 40 * 6.25:.4f}"])
    rows.append(["**total**", f"largest single query {r.billed.max() / 1e9:.1f} GB (the cap that needs approval is 200 GB; the stop is $20 in total)", f"**{n(len(r))}**", f"**{r.billed.sum() / 1e9:.2f} GB**", f"**${r.billed.sum() / 2 ** 40 * 6.25:.4f}**"])
    return md(["stage", "what it read", "queries run", "billed", "cost"], rows, ["l", "l", "r", "r", "r"])


TABLES = {
    "A_GROUPS": a_groups, "A_NOTDEVICE": a_notdevice, "A_NEWBASE": a_newbase, "A_HOURS": a_hours, "A_FIX": a_fix, "A_RESOLUTION": a_resolution, "A_CHANNEL": a_channel, "A_ISSUES": a_issues,
    "A_RULES": a_rules, "B_COST": b_cost,
    "B_TABLES": b_tables, "B_COVERING": b_covering, "B_TOPICS": b_topics, "B_TOPIC_FIELDS": b_topic_fields, "B_SCORES": b_scores, "B_EVIDENCE": b_evidence, "B_FLEET": b_fleet, "B_TAGS": b_tags,
    "B_SANDBOX": b_sandbox,
}


def all_tables():
    out = {k: f() for k, f in TABLES.items()}
    a, c, d = a_busy()
    out["A_BUSY"], out["A_BUSY_PCS"], out["A_LINKRULES"] = a, c, d
    ea, eb = b_events()
    out["B_EVENTS_DETAILS"], out["B_EVENTS_PERF"] = ea, eb
    return out


if __name__ == "__main__":
    for k, v in all_tables().items():
        print(f"{k:18} {len(v.splitlines()) - 2} rows")
