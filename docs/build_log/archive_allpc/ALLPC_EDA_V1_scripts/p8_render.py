"""ALLPC_EDA_V1, part 8: builds docs/build_log/ALLPC_EDA_V1.md and reports/allpc_eda_v1/README.md from the CSV files of parts 1-7 (no table value is typed by hand; the old Windows-only / earlier
figures beside the new ones are read from the earlier documents' CSV files or quoted with their source).

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p8_render.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
import yaml

import common as C

R = C.OUT
TY = ["ALL PCs", "Windows", "Mac", "VM"]
OTH = ["retired", "other", "no profile"]
N = lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{int(round(v)):,}"
P1 = lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{100 * v:.1f}%"
F1 = lambda v, d=1: "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:,.{d}f}"


def rd(name, **kw):
    return pd.read_csv(R / name, **kw)


def md(df: pd.DataFrame) -> str:
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |")
    return "\n".join(out)


def wide(df, index, col, val, fmt, order=None, index_name=None):
    p = df.pivot_table(index=index, columns=col, values=val, aggfunc="first")
    cols = [c for c in (order or list(p.columns)) if c in p.columns]
    p = p[cols]
    out = pd.DataFrame({c: p[c].map(fmt) for c in cols})
    out.insert(0, index_name or (index if isinstance(index, str) else "/".join(index)), p.index)
    return out


def yamlf(path):
    return yaml.safe_load((C.ROOT / path).read_text())


def main() -> None:
    L = []
    add = L.append

    # ============================================================================================ data
    grp = rd("p1_registry_groups.csv")
    rdays = rd("p1_reading_days_by_type.csv")
    elig = rd("p1_eligible_pcs_per_saturday.csv")
    cov = rd("p1_tables_coverage.csv")
    fill = rd("p1_tables_fill.csv")
    win = rd("p1_tables_windows.csv")
    rpd = rd("p1_tables_rows_per_day.csv")
    idx = rd("p1_tables_index.csv")
    f_p2 = rd("p2_funnel_by_type_and_block.csv")
    f_grp = rd("p2_funnel_by_registry_group.csv")
    lk = rd("p2_link_rules_by_type.csv")
    lp = rd("p2_link_rule_pairs_by_type.csv")
    conc = rd("p2_concentration_in_P.csv")
    p2chk = rd("p2_checks.csv")
    cls = rd("p3a_ticket_classes_by_type.csv")
    rules = rd("p3a_rules_by_type.csv")
    catw = rd("p3a_categories_no_issue_and_device.csv").rename(columns={"category | subcategory": "cat_sub"})
    words = rd("p3a_words_no_issue_and_device.csv")
    cof = rd("p3b_cofit_device_vs_nondevice.csv")
    terms = rd("p3b_device_terms_by_type.csv")
    chg = rd("p3b_proposed_changes_before_after.csv")
    eff = rd("p3b_proposed_changes_effect_on_classes.csv")
    cands = rd("p3b_candidates.csv", keep_default_na=False)
    h4 = rd("p4_candidates_hours.csv")
    once = rd("p4_once_15_current_and_proposed.csv")
    p4chk = rd("p4_checks.csv")
    cases = rd("p5_cases_by_block.csv")
    auc = rd("p5_auc_one_input.csv")
    T6 = rd("p6_candidates_all_types.csv")
    S6 = rd("p6_set_coverage.csv")
    ov6 = rd("p6_overlap_between_issues.csv")
    bt6 = rd("p6_issue_by_type.csv")
    inp_g = rd("p7_inputs_by_group_and_type.csv")
    inp_f = rd("p7_inputs_by_family_and_type.csv")
    inp_x = rd("p7_inputs_across_types.csv")
    inp_r = rd("p7_dropped_inputs_by_reason.csv")
    inp_d = rd("p7_inputs_detail.csv")
    pres = rd("p7_presence_apps_summary.csv")
    regf = rd("p7_registry_fields.csv")
    prop_rules = yamlf("configs/issue_rules_proposal.yaml")
    prop_set = yamlf("configs/issues_allpc_proposal.yaml")

    n_all = int(grp.loc[grp["ptype"].isin(C.WORK), "pcs"].sum())
    reg_total = int(grp["pcs"].sum())
    wq = int(grp.loc[grp["ptype"] == "Windows", "pcs"].sum())

    add("# ALLPC_EDA_V1: the analysis from the beginning, for all PCs\n")
    add("Written for the project owner. Contest name `allpc_eda_v1` (a check: no model, so nothing is registered in the run registry). Local files only, off VPN, no BigQuery, no new pull, no git, no tests, no gate, no `make audit`. "
        "Test weeks W37-W41 and live weeks W42-W43: **tickets are counted only**; no reading is read after 6 Sep (end of W36) and nothing is scored there. No PC name, serial, user name, ticket number or ticket text is in this file or in "
        "`reports/allpc_eda_v1/`: counts, shares, hours, issue names, category values and dictionary words that at least 25 tickets hold (ticket titles were read inside the scripts to apply the issue rules and to count words, never printed). "
        "Scripts: `docs/build_log/ALLPC_EDA_V1_scripts/` (p1..p8); every table below is built from the CSV files of `reports/allpc_eda_v1/` by `p8_render.py`. The issue rules file `docs/eda/issues/scripts/issue_rules.py` and every live config are unchanged; "
        "the two proposals are `configs/issue_rules_proposal.yaml` and `configs/issues_allpc_proposal.yaml`.\n")
    add("**Populations.** ALL PCs = the PCs users work on: Windows physical + Mac + virtual machines (active registry groups `in`, `Mac`, `virtual machine`): "
        f"{n_all:,} PCs ({wq:,} Windows physical, {int(grp.loc[grp['ptype']=='Mac','pcs'].sum()):,} Mac, {int(grp.loc[grp['ptype']=='VM','pcs'].sum()):,} VM). "
        f"The other registry groups are reported beside them: `retired` (Windows, Mac, VM and other retired PCs: {int(grp.loc[grp['ptype']=='retired','pcs'].sum()):,}), `other` (not Windows or Mac, chassis type outside the store list, ambiguous name: "
        f"{int(grp.loc[grp['ptype']=='other','pcs'].sum()):,}) and `no profile` ({int(grp.loc[grp['ptype']=='no profile','pcs'].sum()):,}). Registry total {reg_total:,}. "
        "Every table shows ALL PCs first, then the PC types as breakdown columns. 'Old' means the Windows-only figures of the first analysis (docs/eda/orion, docs/eda/issues, FUNNEL_AND_HOURS.md) or the figures of the earlier documents.\n")

    # ---------------------------------------------------------------- what was Windows-only
    add("## 0. What the first analysis actually restricted to Windows\n")
    add("I checked the code before redoing anything. **The ticket side was never Windows-only:** the funnel (`FUNNEL_AND_HOURS.md`), the ticket links, the conflict test, the population P (131,689 tickets) and the issue rules use the whole registry "
        "(439,223 PCs), so P already holds Mac, VM and retired PCs; the 15 device issues and the 8 predicted issues were counted on all of them. This run reproduces those numbers exactly (section 8) and adds the PC type. "
        "**The Windows-only parts are:** (1) `in_population` (Windows active + Windows retired, 358,733 PCs) in the Orion data analysis: case/control groups `8_group_sizes` (group C = 358,733 PCs, 10,288,758 PC-Saturdays), "
        "the signal check `90_signal_check.py` (cases = in-population PCs), the availability check `80_availability.py` and step 5 of `95_cat_columns_check.py`; (2) the frame and the eligibility of a model row (`frame.py`, `reg['in_population']`), "
        "so Mac and VM tickets existed in P but had no row (439 of 1,798 validation tickets of the 8 issues had no row; MAC_CHECK_V1 section 4); (3) the PROFILE inputs (Windows model, manufacturer, chassis, role and OS one-hots) and the PRESENCE inputs "
        "(100 most common Windows application names). Sections 1, 5 and 7 therefore change the most; sections 2-4 mostly split what was already there by PC type.\n")

    # ============================================================================================ 1
    add("## 1. Orion data for all PCs (as step 1)\n")
    add("Source: the processed Orion tables of the frame (`frame_v3b`): telemetry (13 daily readings), events, system events, the 12 NEW families, the device table, application / driver presence and change counts (22 tables). "
        "Weeks W16-W36 files, days up to 6 Sep; statistics over W22-W36 (22 May-6 Sep, 105 days). Script `p1_data.py`, files `p1_*.csv`. A value counts as filled with the frame's own rule (-99999 / 99999, battery health above 120, cycles 65535 and text markers such as No Results / TSE-Error are no reading).\n")
    add("### 1.1 PCs and reading days\n")
    g = grp.copy()
    g = g.sort_values(["ptype", "pcs"], ascending=[True, False])
    rows = []
    for t in C.WORK + C.OTHER_TYPES:
        d = grp[grp["ptype"] == t]
        rd_ = rdays[rdays["ptype"] == t]
        e = elig[elig["ptype"] == t]["eligible_pcs"]
        rows.append({"PC type": t, "registry groups": ", ".join(d["grp"]), "PCs": N(d["pcs"].sum()), "PCs with a reading day in W22-W36": N(d["reading_days_in_W22_W36"].sum()),
                     "median reading days (W22-W36, PCs with readings)": F1(rd_["median_days_with_readings"].iloc[0], 0), "eligible PCs per Saturday (7+ days in the 43-day window), mean W22-W36": N(e.mean()),
                     "never 7+ days": N(d["never_7_days"].sum()), "no reading at all": N(d["no_reading_at_all"].sum())})
    al = grp[grp["ptype"].isin(C.WORK)]
    ea = elig[elig["ptype"] == "ALL PCs"]["eligible_pcs"]
    rows.insert(0, {"PC type": "ALL PCs", "registry groups": "Windows physical + Mac + virtual machine", "PCs": N(al["pcs"].sum()), "PCs with a reading day in W22-W36": N(al["reading_days_in_W22_W36"].sum()),
                    "median reading days (W22-W36, PCs with readings)": F1(rdays[rdays["ptype"] == "ALL PCs"]["median_days_with_readings"].iloc[0], 0), "eligible PCs per Saturday (7+ days in the 43-day window), mean W22-W36": N(ea.mean()),
                    "never 7+ days": N(al["never_7_days"].sum()), "no reading at all": N(al["no_reading_at_all"].sum())})
    add(md(pd.DataFrame(rows)) + "\n")
    wrow = grp[grp["grp"].isin(["Windows physical", "retired Windows"])]
    add(f"Old (Windows only, `in_population`): 358,733 PCs (313,613 active + 45,120 retired), 10,288,758 PC-Saturdays W13-W41 (8_group_sizes.csv); eligible Windows active PCs 292,247 at some Saturday W22-W36 (MAC_CHECK_V1, IMPROVE_V2 section 6). "
        f"New: ALL PCs have {N(ea.mean())} eligible PCs per Saturday against {N(elig[elig['ptype']=='Windows']['eligible_pcs'].mean())} for Windows alone, so Macs add {P1(elig[elig['ptype']=='Mac']['eligible_pcs'].mean()/elig[elig['ptype']=='Windows']['eligible_pcs'].mean())} and VMs "
        f"{P1(elig[elig['ptype']=='VM']['eligible_pcs'].mean()/elig[elig['ptype']=='Windows']['eligible_pcs'].mean())} to the rows the model could score. (Eligible per Saturday, all W22-W36 Saturdays, are in `p1_eligible_pcs_per_saturday.csv`.)\n")
    add("Registry fields by PC type (share of PCs with a usable value; `p7_registry_fields.csv`):\n")
    add(md(wide(regf, "field", "ptype", "share", P1, TY, "registry field")) + "\n")

    add("### 1.2 Reading families: which PC type has which table\n")
    fam_rows = []
    for _, ix in idx.iterrows():
        tid = ix["table_id"]
        c = cov[cov["table_id"] == tid].set_index("klass")
        r = {"table": tid, "group": ix["group"], "what": ix["label"]}
        for t in TY:
            if t in c.index:
                s7 = c.loc[t, "share_7plus_days_mean"]
                lab = "yes" if s7 >= 0.5 else "partly" if s7 >= 0.1 else "no" if s7 < 0.1 else ""
                r[t] = f"{lab} ({P1(s7)})"
            else:
                r[t] = "no rows"
        fam_rows.append(r)
    add("'yes' = at least half of the eligible PCs of the type have 7+ days with rows in the 43-day window (mean of the Saturdays W22-W36), 'partly' = 10-50%, 'no' = under 10%. (Presence and change tables: a row = a week or a change day, so the share is of PCs with one or more such rows.)\n")
    add(md(pd.DataFrame(fam_rows)) + "\n")

    add("### 1.3 Per table: PCs covered, days per PC, rows per day, fill per column\n")
    add("PCs covered = PCs with at least one row in W22-W36. Days per PC = median number of days with a row in W22-W36 (tables of weekly rows: weeks). Rows per day = mean over the days of W22-W36. Fill = share of the rows of the type with a usable value, "
        "mean over the table's columns (and the number of columns under 10% filled). Rows are counted where they exist: a table with no rows for a type shows blanks. Full detail per column: `p1_tables_fill.csv`, `p1_tables_windows.csv` (share of eligible PCs with a value in the window).\n")
    cv = cov[cov["klass"].isin(TY)]
    t1 = wide(cv, "table_id", "klass", "pcs_covered", N, TY, "table")
    t1.columns = ["table"] + [f"PCs covered: {t}" for t in TY]
    t2 = wide(cv, "table_id", "klass", "median_units", lambda v: F1(v, 0), TY, "table")
    t2.columns = ["table"] + [f"median days per PC: {t}" for t in TY]
    rp = rpd[rpd["klass"].isin(TY)]
    t3 = wide(rp, "table_id", "klass", "rows_per_day_mean", N, TY, "table")
    t3.columns = ["table"] + [f"rows per day: {t}" for t in TY]
    fx = fill[fill["klass"].isin(TY)].groupby(["table_id", "klass"]).agg(mean_fill=("fill", "mean"), low=("fill", lambda s: int((s < 0.1).sum())), cols=("column", "size")).reset_index()
    t4 = wide(fx, "table_id", "klass", "mean_fill", P1, TY, "table")
    t4.columns = ["table"] + [f"mean fill: {t}" for t in TY]
    t5 = wide(fx, "table_id", "klass", "low", N, TY, "table")
    t5.columns = ["table"] + [f"columns under 10% filled: {t}" for t in TY]
    ncol = fx.groupby("table_id")["cols"].max().rename("columns tested").reset_index().rename(columns={"table_id": "table"})
    order = list(idx["table_id"])
    tt = t1.merge(t2, on="table").merge(t3, on="table").merge(t4, on="table").merge(t5, on="table").merge(ncol, on="table", how="left")
    tt["table"] = pd.Categorical(tt["table"], order, ordered=True)
    tt = tt.sort_values("table")
    tt["table"] = tt["table"].astype(str)
    add(md(tt[["table", "columns tested"] + [c for c in tt.columns if c.startswith("PCs covered")]]) + "\n")
    add(md(tt[["table"] + [c for c in tt.columns if c.startswith("median days")] + [c for c in tt.columns if c.startswith("rows per day")]]) + "\n")
    add(md(tt[["table"] + [c for c in tt.columns if c.startswith("mean fill")] + [c for c in tt.columns if c.startswith("columns under 10%")]]) + "\n")
    # shares of eligible PCs with 7+ days
    s7 = wide(cv, "table_id", "klass", "share_7plus_days_mean", P1, TY, "table")
    s7.columns = ["table"] + [f"eligible PCs with 7+ days in the window: {t}" for t in TY]
    s7["table"] = pd.Categorical(s7["table"], order, ordered=True)
    add(md(s7.sort_values("table").assign(table=lambda d: d["table"].astype(str))) + "\n")
    mac_no = [t for t in order if t in set(cov["table_id"]) and (cov[(cov.table_id == t) & (cov.klass == "Mac")]["share_7plus_days_mean"].fillna(0).max() < 0.1)]
    vm_no = [t for t in order if t in set(cov["table_id"]) and (cov[(cov.table_id == t) & (cov.klass == "VM")]["share_7plus_days_mean"].fillna(0).max() < 0.1)]
    add(f"**Reading.** Tables with no usable coverage (under 10% of eligible PCs) for Macs: {', '.join(mac_no)}. For VMs: {', '.join(vm_no)}. "
        "Old (first analysis, steps 1-3, `docs/eda/orion/SUMMARY.md`): 'telemetry reaches a median 76% of the 439,223 registry PCs a week'; the frame inputs were filled and counted on the Windows frame only (ISSUE_B2_INPUTS_PLAIN.md: 937 kept / 176 dropped; FRAME_V3B_INPUTS.csv: 924 / 190). New: telemetry, events, crash, topproc, appperf, netadapter, perfevent, battery (as a table) cover "
        "every type; the Windows event log (system events), DHCP, GPU, hygiene (disk health) and driver errors have no Mac rows at all; Wi-Fi rows exist for only ~2.5% of eligible Windows PCs (wired PCs have none) and for no Mac or VM; "
        "battery rows exist for VMs but hold no value (battery health empty for 100% of VM rows); perfevent and device-table columns are sparse on every type (see the 'under 10% filled' columns).\n")

    # ============================================================================================ 2
    add("## 2. Tickets to PCs (as steps 10-11)\n")
    add("Source: the active ticket store (`tickets_refresh_vpn1`, 3,998,450 tickets, 31 Jan-28 Oct 2026), its `ticket_links.parquet`, the registry and the population file of the refresh. Script `p2_tickets.py`, files `p2_*.csv`. "
        "Block = the Saturday window the ticket opens in (W05-W21 before the blocks, train W22-W31, validation W32-W36, test W37-W41, live W42-W43). Hours = resolved minus opened, uncapped and capped at 30 days (720 h); a ticket with no resolved time has no hours.\n")
    add("### 2.1 Funnel: all tickets -> tied to a PC -> conflicts removed -> P, by PC type (whole period W05-W43)\n")
    fw = f_p2[(f_p2["block"] == "whole period W05-W43")]
    rows = []
    a = fw[fw["step"] == "a. all tickets"].iloc[0]
    rows.append({"step": "a. all tickets (no PC type yet)", **{t: "" for t in TY + OTH}, "registry total": N(a["tickets"])})
    for st in ["b. tied to a PC", "c. conflicting links removed", "d. population P (the PC has readings before the ticket)", "e. sensitivity: P without short-name links"]:
        d = fw[fw["step"] == st].set_index("ptype")
        rows.append({"step": st, **{t: N(d.loc[t, "tickets"]) for t in TY + OTH}, "registry total": N(d.loc["registry total (every group)", "tickets"])})
    add(md(pd.DataFrame(rows)) + "\n")
    add("Old (FUNNEL_AND_HOURS.md, every registry group): 3,998,450 / 141,739 / 140,032 / 131,689; this run's 'registry total' column is equal at every step (section 8). The old figures were never split by PC type; the Windows column is what a Windows-only population would have held "
        "(77,952 of 131,689 = 59.2% of P). ALL PCs = Windows + Mac + VM.\n")
    add("Funnel with hours (ALL PCs and by type; hours uncapped / capped at 30 days; mean and median over tickets with a resolved time):\n")
    rows = []
    for st in ["b. tied to a PC", "d. population P (the PC has readings before the ticket)"]:
        for t in TY + OTH + ["registry total (every group)"]:
            r = fw[(fw["step"] == st) & (fw["ptype"] == t)].iloc[0]
            rows.append({"step": st.split(".")[0], "PC type": t, "tickets": N(r["tickets"]), "distinct PCs": N(r["pcs"]), "no resolved time": N(r["no_resolved_time"]), "hours uncapped": N(r["hours_uncapped"]), "hours capped 30 d": N(r["hours_capped_30d"]),
                         "mean hours": F1(r["mean_hours"], 2), "median hours": F1(r["median_hours"], 2)})
    add(md(pd.DataFrame(rows)) + "\n")
    add("Funnel by block (tickets in P; 'tied' and 'no conflict' by block are in `p2_funnel_by_type_and_block.csv`):\n")
    rows = []
    for st, lab in (("b. tied to a PC", "tied"), ("c. conflicting links removed", "no conflict"), ("d. population P (the PC has readings before the ticket)", "P")):
        for b in C.BLOCKS:
            d = f_p2[(f_p2["step"] == st) & (f_p2["block"] == b)].set_index("ptype")
            rows.append({"step": lab, "block": b, **{t: N(d.loc[t, "tickets"]) for t in TY + OTH}, "registry total": N(d.loc["registry total (every group)", "tickets"])})
    add(md(pd.DataFrame(rows)) + "\n")
    add("By registry group (whole period): `p2_funnel_by_registry_group.csv`:\n")
    fg = f_grp.copy()
    for c_ in ["tied", "tied_pcs", "conflicts", "in_P", "pcs_in_P"]:
        fg[c_] = fg[c_].map(N)
    add(md(fg) + "\n")

    add("### 2.2 Link rules (full name, short name, serial, name in the text) by PC type\n")
    add("'Stored rule' = the rule that fired first and is stored in `ticket_links` (the PC the ticket is tied to). 'Fires' = the rule gives exactly one PC (evaluated for every tied ticket, as the conflict test does). A conflict = two rules that fire point at different PCs.\n")
    rows = []
    for t in TY + OTH:
        for rule in ["full name", "short name", "serial", "text name"]:
            r = lk[(lk["ptype"] == t) & (lk["rule"] == rule)].iloc[0]
            rows.append({"PC type": t, "rule": rule, "tickets tied by this stored rule": N(r["stored_rule_tickets"]), "PCs": N(r["stored_rule_pcs"]), "of them in conflict": N(r["stored_rule_conflicts"]), "in P": N(r["stored_rule_in_P"]),
                         "hours": N(r["stored_rule_hours"]), "no resolved time": N(r["stored_rule_no_resolved"]), "tickets where the rule fires": N(r["rule_fires_tickets"]),
                         "...and another rule points elsewhere": N(r["rule_fires_and_another_rule_points_elsewhere"])})
    add(md(pd.DataFrame(rows)) + "\n")
    add("Conflicts by pair of rules (tickets where both rules fire / where they point to different PCs):\n")
    rows = []
    for t in TY:
        d = lp[lp["ptype"] == t]
        for r in d.itertuples():
            rows.append({"PC type": t, "rule a": r.rule_a, "rule b": r.rule_b, "both fire": N(r.tickets_where_both_fire), "different PCs": N(r.tickets_where_they_point_to_different_pcs)})
    add(md(pd.DataFrame(rows)) + "\n")
    cc = conc.copy()
    for c_ in ["tickets_in_P", "pcs_in_P", "max_tickets_on_one_pc", "pcs_with_5_or_more", "tickets_on_those_pcs"]:
        cc[c_] = cc[c_].map(N)
    cc["share_on_the_10_busiest_pcs"] = cc["share_on_the_10_busiest_pcs"].map(P1)
    add("Concentration in P (a few PCs holding many tickets is the sign of a wrong link):\n")
    add(md(cc) + "\n")
    sn_mac = lk[(lk["ptype"] == "Mac") & (lk["rule"] == "short name")].iloc[0]
    add(f"**Reading.** The short-name rule ties {N(sn_mac['stored_rule_tickets'])} tickets to {N(sn_mac['stored_rule_pcs'])} Mac PCs (one Mac has {N(conc[conc['ptype']=='Mac']['max_tickets_on_one_pc'].iloc[0])} tickets in P), "
        "the pattern MAC_SIGNALS_V1 found (the short name points at an item that is not a computer). For the other types the short-name rule adds nothing the full-name rule does not already give (Windows: 2 tickets, VM: 0). "
        "Row e of the funnel shows P without those tickets (Mac loses 1,141 of 33,478 tickets, 3.4%); nothing else in this document uses row e. Conflicts are rare on every type (Windows 1.2%, Mac 1.2%, VM 0.6% of tied tickets); "
        "on Macs they come from serial against full/short name (406 tickets), on Windows from text name against serial/full name (732 / 580). The text-name rule ties the largest share of Windows tickets in P after full name (see table) and is the least checked.\n")
    add("### 2.3 Population P by PC type and block, and the 30-ticket floor\n")
    add("P per type and block is the `d` rows of 2.1. P tickets per PC type, share of P: " + ", ".join(f"{t} {P1(fw[(fw['step'].str.startswith('d.')) & (fw['ptype']==t)]['tickets'].iloc[0]/fw[(fw['step'].str.startswith('d.')) & (fw['ptype']=='registry total (every group)')]['tickets'].iloc[0])}" for t in C.WORK + OTH) + ".\n")

    # ============================================================================================ 3
    add("## 3. Issues from the start (as step 3)\n")
    add("The 88 rules of `issue_rules.py` (unchanged) are applied to all 131,689 P tickets (category, subcategory, CI class, lower-case title). A ticket counts under every issue it fits. The 15 device flags equal the stored `P.parquet` flags for every ticket "
        "(checked in the script). Scripts `p3_issues.py` (3a) and `p3b_proposal.py` (3b), files `p3a_*.csv`, `p3b_*.csv`.\n")
    add("### 3.1 Ticket classes by PC type (P, whole period)\n")
    cw = cls[cls["block"] == "whole period"]
    p = cw.pivot(index="ticket_class", columns="ptype", values="tickets")[TY + OTH]
    order_c = ["device: one of the 8 predicted issues", "device: one of the 7 left-out issues only", "other hardware-family rule only", "not about the PC (other rules only)", "fits no issue", "all P tickets"]
    t = pd.DataFrame({c_: p[c_].map(N) for c_ in p.columns}, index=p.index).loc[order_c].reset_index()
    t = t.rename(columns={"ticket_class": "ticket class"})
    add(md(t) + "\n")
    sh = cw.pivot(index="ticket_class", columns="ptype", values="share_of_P_of_type")[TY + OTH]
    t = pd.DataFrame({c_: sh[c_].map(P1) for c_ in sh.columns}, index=sh.index).loc[order_c[:-1]].reset_index().rename(columns={"ticket_class": "share of the type's P tickets"})
    add(md(t) + "\n")
    add("Old (FUNNEL_AND_HOURS.md, all registry groups): device / hardware (8 + 7) 34,386, not about the PC 83,047, no issue 14,256; of the 34,386: 15,164 in the 8 and 19,222 in the 7 (each ticket once). 'Other hardware-family rule only' (11,412 old tickets of the old (ii)) is split out here.\n")

    add("### 3.2 Every device issue the rules know, by PC type (tickets that fit the issue, P, whole period)\n")
    dev = rules[rules["role"] != "not about the PC"].copy()
    role_order = {"predicted (8)": 0, "left out (7)": 1, "other hardware-family rule": 2}
    dev["o"] = dev["role"].map(role_order)
    dev = dev.sort_values(["o", "tickets ALL PCs"], ascending=[True, False])
    t = dev[["issue", "role"] + [f"tickets {x}" for x in TY + OTH]].copy()
    for c_ in t.columns[2:]:
        t[c_] = t[c_].map(N)
    t.columns = ["issue", "role"] + TY + OTH
    add(md(t) + "\n")
    add("The 8 predicted and the 7 left-out issues are the 15 of the first analysis; the other 14 rules of the family Hardware (templates by country, peripherals, Mac hardware) were never part of either group and are shown here as candidates.\n")

    add("### 3.3 Tickets that fit no issue, and the words of the device tickets\n")
    nc = catw[(catw["set"] == "fits no issue")]
    add(f"Tickets in P that fit no issue: {N(cls[(cls['block']=='whole period')&(cls['ticket_class']=='fits no issue')&(cls['ptype']=='ALL PCs')]['tickets'].iloc[0])} for ALL PCs ({P1(cls[(cls['block']=='whole period')&(cls['ticket_class']=='fits no issue')&(cls['ptype']=='ALL PCs')]['tickets'].iloc[0]/cls[(cls['block']=='whole period')&(cls['ticket_class']=='all P tickets')&(cls['ptype']=='ALL PCs')]['tickets'].iloc[0])} of the P tickets of ALL PCs). Most common category | subcategory values (written when 25+ tickets hold the value):\n")
    for tpe in TY:
        d = nc[nc["ptype"] == tpe].head(10)
        add(f"**{tpe}** (no-issue tickets: {N(d['set_size'].iloc[0])}): " + "; ".join(f"{r.cat_sub} {N(r.tickets)} ({P1(r.share_of_set)})" for r in d.itertuples()) + "\n")
    add("Most common dictionary words and word pairs in the titles of the no-issue tickets (tickets holding the word; the system dictionary plus a short hardware list; plural / -ing / -ed forms count):\n")
    for tpe in TY:
        d = words[(words["set"] == "fits no issue") & (words["ptype"] == tpe)]
        w = d[d["kind"] == "word"].head(30)
        p_ = d[d["kind"] == "word pair"].head(24)
        add(f"**{tpe}** words: " + ", ".join(f"{r.value} {N(r.tickets)}" for r in w.itertuples()) + ". Pairs: " + ", ".join(f"{r.value} {N(r.tickets)}" for r in p_.itertuples()) + ".\n")
    add("Most common category | subcategory values and words of the **device tickets** (the 15 issues), by type:\n")
    dv = catw[(catw["set"] == "device (the 15)")]
    for tpe in TY:
        d = dv[dv["ptype"] == tpe].head(10)
        add(f"**{tpe}** (device tickets: {N(d['set_size'].iloc[0])}): " + "; ".join(f"{r.cat_sub} {N(r.tickets)} ({P1(r.share_of_set)})" for r in d.itertuples()) + "\n")
    for tpe in TY:
        d = words[(words["set"] == "device (the 15)") & (words["ptype"] == tpe)]
        w = d[d["kind"] == "word"].head(30)
        p_ = d[d["kind"] == "word pair"].head(24)
        add(f"**{tpe}** device-ticket words: " + ", ".join(f"{r.value} {N(r.tickets)}" for r in w.itertuples()) + ". Pairs: " + ", ".join(f"{r.value} {N(r.tickets)}" for r in p_.itertuples()) + ".\n")
    oh = catw[(catw["set"] == "other hardware-family rule only")]
    add("Tickets that fit only an 'other hardware-family' rule (Hardware templates, peripherals, Mac hardware): " + "; ".join(f"{tpe} {N(oh[oh['ptype']==tpe]['set_size'].iloc[0])}" for tpe in TY if len(oh[oh['ptype'] == tpe])) + ". Words and categories are in `p3a_*.csv`.\n")

    add("### 3.4 Do the rules miss device problems? Device words by PC type\n")
    add("For each word group: P tickets whose title has it, how many fit one of the 15 device issues, how many fit no device rule at all (not even the other hardware-family rules). `p3b_device_terms_by_type.csv`.\n")
    tm = terms.copy()
    t = tm.pivot(index="term", columns="ptype", values="tickets_with_term")[TY]
    t2 = tm.pivot(index="term", columns="ptype", values="fit_no_device_rule_at_all")[TY]
    t3 = tm.pivot(index="term", columns="ptype", values="fit_one_of_the_15")[TY]
    rows = []
    for term in t.index:
        r = {"word group": term}
        for x in TY:
            r[f"{x}: tickets / in the 15 / in no device rule"] = f"{N(t.loc[term, x])} / {N(t3.loc[term, x])} / {N(t2.loc[term, x])}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    pf = pd.read_parquet(C.TMP / "p_flags.parquet", columns=["ptype", "category"] + ["r::" + n for n in rules["issue"]])
    anyr = pf[[c for c in pf.columns if c.startswith("r::")]].any(axis=1)
    def hw_share(mask):
        m = anyr[mask] == False
        return float(((pf.loc[mask, "category"] == "Hardware") & m).sum() / m.sum())
    hw_all, hw_mac = hw_share(pf["ptype"].isin(C.WORK)), hw_share(pf["ptype"] == "Mac")
    ad = {ch["id"]: ch["tickets_whole_period"] for ch in prop_rules["changes"]}
    add(f"**Reading.** The words the brief named are mostly *not* missed: on Macs 'not responding' (237 tickets), 'power on' / 'powering on' (219), 'display' (355) and 'screen' (300) already fire Freezing, Boot / power and Monitor. "
        f"What fits none of the 15: 'charging' / charger-adaptor titles ({ad['C7']['Mac']['added']} Mac and {ad['C7']['Windows']['added']} Windows tickets, because the Battery rule has 'battery' and 'charger' only), 'trackpad' / 'touchpad' / 'touch id' ({ad['C8']['ALL PCs']['added']} tickets: {ad['C8']['Mac']['added']} Mac, {ad['C8']['Windows']['added']} Windows), "
        "'macOS / operating system' and 'update / upgrade' titles (software tasks, not device faults), 'replacement' (requests) and 'reimage' (an action). "
        f"Of the no-issue tickets of ALL PCs {P1(hw_all)} (Mac {P1(hw_mac)}) carry the category Hardware but a title that names no fault (the commonest word pairs are 'tech support' and 'ADE hardware'), which no title rule can place; they are the new candidate 'Hardware category, no fault word' in section 4. "
        "No device word the brief listed (not responding, power on, keyboard, display, trackpad, charging) is missed in volume on Macs except charging and trackpad.\n")

    add("### 3.5 Where a rule clearly misfires on a PC type: proposed rule changes with counts before and after\n")
    add("Evidence first: the device issues whose tickets also fit a non-device rule (a title another rule explains); only pairs with 25+ tickets and 8%+ of the issue's tickets (`p3b_cofit_device_vs_nondevice.csv`):\n")
    t = cof.copy()
    t = t[["ptype", "device_issue", "issue_tickets", "also_fits_rule", "tickets_in_both", "share_of_issue_tickets"]]
    t["issue_tickets"] = t["issue_tickets"].map(N)
    t["tickets_in_both"] = t["tickets_in_both"].map(N)
    t["share_of_issue_tickets"] = t["share_of_issue_tickets"].map(P1)
    t = t.rename(columns={"ptype": "PC type", "device_issue": "device issue", "issue_tickets": "issue tickets", "also_fits_rule": "also fits", "tickets_in_both": "both", "share_of_issue_tickets": "share of the issue"})
    t["o"] = t["device issue"]
    add(md(t.sort_values(["device issue", "PC type"]).drop(columns="o")) + "\n")
    add("Proposed changes (not applied; `configs/issue_rules_proposal.yaml`). Tickets of the issue, P, whole period, before -> after (removed / added):\n")
    rows = []
    for ch in prop_rules["changes"]:
        r = {"id": ch["id"], "issue": ch["issue"], "kind": ch["kind"], "change": ch["rule_change"]}
        for tpe in TY + ["retired"]:
            d = ch["tickets_whole_period"][tpe]
            r[tpe] = f"{N(d['before'])} -> {N(d['after'])} ({'-' + N(d['removed']) if d['removed'] else '+' + N(d['added'])})"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("Why, per change:\n")
    for ch in prop_rules["changes"]:
        add(f"- **{ch['id']} {ch['issue']}** ({ch['kind']}): {ch['rule_change']}. Evidence: {ch['why']}.")
    add("")
    add("Before and after by block, ALL PCs (tickets of the issue):\n")
    rows = []
    for ch in prop_rules["changes"]:
        r = {"id": ch["id"], "issue": ch["issue"]}
        for b in C.BLOCKS:
            d = ch["tickets_all_pcs_by_block"][b]
            r[b] = f"{N(d['before'])} -> {N(d['after'])}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    e = eff[eff["block"] == "whole period"].set_index("ptype")
    add("All changes together (P tickets, whole period): device tickets (the 15) before -> after, tickets that fit no issue before -> after:\n")
    add(md(pd.DataFrame([{"PC type": t, "P tickets": N(e.loc[t, "P_tickets"]), "device (the 15) before -> after": f"{N(e.loc[t, 'device15_before'])} -> {N(e.loc[t, 'device15_after'])}",
                          "no issue before -> after": f"{N(e.loc[t, 'no_issue_before'])} -> {N(e.loc[t, 'no_issue_after'])}"} for t in ["ALL PCs"] + C.WORK + ["retired"]])) + "\n")
    add("Not proposed (read and left alone): " + " ".join(prop_rules["not_proposed"]) + "\n")

    # ============================================================================================ 4
    add("## 4. Tickets and hours per candidate issue (as steps 4-6 and 14)\n")
    add(f"Candidates ({len(cands)}): the 15 device issues of the current rules, the other hardware-family rules with 50+ tickets (14), the proposed versions of the ten changed rules (`(proposed Cn)`), one new candidate ('Hardware category, no fault word in the title') and four split / merge variants. "
        "Counted under every issue a ticket fits. Script `p4_hours.py`, `p4_candidates_hours.csv` (every candidate x PC type x block) and `p4_once_15_current_and_proposed.csv` (each ticket once). "
        "Tickets per 1,000 PC-weeks = tickets of the issue on PCs that have 7+ telemetry days at that Saturday, per 1,000 eligible PC x Saturday rows; train W22-W31 and validation W32-W36 only (test and live: tickets counted only, no reading read). "
        "Share without a resolved time = tickets with no resolved time / tickets.\n")
    hh = h4[(h4["version"].isin(["current rules"]))]
    add("### 4.1 Whole period W05-W43, ALL PCs, current rules (the 15 + other hardware-family rules)\n")
    d = hh[(hh["ptype"] == "ALL PCs") & (hh["block"] == "whole period")].copy()
    ordc = {n: i for i, n in enumerate(C.TARGETS + C.EXCLUDED)}
    d["o"] = d["candidate"].map(lambda n: ordc.get(n, 99))
    d = d.sort_values(["o", "tickets"], ascending=[True, False])
    def tab4(d):
        t = pd.DataFrame({"issue": d["candidate"], "tickets": d["tickets"].map(N), "distinct PCs": d["distinct_pcs"].map(N), "hours uncapped": d["hours_uncapped"].map(N), "hours capped 30 d": d["hours_capped_30d"].map(N),
                          "median h": d["median_hours"].map(lambda v: F1(v, 2)), "mean h uncapped": d["mean_hours_uncapped"].map(lambda v: F1(v, 1)), "mean h capped": d["mean_hours_capped_30d"].map(lambda v: F1(v, 1)),
                          "no resolved time": d["share_no_resolved_time"].map(P1)})
        return t
    add(md(tab4(d)) + "\n")
    add("### 4.2 The same by PC type (whole period): tickets / hours capped 30 d / median hours / share with no resolved time\n")
    rows = []
    for n in list(d["candidate"]):
        r = {"issue": n}
        for x in TY + ["retired"]:
            q = hh[(hh["candidate"] == n) & (hh["ptype"] == x) & (hh["block"] == "whole period")].iloc[0]
            r[x] = f"{N(q['tickets'])} / {N(q['hours_capped_30d'])} / {F1(q['median_hours'], 2)} / {P1(q['share_no_resolved_time'])}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("### 4.3 Per block, ALL PCs and by type: tickets (and tickets per 1,000 PC-weeks in train / validation)\n")
    rows = []
    for n in list(d["candidate"]):
        for x in TY:
            r = {"issue": n, "PC type": x}
            for b in C.BLOCKS:
                q = hh[(hh["candidate"] == n) & (hh["ptype"] == x) & (hh["block"] == b)].iloc[0]
                r[b] = N(q["tickets"]) + (f" ({F1(q['tickets_per_1000_pc_weeks'], 2)})" if b in ("train W22-W31", "validation W32-W36") else "")
            rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("### 4.4 Hours per block, ALL PCs: hours uncapped / capped 30 d / median hours\n")
    rows = []
    for n in list(d["candidate"]):
        r = {"issue": n}
        for b in C.BLOCKS:
            q = hh[(hh["candidate"] == n) & (hh["ptype"] == "ALL PCs") & (hh["block"] == b)].iloc[0]
            r[b] = f"{N(q['hours_uncapped'])} / {N(q['hours_capped_30d'])} / {F1(q['median_hours'], 2)}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("### 4.5 With the proposed rule changes (C1-C10), new candidate and variants: whole period, ALL PCs and by type\n")
    pp = h4[(h4["version"] != "current rules") & (h4["block"] == "whole period") & (h4["ptype"].isin(TY + ["retired"]))]
    rows = []
    for n in pp["candidate"].unique():
        q = pp[(pp["candidate"] == n) & (pp["ptype"] == "ALL PCs")].iloc[0]
        r = {"candidate": n, "tickets ALL": N(q["tickets"]), "PCs": N(q["distinct_pcs"]), "hours uncapped": N(q["hours_uncapped"]), "hours capped": N(q["hours_capped_30d"]), "median h": F1(q["median_hours"], 2),
             "mean h capped": F1(q["mean_hours_capped_30d"], 1), "no resolved": P1(q["share_no_resolved_time"])}
        for x in ["Windows", "Mac", "VM"]:
            r[f"tickets {x}"] = N(pp[(pp["candidate"] == n) & (pp["ptype"] == x)]["tickets"].iloc[0])
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("Per block (tickets, ALL PCs) for the proposed versions and variants:\n")
    rows = []
    for n in pp["candidate"].unique():
        r = {"candidate": n}
        for b in C.BLOCKS:
            q = h4[(h4["candidate"] == n) & (h4["ptype"] == "ALL PCs") & (h4["block"] == b)].iloc[0]
            r[b] = N(q["tickets"]) + (f" ({F1(q['tickets_per_1000_pc_weeks'], 2)})" if b in ("train W22-W31", "validation W32-W36") else "")
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("### 4.6 Each ticket once (first issue in the training order of FUNNEL_AND_HOURS.md): the 8, the 7 and the 15, current rules against proposed rules\n")
    o = once[(once["issue"].str.startswith("TOTAL"))]
    rows = []
    for ver in ["current rules", "proposed rules (C1-C10)"]:
        for b in C.BLOCKS + ["whole period"]:
            for lab in ["TOTAL of the 8", "TOTAL of the 7", "TOTAL of the 15"]:
                r = {"rules": ver, "block": b, "group": lab}
                for x in TY + ["retired"]:
                    q = o[(o["rules"] == ver) & (o["block"] == b) & (o["issue"] == lab) & (o["ptype"] == x)].iloc[0]
                    r[x] = f"{N(q['tickets'])} / {N(q['hours_capped_30d'])}"
                rows.append(r)
    add("tickets / hours capped at 30 days:\n")
    add(md(pd.DataFrame(rows)) + "\n")
    add("Per issue, each ticket once, whole period, ALL PCs and by type (current rules; tickets / hours uncapped / median hours): `p4_once_15_current_and_proposed.csv` (the registry-total rows equal FUNNEL_AND_HOURS.md section 2a, section 8).\n")
    rows = []
    for n in C.ONCE_ORDER_8 + C.ONCE_ORDER_7:
        r = {"issue": n}
        for x in TY + ["retired"]:
            q = once[(once["rules"] == "current rules") & (once["issue"] == n) & (once["block"] == "whole period") & (once["ptype"] == x)].iloc[0]
            r[x] = f"{N(q['tickets'])} / {N(q['hours_uncapped'])} / {F1(q['median_hours'], 2)}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")

    # ============================================================================================ 5
    add("## 5. Can it be predicted? One-input checks, no model\n")
    add("Script `p5_signals.py`, files `p5_*.csv`. **Rows** = PC x Saturday S, training Saturdays W22-W31 only (the PC has 7+ days with telemetry in the 43 days ending the day before S). **Label** of a candidate = the PC has a P ticket of that issue opened in [S, S+7). "
        "**Inputs**: (a) the score of each of 15 reading families (mean over the family's columns that have a value of the within-Saturday percentile rank, over all eligible PCs, of the column's mean over S-7..S-1; direction fixed beforehand: disk_free and perf_score bad when low, every other column bad when high; nothing fitted); "
        "(b) the PC's own past tickets: tickets of the same issue in the 28 and the 90 days before S, tickets of any issue in the 28 days. A row without any value for a family is not scored; the AUC is on scored rows and the share of the issue's cases that are scored is written beside it (a family that exists for part of the PCs "
        "can show a high AUC only because of which PCs have it). Three AUCs: the raw one-input ROC-AUC with the fixed direction (`p5_auc_one_input.csv` column auc_fixed_direction); **the AUC inside classes** (PC type x 'has battery values', a laptop proxy; pooled over classes with the weights n_pos x n_neg: the chance that a case outranks a non-case of the same class, which removes 'laptop or desktop' and 'Mac or Windows'); "
        "and the best-direction value max(AUC, 1-AUC). In the tables below the within-class best-direction AUC is used. **No selection correction:** the best of 18 inputs is reported, so a value under about 0.53 is noise for 500 cases (standard error 0.01-0.013) and under about 0.62 for 30 cases (standard error 0.05); the verdict in section 6 asks for 3 standard errors.\n")
    cc_ = cases[cases["ptype"].isin(TY)]
    add("### 5.1 Cases per block (the 30-case floor)\n")
    add("Cases = PC x Saturday rows with at least one ticket of the issue in the next 7 days, among PCs with readings (train W22-W31 and validation W32-W36). Test W37-W41 and live W42-W43: tickets counted only (no readings read, so no case is built). "
        "'<30' marks a block under the floor. ALL PCs, then by type; current rules, proposed versions, new candidate and variants (all candidates and types are in `p5_cases_by_block.csv`).\n")
    rows = []
    for n in list(d["candidate"]) + [c for c in cands["candidate"] if c not in set(d["candidate"])]:
        for x in TY:
            q = cc_[(cc_["candidate"] == n) & (cc_["ptype"] == x)].set_index("block")
            f_ = lambda b, col: (N(q.loc[b, col]) + ("<30" if q.loc[b, col] < C.MIN_BLOCK else ""))
            rows.append({"candidate": n, "PC type": x, "cases train": f_("train W22-W31", "cases_pc_saturday"), "cases validation": f_("validation W32-W36", "cases_pc_saturday"),
                         "tickets W05-W21": N(q.loc["W05-W21", "tickets"]), "tickets test": f_("test W37-W41", "tickets"), "tickets live": f_("live W42-W43", "tickets"),
                         "eligible PC-weeks train": N(q.loc["train W22-W31", "eligible_pc_saturdays"]), "cases per 1,000 PC-weeks train": F1(q.loc["train W22-W31", "tickets_per_1000_pc_weeks"], 2),
                         "validation": F1(q.loc["validation W32-W36", "tickets_per_1000_pc_weeks"], 2)})
    add(md(pd.DataFrame(rows)) + "\n")
    add("### 5.2 One-input AUC inside classes, ALL PCs (best direction): every reading family and the PC's own past tickets\n")
    a_ = auc[(auc["ptype"] == "ALL PCs")].copy()
    a_["wb"] = np.where(a_["auc_within_class"].notna(), np.maximum(a_["auc_within_class"], 1 - a_["auc_within_class"]), np.nan)
    short = lambda s: s.replace("reading family: ", "").replace("own past tickets of the same issue, 28 days before S", "hist same 28d").replace("own past tickets of the same issue, 90 days before S", "hist same 90d").replace("own past tickets of any issue, 28 days before S", "hist any 28d")
    a_["inp"] = a_["input"].map(short)
    names = list(d["candidate"]) + [c for c in cands["candidate"] if c not in set(d["candidate"])]
    pv = a_.pivot_table(index="candidate", columns="inp", values="wb", aggfunc="first").reindex(names)
    fam_cols = [x for x in ["telemetry", "events", "system_events", "battery", "hygiene", "perf_summary", "wifi", "netadapter", "dhcp", "crash", "topproc", "appperf", "drverr", "gpu", "perfevent"] if x in pv.columns] + ["hist same 28d", "hist same 90d", "hist any 28d"]
    shr = a_.pivot_table(index="candidate", columns="inp", values="share_of_cases_scored", aggfunc="first").reindex(names)
    t = pd.DataFrame({c_: [("" if pd.isna(v) else f"{v:.3f}" + ("*" if (c_ in shr.columns and not pd.isna(shr.loc[i, c_]) and shr.loc[i, c_] < 0.5) else "")) for i, v in pv[c_].items()] for c_ in fam_cols}, index=pv.index).reset_index().rename(columns={"candidate": "issue"})
    add("A * marks a family that scores fewer than half of the issue's cases (the AUC then says which PCs have the family, not whether the PC fails; the Wi-Fi table, for example, exists for ~3% of the PCs); such values are never used as the best input in section 6.\n")
    add(md(t) + "\n")
    add("Share of the issue's cases that are scored by the family (ALL PCs): families with a value for under half of the cases are marked with the share in the best-input choice of section 6; the full table is `p5_auc_one_input.csv` (columns rows_scored, cases_scored, share_of_cases_scored, auc_fixed_direction, auc_within_class, auc_best_direction, auc_se).\n")
    sc = a_[a_["input_kind"] == "reading family"].pivot_table(index="candidate", columns="inp", values="share_of_cases_scored", aggfunc="first").reindex(names)
    t = pd.DataFrame({c_: sc[c_].map(lambda v: "" if pd.isna(v) else f"{100 * v:.0f}%") for c_ in fam_cols if c_ in sc.columns}, index=sc.index).reset_index().rename(columns={"candidate": "issue"})
    add(md(t) + "\n")
    add("### 5.3 By PC type: best input per candidate (within-class best-direction AUC; inputs that score at least half of the cases)\n")
    rows = []
    for n in names:
        r = {"issue": n}
        for x in TY:
            q = T6[(T6["candidate"] == n) & (T6["ptype"] == x)].iloc[0]
            r[x] = "" if pd.isna(q["best_auc_within_class"]) else f"{q['best_auc_within_class']:.3f} ({short(q['best_input'])}, z {F1(q['best_auc_z'], 0)})"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("**Reading, the current 8.**\n")
    for n in C.TARGETS:
        c_ = {"Slow / unresponsive": "Slow / unresponsive (proposed C9)", "Freezing / hanging": "Freezing / hanging (proposed C2)", "Boot / power": "Boot / power (proposed C4)", "Wi-Fi": "Wi-Fi (proposed C6)",
              "Disk space / storage": "Disk space / storage (proposed C3)", "Battery / charger": "Battery / charger (proposed C7)"}.get(n, n)
        parts = []
        for x in TY:
            q = T6[(T6["candidate"] == n) & (T6["ptype"] == x)].iloc[0]
            parts.append(f"{x} {q['best_auc_within_class']:.3f} ({short(q['best_input'])}{', signal' if q['K4 signal'] else ', no clear signal'})" if not pd.isna(q["best_auc_within_class"]) else f"{x} no AUC")
        add(f"- {n} (current rules): " + "; ".join(parts) + ".")
    add("")
    add("Across the 8: Disk space has the clearest reading signal (telemetry, events, disk health and network-adapter families 0.70-0.78); Battery / charger and Driver reinstall come next (0.63-0.69); Slow, Freezing, Crash, Boot / power and Wi-Fi are weak (0.58-0.62). "
        "The PC's own past tickets of any issue in the 28 days before S score 0.52-0.62 (0.55-0.62 for nine of the ten issues of the proposed set): a PC that has just had a ticket is more likely to have another one, whatever the issue, while the history of the same issue is weaker (28 days 0.51-0.56, 90 days 0.51-0.64, the top being Disk space). "
        "Mac: only Battery / charger, Component failure, Driver reinstall (3 cases) and Slow reach the signal bar; VM: only Disk space, Slow and (with a handful of cases) Windows OS issue and Memory. Windows has a signal for all 8.\n")
    add("Old (Windows only, `docs/eda/orion/9_top5_per_issue.csv`, case/control Cohen's d of the strongest column, matched controls): Battery / charger event_netlat max d +0.72; Boot / power cat_network_outage_status d +0.28; Crash cat_system_crash_status d +0.42; "
        "Disk space cat_disk_capacity_status d +1.22; Driver reinstall first_seen_days_ago d -0.30; Freezing app_cisco_secure_client_cpu d +0.32; Slow app_cpu_rows d +0.24; Wi-Fi max_cpu_utilization d +0.39. "
        "A d of 0.2 corresponds to an AUC of 0.556. Those are single columns chosen from hundreds on a matched case/control sample; the AUCs here are family scores on all rows, so the two are not the same measure; they agree on the order (Disk space is the clearest, Boot / power, Freezing and Wi-Fi the weakest of the 8).\n")

    # ============================================================================================ 6
    add("## 6. The proposed issue set for ALL PCs\n")
    add("### 6.1 The criteria of the first analysis (quoted)\n")
    for k_, v_ in prop_set["criteria_quoted"].items():
        add(f"- **{k_}** {v_}")
    add("")
    add("The first analysis did not write down why the seven hardware issues were left out beyond DECISIONS.md 28A (\"the 7 hardware issues of the same file are excluded\"); their pattern is the one in the K3 column below: orders and states (replacement, offline), peripherals (monitor, network), a generic part list. "
        "K3 here is therefore a judgement, written per candidate in `p6_issue_set.py` (KIND) with its reason. K2 is applied to cases for train and validation (readings exist) and to tickets for test; live under 30 is flagged, not cut (as in T3b). K4: AUC >= 0.56 and >= 3 standard errors above 0.5 (see section 5).\n")
    add("### 6.2 Ranking of every candidate (ALL PCs, one row per issue: the proposed version when one exists)\n")
    A = T6[(T6["ptype"] == "ALL PCs") & (T6["version"] != "variant")].copy()
    keep_c = [c for c in A["candidate"] if not (A.set_index("candidate").loc[c, "version"] == "current rules" and any(A["candidate"].str.startswith(c + " (proposed")))]
    A = A[A["candidate"].isin(keep_c)].sort_values("rank mean of the three")
    rows = []
    for _, r in A.iterrows():
        rows.append({"rank (mean of 3)": F1(r["rank mean of the three"], 1), "issue": r["candidate"], "kind": r["kind"], "tickets": N(r["tickets_whole"]), "hours capped 30 d": N(r["hours_capped_30d"]),
                     "median h": F1(r["median_hours"], 2), "cases train / validation": f"{N(r['cases train'])} / {N(r['cases validation'])}",
                     "tickets test / live": f"{N(r['tickets test W37-W41'])} / {N(r['tickets live W42-W43'])}",
                     "best AUC (input)": f"{r['best_auc_within_class']:.3f} ({short(r['best_input'])})" if not pd.isna(r["best_auc_within_class"]) else "", "verdict": r["verdict"],
                     "reasons": r["verdict_reasons"] if isinstance(r["verdict_reasons"], str) else ""})
    add(md(pd.DataFrame(rows)) + "\n")
    add("Rank columns (by tickets, by capped hours, by best AUC) are in `p6_candidates_all_types.csv`. The rank puts process templates and country templates high (they are many tickets and many hours, and their AUC mostly reflects which country or site the PC is in: the hygiene family, "
        "present for few countries, scores 0.80-0.86 for the Mexico / Chile / Central America templates); that is why K3 comes before the rank.\n")
    add("### 6.3 The proposed set, and what changes against the current 8\n")
    cur8 = prop_set["current_8"]
    ps = [x["issue"] for x in prop_set["proposed_set"]]
    add(f"**Proposed set ({len(ps)} issues):** " + ", ".join(ps) + f". **Kept from the current 8:** {', '.join(prop_set['kept_from_current_8'])}. **Added:** {', '.join(prop_set['added_to_current_8']) or 'none'}. **Dropped:** {', '.join(prop_set['dropped_from_current_8']) or 'none'}.\n")
    rows = []
    for x in prop_set["proposed_set"]:
        rows.append({"issue": x["issue"], "rules": x["rules"], "tickets ALL PCs": N(x["tickets_all_pcs"]), "cases train / validation": f"{N(x['cases_train'])} / {N(x['cases_validation'])}", "tickets test / live": f"{N(x['tickets_test'])} / {N(x['tickets_live'])}",
                     "hours capped 30 d": N(x["hours_capped_30d"]), "median h": F1(x["median_hours"], 2), "best AUC (input)": f"{x['best_auc_within_class']:.3f} ({short(x['best_input'])})"})
    add(md(pd.DataFrame(rows)) + "\n")
    add("**Two of the added issues need a caution.** *Windows OS issue* (1,526 of its 1,585 tickets are Windows): the title rule fires mostly on the template 'APEX Windows ...' (917 tickets: Windows slow / low disk space / system freezing / missing icons), 43% of its tickets are already Slow / unresponsive, 14% Freezing, 13% Disk space: "
        "it adds a separate label for the same symptoms; the merge variant 'Slow, freezing or Windows OS' loses AUC (0.600) against the separate heads (Windows OS 0.639, Slow 0.622), so it stays separate in the proposal but could be mapped onto the performance issues instead. "
        "*Component failure* (generic category Hardware, subcategory Component Failure): before change C10, 35% of its Windows and Mac tickets are the hardware-standards refresh template; the proposed set uses the version after C10.\n")
    add("Watch list (kept out of the set; reason):\n")
    for x in prop_set["watch"]:
        add(f"- {x['issue']}: {x['reasons']}")
    add("")
    add("Out (process, template or state): " + ", ".join(prop_set["out"]) + ".\n")
    add("**Merged or split** (variants evaluated beside their parents, ALL PCs; not in the proposed set by themselves):\n")
    var = T6[(T6["version"] == "variant") & (T6["ptype"] == "ALL PCs")]
    rows = []
    for _, r in var.iterrows():
        rows.append({"variant": r["candidate"], "tickets": N(r["tickets_whole"]), "cases train / validation": f"{N(r['cases train'])} / {N(r['cases validation'])}",
                     "hours capped 30 d": N(r["hours_capped_30d"]), "best AUC (input)": f"{r['best_auc_within_class']:.3f} ({short(r['best_input'])})" if not pd.isna(r["best_auc_within_class"]) else ""})
    for par in ["Crash / blue screen / restart", "Slow / unresponsive", "Freezing / hanging", "Windows OS issue"]:
        q = T6[(T6["candidate"] == par) & (T6["ptype"] == "ALL PCs")].iloc[0]
        rows.append({"variant": f"(parent) {par}", "tickets": N(q["tickets_whole"]), "cases train / validation": f"{N(q['cases train'])} / {N(q['cases validation'])}", "hours capped 30 d": N(q["hours_capped_30d"]),
                     "best AUC (input)": f"{q['best_auc_within_class']:.3f} ({short(q['best_input'])})"})
    add(md(pd.DataFrame(rows)) + "\n")
    def vrow(prefix):
        return var[var["candidate"].str.startswith(prefix)].iloc[0]
    cs_, ca_, ms_, mo_ = vrow("Crash: system crash"), vrow("Crash: application crash"), vrow("Slow or freezing"), vrow("Slow, freezing or Windows OS")
    par = lambda n: T6[(T6["candidate"] == n) & (T6["ptype"] == "ALL PCs")].iloc[0]
    add(f"**Reading.** *Split Crash:* system crash / blue screen / restart reaches {cs_['best_auc_within_class']:.3f} ({N(cs_['cases train'])} / {N(cs_['cases validation'])} cases) and application crash {ca_['best_auc_within_class']:.3f} ({N(ca_['cases train'])} / {N(ca_['cases validation'])} cases) against "
        f"{par('Crash / blue screen / restart')['best_auc_within_class']:.3f} for the parent; both parts clear the 30-case floor, but a gain of 0.02 is under one standard error of a 137-case part (about 0.03), so no split is proposed (offered as an option; 705 of the 1,260 tickets name an application and fit the application-crash readings of the crash family). "
        f"*Merge Slow and Freezing:* {N(ms_['tickets_whole'])} tickets, {ms_['best_auc_within_class']:.3f} against {par('Slow / unresponsive')['best_auc_within_class']:.3f} and {par('Freezing / hanging')['best_auc_within_class']:.3f}: no gain, so no merge in the model; 44% of the Freezing tickets already fit Slow, so the two alert lists will show many of the same PCs (a merge is an option for the list, not for the model). "
        f"*Merge in Windows OS issue:* {mo_['best_auc_within_class']:.3f}, a loss against its own head ({par('Windows OS issue')['best_auc_within_class']:.3f}), so it stays separate. *Driver reinstall* is a Windows issue in practice (2,012 of its 2,053 tickets; 24 Mac, 17 VM): kept as one issue with the type flag, not split.\n")
    add("Overlap between issues in the set and the current 15 (tickets in both / share of the smaller; ALL PCs, proposed rules; pairs with 10%+ of the smaller):\n")
    o6 = ov6.copy()
    for c_ in ["tickets_a", "tickets_b", "tickets_in_both"]:
        o6[c_] = o6[c_].map(N)
    o6["share_of_the_smaller"] = o6["share_of_the_smaller"].map(P1)
    add(md(o6.head(18)) + "\n")
    add("### 6.4 Coverage: current 8 against the proposed set (P tickets, each ticket once, whole period; hours capped at 30 days)\n")
    sc6 = S6[(S6["block"] == "whole period") & S6["ptype"].isin(TY)]
    rows = []
    for sname in ["current 8 (current rules)", "current 8 (proposed rule changes)", "proposed set (current rules)", "proposed set (proposed rule changes)", "current 15 (current rules)"]:
        r = {"set": sname}
        for x in TY:
            q = sc6[(sc6["set"] == sname) & (sc6["ptype"] == x)].iloc[0]
            r[x] = f"{N(q['tickets'])} tickets ({P1(q['share_of_P_tickets'])} of P; {P1(q['share_of_current_15_tickets'])} of the 15); {N(q['hours_capped_30d'])} h ({P1(q['share_of_P_hours_capped'])} of P hours; {P1(q['share_of_current_15_hours_capped'])} of the 15's hours)"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("Per block (tickets / capped hours), ALL PCs:\n")
    rows = []
    for sname in ["current 8 (current rules)", "proposed set (current rules)", "proposed set (proposed rule changes)"]:
        r = {"set": sname}
        for b in C.BLOCKS + ["whole period"]:
            q = S6[(S6["set"] == sname) & (S6["ptype"] == "ALL PCs") & (S6["block"] == b)].iloc[0]
            r[b] = f"{N(q['tickets'])} / {N(q['hours_capped_30d'])}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("### 6.5 Is each issue valid for each PC type? (cases and best input by type)\n")
    add("An issue 'has enough cases' for a type when it has 30+ cases in train and in validation for that type. A model for ALL PCs still scores every type; the matrix shows where the issue is a Windows issue in practice.\n")
    rows = []
    for n in list(dict.fromkeys(bt6["issue"])):
        r = {"issue": n}
        for x in C.WORK:
            q = bt6[(bt6["issue"] == n) & (bt6["ptype"] == x)].iloc[0]
            r[x] = f"{N(q['cases train'])} / {N(q['cases validation'])} cases{'' if q['enough_cases (>=30 in train and validation)'] else ' (under floor)'}; " + (f"{q['best_auc_within_class']:.3f}{' signal' if q['signal'] else ''}" if not pd.isna(q["best_auc_within_class"]) else "no AUC")
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")

    # ============================================================================================ 7
    add("## 7. Inputs per PC type (as step 13)\n")
    add("Source: the 1,114 candidate inputs of `frame_v3b` (924 kept, 190 dropped for the Windows frame) read against the fill and window tables of section 1 with the frame's own rules (script `p7_inputs.py`, `p7_*.csv`). "
        "Status per type: **available** (10%+ of the eligible PCs of the type have a value in the window and the source has a value in all 21 weeks W16-W36), **recode** (a one-hot of Windows values that needs new columns for the type), **near-constant** (a flag present on under 1% of PC-weeks), "
        "**not available**. 'ALL PCs' in this table is the pooled figure, which follows Windows (the largest type); the table after it counts the kept inputs by how many of Windows, Mac and VM can fill them.\n")
    ig = inp_g[inp_g["ptype"].isin(TY)]
    rows = []
    for grp_ in ["CORE", "EVENTS", "NEW", "PROFILE", "PRESENCE", "HISTORY", "ALL GROUPS"]:
        for x in TY:
            q = ig[(ig["group"] == grp_) & (ig["ptype"] == x)].iloc[0]
            rows.append({"group": grp_, "PC type": x, "candidates": N(q["candidate_inputs"]), "kept (Windows frame)": N(q["frame_kept"]), "dropped": N(q["frame_dropped"]), "kept and available": N(q["kept_available"]),
                         "kept, recode": N(q["kept_recode"]), "kept, near-constant": N(q["kept_near_constant"]), "kept, not available": N(q["kept_not_available"]), "dropped for emptiness": N(q["dropped_for_emptiness"]), "...of them available here": N(q["dropped_for_emptiness_but_available_here"])})
    add(md(pd.DataFrame(rows)) + "\n")
    add("Kept inputs by how many PC types can fill them (Windows, Mac, VM), per source:\n")
    t = inp_x.copy()
    for c_ in t.columns[2:]:
        t[c_] = t[c_].map(N)
    add(md(t) + "\n")
    add("Per source family and type (kept inputs available / recode / not available + near-constant; dropped-for-emptiness inputs that this type could fill, after the +):\n")
    f_ = inp_f[inp_f["ptype"].isin(["Windows", "Mac", "VM"])]
    rows = []
    for fam in list(dict.fromkeys(inp_f["family"])):
        r = {"group": inp_f[inp_f["family"] == fam]["group"].iloc[0], "source": fam, "kept": N(inp_f[inp_f["family"] == fam]["frame_kept"].iloc[0]), "dropped": N(inp_f[inp_f["family"] == fam]["frame_dropped"].iloc[0])}
        for x in ["Windows", "Mac", "VM"]:
            q = f_[(f_["family"] == fam) & (f_["ptype"] == x)].iloc[0]
            r[x] = f"{N(q['kept_available'])} / {N(q['kept_recode'])} / {N(q['kept_not_available'] + q['kept_near_constant'] + q['kept_starts_late'])}; +{N(q['dropped_for_emptiness_but_available_here'])}"
        rows.append(r)
    add(md(pd.DataFrame(rows)) + "\n")
    add("**In plain words**\n")
    fk = inp_f[inp_f["ptype"].isin(["Windows", "Mac", "VM"])]
    lab = lambda share: "all" if share >= 0.99 else "none" if share < 0.01 else f"{100 * share:.0f}%"
    pat = {}
    for fam in list(dict.fromkeys(inp_f["family"])):
        q = fk[fk["family"] == fam]
        kept = int(q["frame_kept"].iloc[0])
        if kept == 0:
            pat.setdefault("no kept input (all dropped for the Windows frame)", []).append((fam, 0, int(q["frame_dropped"].iloc[0])))
            continue
        parts = []
        for x in ["Windows", "Mac", "VM"]:
            r_ = q[q["ptype"] == x].iloc[0]
            s_ = f"{x} {lab(r_['kept_available'] / kept)}"
            if r_["kept_recode"] > 0:
                s_ += f" (+{int(r_['kept_recode'])} after a recode)"
            parts.append(s_)
        pat.setdefault("; ".join(parts), []).append((fam, kept, int(q["frame_dropped"].iloc[0])))
    for key, fams in pat.items():
        add(f"- **Kept inputs a type can fill: {key}** ({sum(k for _, k, _ in fams)} kept inputs): " + ", ".join(f"{fam} {k}" + (f" ({dr} dropped)" if dr else "") for fam, k, dr in fams) + ".")
    mac_ok = int(ig[(ig["group"] == "ALL GROUPS") & (ig["ptype"] == "Mac")]["kept_available"].iloc[0])
    vm_ok = int(ig[(ig["group"] == "ALL GROUPS") & (ig["ptype"] == "VM")]["kept_available"].iloc[0])
    vm_re = int(ig[(ig["group"] == "ALL GROUPS") & (ig["ptype"] == "VM")]["kept_recode"].iloc[0])
    mac_re = int(ig[(ig["group"] == "ALL GROUPS") & (ig["ptype"] == "Mac")]["kept_recode"].iloc[0])
    add(f"- **Totals of the 924 kept inputs:** Windows {int(ig[(ig['group']=='ALL GROUPS')&(ig['ptype']=='Windows')]['kept_available'].iloc[0])} available; Mac {mac_ok} available + {mac_re} to recode; VM {vm_ok} available + {vm_re} to recode. "
        "The Mac figure (432) is the one MAC_CHECK_V1 found as an upper bound. The Wi-Fi inputs are all dropped for the Windows frame (wireless rows exist for ~3% of eligible PCs: wired PCs have none), so Wi-Fi has no kept input on any type; battery health is empty for VMs; "
        "the 100 application-presence flags are near-constant on Macs (about 3 of the 100 names per Mac PC-week against 79 on Windows).")
    add("")
    pr = pres.copy()
    pr["mean_names_present_of_100"] = pr["mean_names_present_of_100"].map(lambda v: F1(v, 1))
    for c_ in ["pc_weeks_with_a_row", "pc_weeks_under_10_names"]:
        pr[c_] = pr[c_].map(N)
    add("Application presence flags (the four weeks before the Saturdays W22, W27, W32, W36; `p7_presence_apps_summary.csv`):\n")
    add(md(pr) + "\n")
    add("Dropped inputs by reason, and whether another type could fill them (`p7_dropped_inputs_by_reason.csv`):\n")
    t = inp_r.copy()
    add(md(t) + "\n")
    add("Old (ISSUE_B2_INPUTS_PLAIN.md, the B2 frame): 937 kept / 176 dropped of 1,113 (CORE 117, EVENTS 146 / 1, NEW 563 / 173, PROFILE 62 / 2, HISTORY 49); frame_v3b: 924 kept / 190 dropped of 1,114, all measured on Windows PCs only. "
        "ALLPC_V1 built a unified 1,061-input frame (Windows 924 + PC-type flags + Mac-only inputs; missing values left to XGBoost). This table says which of the 924 each type can actually fill.\n")

    # ============================================================================================ 8
    add("## 8. Checks, files, how to rerun\n")
    chk = pd.concat([p2chk.assign(source="p2 funnel against FUNNEL_AND_HOURS.md").rename(columns={"this_run": "this run", "earlier_document": "earlier document"}),
                     p4chk.assign(source="p4 hours against FUNNEL_AND_HOURS.md section 2a").rename(columns={"tickets_this_run": "this run", "tickets_funnel_doc": "earlier document"})[["check", "this run", "earlier document", "equal", "source"]]], ignore_index=True)
    chk["this run"] = chk["this run"].map(lambda v: N(v) if isinstance(v, (int, float, np.integer, np.floating)) else v)
    chk["earlier document"] = chk["earlier document"].map(lambda v: N(v) if isinstance(v, (int, float, np.integer, np.floating)) else v)
    add(f"{int(chk['equal'].sum())} of {len(chk)} checks equal (tickets and hours of the registry-total rows; all 15 device-issue flags equal `P.parquet`, checked inside `p3_issues.py`):\n")
    add(md(chk[["check", "this run", "earlier document", "equal"]]) + "\n")
    add("Commands (project root, one process at a time): `p1_data.py` (4 min), `p2_tickets.py` (30 s), `p3_issues.py` (25 s), `p3b_proposal.py` (30 s), `p4_hours.py` (10 s), `p5_signals.py` (8 min), `p6_issue_set.py` (10 s), `p7_inputs.py` (15 s), `p8_render.py`; "
        "all with `.venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/<script>`. Scratch tables with ticket numbers and PC keys are in `results/allpc_eda_v1/_tmp/` (outside docs/ and reports/) and were deleted at the end.\n")
    (C.ROOT / "docs" / "build_log" / "ALLPC_EDA_V1.md").write_text("\n".join(L) + "\n")
    # README of the reports folder
    files = sorted(p.name for p in R.glob("*.csv"))
    readme = ["# reports/allpc_eda_v1", "", "Aggregate tables of the ALLPC_EDA_V1 check (counts, shares, hours, issue names, dictionary words; no PC name, serial, user name, ticket number or ticket text). Read `docs/build_log/ALLPC_EDA_V1.md` first.", ""]
    for f in files:
        readme.append(f"- `{f}`")
    (R / "README.md").write_text("\n".join(readme) + "\n")
    C.log(f"document written: {len(L)} blocks; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
