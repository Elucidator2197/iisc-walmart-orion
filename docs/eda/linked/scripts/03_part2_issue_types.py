"""Part 2: issue types in L1 (tickets linked by ticket_links) and L2 (L1 where the PC has an Orion reading on a day before opened).
Read only. Run from the project root: python3 -I docs/eda/linked/scripts/03_part2_issue_types.py <scratch_dir>
Wording outputs only show words / phrases / titles that occur in >= 50 tickets (MIN_N)."""
import glob, os, re, sys, numpy as np, pandas as pd
from collections import Counter
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SCR = sys.argv[1]; OUT = "docs/eda/linked/"; MIN_N = 50; SEED = 7

# ------------------------------------------------------------------ load
FILES = sorted(glob.glob("data/store/tickets/2026-W*.parquet"))
CAT_COLS = ["category", "subcategory", "assignment_group", "u_ci_class_name", "close_code", "u_resolution_type", "affected_application", "contact_type", "issue_type", "resolution"]
PROFILE_ONLY = ["description", "close_notes", "cause", "u_possible_root_cause", "u_workaround", "business_service", "u_record_producer", "u_requested_item", "is_device_health"]
USE = ["number", "short_description", "opened_at", "resolved_at"] + CAT_COLS
links = pd.read_parquet("data/store/tickets/ticket_links.parquet").set_index("number")["pc_key_fleet"]
RAW_COLS = ["category", "subcategory", "short_description", "description", "close_code", "close_notes", "u_resolution_type", "assignment_group", "u_ci_class_name",
            "affected_application", "business_service", "cause", "u_possible_root_cause", "u_workaround", "u_record_producer", "u_requested_item", "contact_type", "issue_type", "resolution", "is_device_health"]
parts, l1parts, empties = [], [], {c: 0 for c in PROFILE_ONLY}
nrow = 0
for f in FILES:
    x = pd.read_parquet(f, columns=list(dict.fromkeys(USE + PROFILE_ONLY + RAW_COLS)))
    nrow += len(x)
    l1parts.append(x.loc[x["number"].map(links).notna(), RAW_COLS])
    for c in PROFILE_ONLY: empties[c] += int((x[c].isna() | (x[c].astype(str).str.strip() == "")).sum())
    parts.append(x[USE])
t = pd.concat(parts, ignore_index=True); del parts
t["pc"] = t["number"].map(links)
t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce"); t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
t["wk"] = t["opened"].dt.isocalendar().week.astype("Int64")
t["L1"] = t["pc"].notna()
# first Orion reading per PC (fleet telemetry)
first = None
for f in sorted(glob.glob("data/store/fleet/telemetry/*.parquet")):
    g = pd.read_parquet(f, columns=["pc_key", "date"]).groupby("pc_key")["date"].min()
    first = g if first is None else pd.concat([first, g]).groupby(level=0).min()
t["L2"] = t["L1"] & (t["pc"].map(first) < t["opened"].dt.normalize())
reg = pd.read_parquet("data/store/fleet/pcs.parquet").drop_duplicates("pc_key").set_index("pc_key")
L1 = t[t.L1].copy(); L2 = t[t.L2].copy()
N0, N1, N2 = len(t), len(L1), len(L2)
pd.DataFrame([dict(group="G0", tickets=N0), dict(group="L1", tickets=N1, pcs=L1.pc.nunique()), dict(group="L2", tickets=N2, pcs=L2.pc.nunique())]).to_csv(OUT + "P2_group_sizes.csv", index=False)

# ------------------------------------------------------------------ 8 columns that describe the problem
raw_cols = RAW_COLS
full_L1 = pd.concat(l1parts, ignore_index=True); del l1parts
src = {"issue_type": "project keyword rule (label v4), not a ServiceNow field", "resolution": "project keyword rule (label v4), not a ServiceNow field", "is_device_health": "project keyword rule (label v4), not a ServiceNow field"}
USED = {"category": "used (group rules, first)", "subcategory": "used (group rules, first)", "short_description": "used (title words; examples; word counts)", "close_code": "used (item 12 most common close code)"}
rows = []
for c in raw_cols:
    s1 = full_L1[c]; e1 = (s1.isna() | (s1.astype(str).str.strip() == "")).mean()
    if c in USE: s0 = t[c]; e0 = (s0.isna() | (s0.astype(str).str.strip() == "")).mean(); d0 = s0.nunique() if c in CAT_COLS or c == "short_description" else np.nan
    else: e0 = empties[c] / nrow; d0 = np.nan
    rows.append(dict(column=c, source=src.get(c, "ServiceNow field"), free_text=c in ("short_description", "description", "close_notes", "cause", "u_workaround", "u_possible_root_cause"),
                     share_empty_L1=round(e1, 4), distinct_L1=int(s1.nunique()), share_empty_G0=round(e0, 4), distinct_G0=d0, use=USED.get(c, "not used for grouping")))
pd.DataFrame(rows).to_csv(OUT + "P2_8_problem_columns.csv", index=False)

# ------------------------------------------------------------------ 9 category-type columns
t["cat_sub"] = t["category"].fillna("(empty)") + " | " + t["subcategory"].fillna("(empty)")
L1["cat_sub"] = t.loc[L1.index, "cat_sub"]; L2["cat_sub"] = t.loc[L2.index, "cat_sub"]
out = []
for c in ["category", "subcategory", "cat_sub", "assignment_group", "u_ci_class_name", "close_code", "u_resolution_type", "affected_application"]:
    g0 = t[c].fillna("(empty)").value_counts()
    g1 = L1.groupby(L1[c].fillna("(empty)")).agg(tickets_L1=("number", "size"), pcs_L1=("pc", "nunique")).sort_values("tickets_L1", ascending=False)
    g2 = L2[c].fillna("(empty)").value_counts()
    x = g1.head(20).copy(); x.insert(0, "column", c); x["value"] = x.index
    x["pct_of_L1"] = 100 * x.tickets_L1 / N1; x["tickets_G0"] = x["value"].map(g0).astype(int); x["pct_of_G0"] = 100 * x.tickets_G0 / N0
    x["tickets_L2"] = x["value"].map(g2).fillna(0).astype(int); x["pct_of_L2"] = 100 * x.tickets_L2 / N2
    out.append(x[x.tickets_L1 >= MIN_N])
pd.concat(out)[["column", "value", "tickets_L1", "pct_of_L1", "pcs_L1", "tickets_G0", "pct_of_G0", "tickets_L2", "pct_of_L2"]].to_csv(OUT + "P2_9_category_tops.csv", index=False)

# ------------------------------------------------------------------ 10 title words and phrases
STOP = set("a an and are as at be but by for from has have i in into is it its me my no not of on or our please so that the their there this to up was we with you your can cannot cant need needs help get got new via re fw fwd rd also been being will would unable issue issues problem problems request".split())
def toks(s): return [x for x in re.findall(r"[a-z][a-z'/\-]*", str(s).lower()) if x not in STOP and len(x) > 1]
def words(df, name):
    w, b = Counter(), Counter()
    for s in df["short_description"]:
        k = toks(s); w.update(set(k)); b.update(set(zip(k, k[1:])))
    ww = pd.DataFrame([(k, v) for k, v in w.most_common(400) if v >= MIN_N][:40], columns=["word", "tickets"]); ww.insert(0, "group", name)
    bb = pd.DataFrame([(" ".join(k), v) for k, v in b.most_common(400) if v >= MIN_N][:40], columns=["phrase", "tickets"]); bb.insert(0, "group", name)
    return ww, bb
a1, b1 = words(L1, "L1"); a2, b2 = words(L2, "L2")
pd.concat([a1, a2]).to_csv(OUT + "P2_10_title_words.csv", index=False); pd.concat([b1, b2]).to_csv(OUT + "P2_10_title_phrases.csv", index=False)

# ------------------------------------------------------------------ 11 issue groups (first matching rule wins)
def rx(*ws): return re.compile(r"(?<![a-z0-9])(?:" + "|".join(ws) + r")", re.I)
title = L1["short_description"].fillna("").str.lower(); cat = L1["category"].fillna(""); sub = L1["subcategory"].fillna("")
R = [
 ("Monitoring alerts", "category Monitoring, or subcategory Alert", (cat == "Monitoring") | (sub == "Alert"), "other"),
 ("Password / account access", "category Access (except subcategory VPN), or title: password, sspr, unlock, locked, login, account, 2-step, yubikey, permission, sign in", ((cat == "Access") & (sub != "VPN")) | title.str.contains(rx("password", "sspr", "unlock", "locked", "login", "log in", "sign in", "account", "2-step", "step verification", "yubikey", "permission", "mfa", "access"), regex=True), "unrelated"),
 ("VPN / VDI remote access", "category VDI, or subcategory VPN, or title: vpn, anyconnect, vdi, avd, citrix, remote desktop", (cat == "VDI") | (sub == "VPN") | title.str.contains(rx("vpn", "anyconnect", "vdi", "avd", "citrix", "remote desktop"), regex=True), "unrelated"),
 ("Printers and store peripherals", "category Printing, or title: printer, scanner, label, signature pad, debit, card reader, register", (cat == "Printing") | title.str.contains(rx("printer", "scanner", "label", "signature pad", "debit", "card reader", "register"), regex=True), "other"),
 ("Phone / mobile device", "category Mobile Device or Telephony, or title: phone, iphone, ipad, mobile, tablet", cat.isin(["Mobile Device", "Telephony"]) | title.str.contains(rx("phone", "iphone", "ipad", "mobile", "tablet"), regex=True), "unrelated"),
 ("Network connectivity", "category Network or Cabling, or title: wifi, network, internet, ethernet, connectivity, offline, adapter", cat.isin(["Network", "Cabling", "redes"]) | title.str.contains(rx("wifi", "wi-fi", "network", "internet", "ethernet", "connectivity", "offline", "adapter"), regex=True), "other"),
 ("How-to / knowledge", "subcategory Procedure, Process, User error or Works as designed, or title: how to, knowledge gap, instructions", sub.isin(["Procedure", "Process", "User error", "Works as designed"]) | title.str.contains(rx("how to", "how do", "knowledge gap", "instructions", "question"), regex=True), "unrelated"),
 ("Slowness, crash, boot, blue screen", "title: slow, freez/froze, hang, crash, blue screen, bsod, boot, not turning on, restart, reboot, performance; or subcategory Performance in Hardware", title.str.contains(rx("slow", "freez", "froze", "hang", "crash", "blue screen", "bsod", "boot", "won.t start", "not turning on", "restart", "reboot", "performance", "lent"), regex=True) | ((cat == "Hardware") & (sub == "Performance")), "device"),
 ("Disk, memory, battery, power", "category Storage, or title: disk, storage, memory, ram, battery, charger, power, ssd, hard drive, drive space", (cat == "Storage") | title.str.contains(rx("disk", "storage", "memory", "ram ", "battery", "charger", "power", "ssd", "hard drive", "drive space"), regex=True), "device"),
 ("Screen, keyboard, mouse, physical damage", "title: screen, display, monitor, keyboard, mouse, touchpad, trackpad, cracked, broken, damaged, camera, headset", title.str.contains(rx("screen", "display", "monitor", "keyboard", "mouse", "touchpad", "trackpad", "cracked", "broken", "damage", "camera", "headset"), regex=True), "device"),
 ("Other hardware (replacement, maintenance)", "category Hardware, End user equipment, end_use_equipment or Store equipment (not caught above); includes whole-unit replacement titles", cat.isin(["Hardware", "End user equipment", "end_use_equipment", "Store equipment"]), "other"),
 ("Software / application", "category Application, or title: install, software, license, outlook, teams, office, application, error", (cat == "Application") | title.str.contains(rx("install", "software", "license", "outlook", "teams", "office", "application", "error"), regex=True), "unrelated"),
]
grp = pd.Series("Other (no group)", index=L1.index); done = pd.Series(False, index=L1.index)
rule_text = {}
for name, text, m, lab in R:
    take = m & ~done; grp[take] = name; done |= take; rule_text[name] = text
L1["grp"] = grp; t.loc[L1.index, "grp"] = grp; L2["grp"] = grp.loc[L2.index]
SCRUB = re.compile(r"\S*\d\S*|\S+@\S+")
def scrub(s): return re.sub(r"\s+", " ", SCRUB.sub("<id>", str(s).lower())).strip()
L1["title_scrubbed"] = L1["short_description"].map(scrub)
LAB = {"device": "looks like the device itself", "unrelated": "looks unrelated", "other": "in neither list (not decided)"}
lab_of = {n: LAB[l] for n, _, _, l in R}; lab_of["Other (no group)"] = "no group"
res_days = (L1["resolved"] - L1["opened"]).dt.total_seconds() / 86400; res_days = res_days.where((res_days >= 0) & (L1["opened"] >= "2026-01-01") & (L1["resolved"] < "2026-10-26"))
L1["res_days"] = res_days
G = []
for name in [r[0] for r in R] + ["Other (no group)"]:
    s = L1[L1.grp == name]; s2 = L2[L2.grp == name]
    ex = s["title_scrubbed"].value_counts(); ex = ex[ex >= MIN_N].head(3)
    G.append(dict(group=name, rule=rule_text.get(name, "none of the rules above"), label=lab_of[name], tickets=len(s), pct_of_L1=100 * len(s) / N1, distinct_pcs=s.pc.nunique(),
                  tickets_L2=len(s2), pct_of_L2=100 * len(s2) / N2, distinct_pcs_L2=s2.pc.nunique(),
                  median_res_days=s.res_days.median(), p75_res_days=s.res_days.quantile(.75), p90_res_days=s.res_days.quantile(.9),
                  example_titles=" || ".join(f"{k} (n={v})" for k, v in ex.items()) or "(no title occurs in >=50 tickets)"))
GT = pd.DataFrame(G); GT.to_csv(OUT + "P2_11_issue_groups.csv", index=False)
lc = GT.groupby("label").agg(tickets=("tickets", "sum"), groups=("group", "count")).reset_index(); lc["pct_of_L1"] = 100 * lc.tickets / N1
lc.to_csv(OUT + "P2_13_device_vs_unrelated_labels.csv", index=False)
# keyword hits: device-word anywhere in title, whatever the group (for context)
dev_rx = rx("disk", "battery", "memory", "slow", "crash", "blue screen", "bsod", "screen", "keyboard", "adapter", "freez")
pd.DataFrame([dict(item="L1 tickets with a device-list word anywhere in the title", tickets=int(L1.title_scrubbed.str.contains(dev_rx, regex=True).sum()))]).to_csv(OUT + "P2_13b_device_word_anywhere.csv", index=False)

# ------------------------------------------------------------------ 12 top 6
top6 = GT[GT.group != "Other (no group)"].sort_values("tickets", ascending=False).head(6)["group"].tolist()
D, W, M = [], [], []
for name in top6:
    s = L1[L1.grp == name].sort_values("opened")
    per = s.groupby("pc").size(); multi = per[per > 1]
    gaps = s[s.pc.isin(multi.index)].groupby("pc")["opened"].diff().dt.total_seconds().div(86400).dropna()
    cc = s["close_code"].fillna("(empty)").value_counts()
    D.append(dict(group=name, tickets=len(s), pct_of_L1=100 * len(s) / N1, distinct_pcs=s.pc.nunique(), pcs_with_more_than_one=len(multi), pct_pcs_with_more_than_one=100 * len(multi) / s.pc.nunique(),
                  median_days_between_tickets_same_pc=gaps.median(), median_res_days=s.res_days.median(), p75_res_days=s.res_days.quantile(.75), p90_res_days=s.res_days.quantile(.9),
                  most_common_close_code=cc.index[0], most_common_close_code_share=100 * cc.iloc[0] / len(s)))
    wk = s[s.opened.dt.isocalendar().year == 2026].groupby(s.opened.dt.isocalendar().week).size().reindex(range(5, 44), fill_value=0)
    W.append(pd.DataFrame({"group": name, "week": [f"2026-W{k:02d}" for k in wk.index], "tickets": wk.values}))
    for col in ("model", "chassis_type"):
        mm = s.assign(v=s.pc.map(reg[col])).groupby("v").agg(tickets=("number", "size"), pcs=("pc", "nunique")).sort_values("tickets", ascending=False)
        mm = mm[mm.tickets >= MIN_N].head(5).reset_index().rename(columns={"v": "value"}); mm.insert(0, "column", col); mm.insert(0, "group", name); M.append(mm)
pd.DataFrame(D).to_csv(OUT + "P2_12_top6_detail.csv", index=False); Wd = pd.concat(W); Wd.to_csv(OUT + "P2_12_top6_weekly.csv", index=False); pd.concat(M).to_csv(OUT + "P2_12_top6_models.csv", index=False)
cc_all = []
for name in top6:
    s = L1[L1.grp == name]; v = s["close_code"].fillna("(empty)").value_counts().head(5); cc_all.append(pd.DataFrame({"group": name, "close_code": v.index, "tickets": v.values}))
pd.concat(cc_all).to_csv(OUT + "P2_12_top6_close_codes.csv", index=False)

# ------------------------------------------------------------------ 14 sample
smp = [L1[L1.grp == n].sample(30, random_state=SEED) for n in top6]
pd.concat([pd.DataFrame({"number": x["number"], "group": x["grp"], "title": x["short_description"]}) for x in smp]).to_csv(OUT + "SAMPLE_FOR_CHECK.csv", index=False)

# ------------------------------------------------------------------ charts
pal = ["#4c78a8", "#e8832a", "#2a9d8f", "#8e6bb0", "#c44e52", "#7f7f7f"]
g = GT.sort_values("tickets"); fig, ax = plt.subplots(figsize=(9, 5.2))
ax.barh(g.group, g.tickets, color=[{"looks like the device itself": "#2a9d8f", "looks unrelated": "#8e6bb0"}.get(l, "#9aa5b1") for l in g.label])
for i, v in enumerate(g.tickets): ax.text(v, i, f" {v:,}", va="center", fontsize=8)
ax.set_xlabel("L1 tickets"); ax.set_title("Issue groups in linked tickets (L1)"); ax.spines[["top", "right"]].set_visible(False)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color="#2a9d8f", label="looks like the device itself"), Patch(color="#8e6bb0", label="looks unrelated"), Patch(color="#9aa5b1", label="in neither list / other")], frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(OUT + "C2_issue_group_counts.png", dpi=160); plt.close(fig)
fig, ax = plt.subplots(figsize=(10, 5))
for i, n in enumerate(top6):
    x = Wd[Wd.group == n]; ax.plot(x.week.str[-3:], x.tickets, marker="o", ms=3, color=pal[i], label=n)
ax.set_ylabel("L1 tickets opened"); ax.set_xlabel("ISO week opened (2026)"); ax.set_title("Weekly tickets, top 6 issue groups"); plt.xticks(rotation=90, fontsize=7)
ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(OUT + "C3_weekly_top6_groups.png", dpi=160); plt.close(fig)
print("ok", N0, N1, N2)
