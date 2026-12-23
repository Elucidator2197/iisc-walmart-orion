"""Part 1: how tickets were linked. Reads the scratchpad file of script 01 plus data/store/tickets (read only).
Run from the project root: python3 -I docs/eda/linked/scripts/02_part1_linking.py <scratch_dir>"""
import glob, json, os, sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SCR = sys.argv[1]; OUT = "docs/eda/linked/"; MIN_N = 50
d = pd.read_parquet(os.path.join(SCR, "rules_per_ticket.parquet"))
RULES = [("R1", "full name", "r1", "cmdb_ci (CI name) equals a registry PC name, salted-hash match, PC not ambiguous", "no"),
         ("R2", "short name", "r2", "cmdb_ci text before the first dot equals exactly one registry short host name", "no"),
         ("R3", "serial", "r3", "u_serial_number (not a junk value) belongs to exactly one registry machine", "no"),
         ("R4", "text name", "r4", "a PC name (>=6 chars, has a digit, unique in registry) found in short_description + description", "YES: free text")]
n = len(d)
fire = pd.DataFrame({r[0]: d[r[2]].notna() for r in RULES})
nfire = fire.sum(axis=1)
pcs = d[[r[2] for r in RULES]].astype(object)
def conflict(a, b): return d[a].notna() & d[b].notna() & (d[a] != d[b])
cols = [r[2] for r in RULES]
any_conf = pd.Series(False, index=d.index)
pair = []
for i in range(4):
    for j in range(i + 1, 4):
        c = conflict(cols[i], cols[j]); any_conf |= c
        both = d[cols[i]].notna() & d[cols[j]].notna()
        pair.append(dict(rule_a=RULES[i][0], rule_b=RULES[j][0], both_fire=int(both.sum()), same_pc=int((both & ~c).sum()), different_pc=int(c.sum())))
pd.DataFrame(pair).to_csv(OUT + "T1b_rule_pairs.csv", index=False)
rows = []
for k, (rid, name, c, what, free) in enumerate(RULES):
    f = fire[rid]
    cr = d["stored_rule"] == name
    confl = pd.Series(False, index=d.index)
    for o in cols:
        if o != c: confl |= conflict(c, o)
    rows.append(dict(order=k + 1, rule=rid, name_in_ticket_links=name, matches_on=what, free_text=free,
                     tickets_credited_in_ticket_links=int(cr.sum()),
                     fires_on_its_own_evaluation=int(f.sum()),
                     linked_by_it_alone=int((f & (nfire == 1)).sum()),
                     linked_by_it_and_at_least_one_other=int((f & (nfire > 1)).sum()),
                     tickets_where_it_points_to_a_different_pc_than_another_rule=int(confl.sum()),
                     credited_but_a_later_rule_disagrees=int((cr & confl).sum())))
rows.append(dict(order=0, rule="any", name_in_ticket_links="(all four rules)", matches_on="", free_text="",
                 tickets_credited_in_ticket_links=int(d["stored_pc"].notna().sum()), fires_on_its_own_evaluation=int((nfire > 0).sum()),
                 linked_by_it_alone=int((nfire == 1).sum()), linked_by_it_and_at_least_one_other=int((nfire > 1).sum()),
                 tickets_where_it_points_to_a_different_pc_than_another_rule=int(any_conf.sum()), credited_but_a_later_rule_disagrees=int((d["stored_pc"].notna() & any_conf).sum())))
T1 = pd.DataFrame(rows).sort_values("order"); T1.to_csv(OUT + "T1_rules.csv", index=False)
stop = pd.DataFrame([dict(stored_rule=k, tickets=int(v)) for k, v in d["stored_rule"].value_counts().items()])
stop["has_pc"] = stop["stored_rule"].isin([r[1] for r in RULES]); stop.to_csv(OUT + "T1c_ticket_links_rule_counts.csv", index=False)
# cascade replication check
casc_ok = int(((d["stored_pc"].notna()) == (d["r1"].notna() | (d["r1_stop"] != "ambiguous") & (d["r2"].notna() | ((d["r2_stop"] != "several") & (d["r3"].notna() | ((d["r3_stop"] != "several") & d["r4"].notna())))))).sum())
pd.DataFrame([dict(tickets=n, replication_agrees_linked_or_not=casc_ok)]).to_csv(OUT + "T1d_replication_check.csv", index=False)

# ---- ticket columns for the rest
cols_t = ["number", "state", "sys_updated_on", "category", "contact_type", "priority", "assignment_group", "linked", "link_match", "short_description", "opened_at_ts"]
t = pd.concat([pd.read_parquet(f, columns=cols_t) for f in sorted(glob.glob("data/store/tickets/2026-W*.parquet"))], ignore_index=True)
t = t.merge(d[["number", "week", "stored_pc", "stored_rule"]], on="number", how="left")
t["L1"] = t["stored_pc"].notna()
# 2 link rate per week
w = t.groupby("week").agg(tickets=("number", "size"), linked=("L1", "sum")).reset_index()
w["pct_linked"] = 100 * w["linked"] / w["tickets"]
for r in RULES: w[r[1].replace(" ", "_") + "_credited"] = w["week"].map(t[t.stored_rule == r[1]].groupby("week").size()).fillna(0).astype(int)
w.to_csv(OUT + "T2_link_rate_by_week.csv", index=False)
fig, ax = plt.subplots(figsize=(9, 4.5)); ax.plot(w["week"].str[-3:], w["pct_linked"], marker="o", color="#4c78a8")
ax.set_ylabel("% of tickets linked (ticket_links)"); ax.set_xlabel("ISO week opened (2026)"); ax.set_title("Link rate per week"); ax.spines[["top", "right"]].set_visible(False)
plt.xticks(rotation=90, fontsize=7); fig.tight_layout(); fig.savefig(OUT + "C1_link_rate_per_week.png", dpi=160); plt.close(fig)
# 3 flag vs ticket_links
ct = pd.crosstab(t["linked"].fillna(False).astype(bool), t["L1"]).stack().rename("tickets").reset_index()
ct.columns = ["ticket_table_linked_flag", "in_ticket_links", "tickets"]
ct["combination"] = [("both" if a and b else "flag only" if a else "link only" if b else "neither") for a, b in zip(ct.ticket_table_linked_flag, ct.in_ticket_links)]
ct.to_csv(OUT + "T3_flag_vs_ticket_links.csv", index=False)
fl = t.groupby([t["linked"].fillna(False).astype(bool), "link_match", "L1"]).size().rename("tickets").reset_index(); fl.to_csv(OUT + "T3b_flag_by_link_match.csv", index=False)
# 4 older versions
new = d.set_index("number")[["stored_pc", "stored_rule"]]
old_rows, xt = [], []
for name, f in (("data_old/fleet (earlier full-fleet build)", "_archive/data_old/fleet/ticket_links.parquet"), ("runs/2026-10-24_11f/replaced (before W34 fix)", "_archive/runs/2026-10-24_11f/replaced/fleet__ticket_links.parquet")):
    o = pd.read_parquet(f).drop_duplicates("number", keep="last").set_index("number")
    ol = o[o.pc_key_fleet.notna()]; ol_nocaller = ol[ol.link_fleet != "caller"]
    nl = new[new.stored_pc.notna()]
    for lab, oo in (("all old links", ol), ("old links without 'caller'", ol_nocaller)):
        ino, inn = set(oo.index), set(nl.index)
        both = ino & inn
        same = sum(1 for k in both if oo.at[k, "pc_key_fleet"] == nl.at[k, "stored_pc"]) if len(both) < 3_000_000 else -1
        old_rows.append(dict(old_file=name, which=lab, old_rows=len(o), old_linked=len(oo), old_pcs=oo.pc_key_fleet.nunique(), new_linked=len(nl), new_pcs=nl.stored_pc.nunique(),
                             in_both=len(both), same_pc_in_both=same, only_in_old=len(ino - inn), only_in_new=len(inn - ino),
                             old_numbers_not_in_new_table=len(set(o.index) - set(new.index))))
    j = o.join(new, how="left"); j["new_rule"] = j["stored_rule"].fillna("not in new table")
    x = pd.crosstab(j["link_fleet"], j["new_rule"]); x = x.stack().rename("tickets").reset_index(); x = x[x.tickets > 0]; x.insert(0, "old_file", name); xt.append(x)
pd.DataFrame(old_rows).to_csv(OUT + "T4_old_vs_new_links.csv", index=False); pd.concat(xt).rename(columns={"link_fleet": "old_rule", "new_rule": "new_rule"}).to_csv(OUT + "T4b_old_rule_vs_new_rule.csv", index=False)
# the 141,514 / 71,579 reconciliation
wk39 = d["week"] <= "2026-W39"
rec = [dict(item="rows in ticket_links (all weeks)", value=n), dict(item="rows with a rule other than none (4 PC rules + 2 no-PC)", value=int((d.stored_rule != "none").sum())),
       dict(item="of those, with a PC (L1)", value=int(d.stored_pc.notna().sum())), dict(item="of those, with NO PC (serial several machines + ambiguous machine)", value=int(((d.stored_rule != "none") & d.stored_pc.isna()).sum())),
       dict(item="L1 tickets W05-W39", value=int((d.stored_pc.notna() & wk39).sum())), dict(item="distinct PCs W05-W39", value=int(d.loc[wk39, "stored_pc"].nunique())),
       dict(item="distinct PCs W40-W43 only (new)", value=int(len(set(d.loc[~wk39, "stored_pc"].dropna()) - set(d.loc[wk39, "stored_pc"].dropna())))),
       dict(item="distinct PCs all weeks", value=int(d.stored_pc.nunique())), dict(item="tickets W05-W39 (all)", value=int(wk39.sum()))]
pd.DataFrame(rec).to_csv(OUT + "T4c_reconciliation_141514.csv", index=False)
# 5 typicality
tr = []
for col in ("category", "contact_type", "priority", "assignment_group"):
    for nm, m in (("linked", t.L1), ("not_linked", ~t.L1)):
        vc = t.loc[m, col].fillna("(empty)").value_counts()
        tr.append(pd.DataFrame({"column": col, "group": nm, "value": vc.index, "tickets": vc.values, "pct_of_group": 100 * vc.values / m.sum()}))
tr = pd.concat(tr)
tops = []
for (col, g), x in tr.groupby(["column", "group"]): tops.append(x.head(15).assign(rank=range(1, min(15, len(x)) + 1)))
tops = pd.concat(tops)
other = {"linked": tr[tr.group == "linked"].set_index(["column", "value"])["pct_of_group"], "not_linked": tr[tr.group == "not_linked"].set_index(["column", "value"])["pct_of_group"]}
tops["pct_in_other_group"] = [other["not_linked" if g == "linked" else "linked"].get((c, v), 0.0) for c, g, v in zip(tops.column, tops.group, tops.value)]
tops = tops[tops.tickets >= MIN_N]; tops.to_csv(OUT + "T5_linked_vs_not_linked_top15.csv", index=False)
# 6 W37
t["wkn"] = t["week"].str[-3:]
sub = t[t["week"].between("2026-W30", "2026-W43")]
st = pd.crosstab(sub["week"], sub["state"].fillna("(empty)"), normalize="index").mul(100).round(2).reset_index()
su = pd.to_datetime(sub["sys_updated_on"], errors="coerce")
agg = sub.assign(su=su).groupby("week").agg(tickets=("number", "size"), sys_updated_latest=("su", "max"), sys_updated_median=("su", "median"), sys_updated_p01=("su", lambda s: s.quantile(.01)))
agg["share_updated_before_2026-10-01"] = sub.assign(su=su).groupby("week")["su"].apply(lambda s: (s < "2026-10-01").mean())
agg["share_updated_before_2026-10-24"] = sub.assign(su=su).groupby("week")["su"].apply(lambda s: (s < "2026-10-24").mean())
agg.reset_index().merge(st, on="week").to_csv(OUT + "T6_state_and_updated_W30_W43.csv", index=False)
rs = json.load(open("data/store/tickets/_read_stats.json"))
pd.DataFrame([dict(week=k, **v) for k, v in rs.items() if "2026-W30" <= k <= "2026-W43"]).to_csv(OUT + "T6b_read_stats_W30_W43.csv", index=False)
# 7 sample
smp = []
for r in RULES:
    s = t[(t.stored_rule == r[1])]; s = s.sample(40, random_state=7)
    smp.append(pd.DataFrame({"number": s["number"], "rule": r[1], "title": s["short_description"]}))
pd.concat(smp).to_csv(OUT + "SAMPLE_LINK_CHECK.csv", index=False)
print("ok")
