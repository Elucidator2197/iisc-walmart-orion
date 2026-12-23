"""Step 3: issues in P (from category, subcategory, CI class, title only), per-issue resolution time, weekly counts, split blocks.
Reads <scratch>/P.parquet (script 02). Rules: issue_rules.py. An issue is listed only if it has >= 50 tickets in P.
Run from the project root: python3 -I docs/eda/issues/scripts/03_issues.py <scratch_dir>"""
import os, re, sys
from collections import Counter
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import issue_rules

SCR = sys.argv[1]; OUT = "docs/eda/issues/"; MIN_N = 50; MIN_BLOCK = 30
P = pd.read_parquet(os.path.join(SCR, "P.parquet")).reset_index(drop=True)
NP = len(P)
cat = P["category"].fillna("").astype(str); sub = P["subcategory"].fillna("").astype(str); ci = P["u_ci_class_name"].fillna("").astype(str)
t = P["short_description"].fillna("").astype(str).str.lower()
rules = issue_rules.build(cat, sub, ci, t)
M = pd.DataFrame({r[0]: r[3] for r in rules})
fam = {r[0]: r[1] for r in rules}; txt = {r[0]: r[2] for r in rules}
counts = M.sum()
below = counts[counts < MIN_N].sort_values(ascending=False)
pd.DataFrame({"issue": below.index, "tickets": below.values, "rule": [txt[i] for i in below.index]}).to_csv(OUT + "T2c_rules_below_50_tickets_not_listed.csv", index=False)
keep = counts[counts >= MIN_N].sort_values(ascending=False).index.tolist()
M = M[keep]
P["res_days"] = (P["resolved"] - P["opened"]).dt.total_seconds() / 86400
P.loc[(P["res_days"] < 0) | (P["opened"] < "2026-01-01") | (P["resolved"] >= "2026-10-26"), "res_days"] = np.nan

# ---- issue table
rows = []
for i in keep:
    m = M[i]; s = P[m]
    cc = s["close_code"].fillna("(empty)").value_counts()
    rows.append(dict(issue=i, family=fam[i], rule=txt[i], tickets=int(m.sum()), pct_of_P=100 * m.sum() / NP, distinct_pcs=s["pc"].nunique(),
                     tickets_with_resolution_time=int(s["res_days"].notna().sum()), median_res_days=s["res_days"].median(), p75_res_days=s["res_days"].quantile(.75), p90_res_days=s["res_days"].quantile(.9),
                     most_common_close_code=cc.index[0], most_common_close_code_pct=100 * cc.iloc[0] / len(s)))
IT = pd.DataFrame(rows)
IT["rule_short"] = IT["rule"].str.replace("subcategory", "sub").str.replace("category", "cat").str.replace("title: ", "T: ").str.replace("CI class", "CI").str.replace(" or ", " / ").str.replace("; ", " ")
IT.insert(0, "rank", range(1, len(IT) + 1)); IT.to_csv(OUT + "T2_issue_table.csv", index=False)

# ---- overlaps
k = M.sum(axis=1)
dist = k.value_counts().sort_index().rename_axis("issues_per_ticket").reset_index(name="tickets"); dist["pct_of_P"] = 100 * dist["tickets"] / NP
dist.to_csv(OUT + "T2d_issues_per_ticket.csv", index=False)
X = M.to_numpy(dtype=np.int32); co = X.T @ X; names = list(M.columns)
pairs = [(names[a], names[b], int(co[a, b])) for a in range(len(names)) for b in range(a + 1, len(names)) if co[a, b] > 0]
pd.DataFrame(sorted(pairs, key=lambda x: -x[2])[:40], columns=["issue_a", "issue_b", "tickets_in_both"]).to_csv(OUT + "T2e_top_issue_pairs.csv", index=False)
fam_arr = np.array([fam[n] for n in names]); same_family = sum(c for a, b, c in pairs if fam[a] == fam[b]); all_pairs = sum(c for _, _, c in pairs)
pd.DataFrame([dict(item="tickets with 2 or more issues", value=int((k >= 2).sum())), dict(item="pct of P", value=100 * (k >= 2).mean()),
              dict(item="ticket-pairs of issues from the same family / all ticket-pairs", value=f"{same_family} / {all_pairs}"),
              dict(item="tickets in no issue", value=int((k == 0).sum())), dict(item="pct of P", value=100 * (k == 0).mean()),
              dict(item="total ticket-issue rows (sum of issue sizes)", value=int(k.sum()))]).to_csv(OUT + "T2f_overlap_summary.csv", index=False)

# ---- tickets in no issue: what they look like (only values with >= 50 tickets)
R0 = P[k == 0]
STOP = set("a an and are as at be but by for from has have i in into is it its me my no not of on or our please so that the their there this to up was we with you your can cannot need new via re also been will would issue issues problem problems request".split())
toks = lambda s: [x for x in re.findall(r"[a-z][a-z'/\-]*", str(s).lower()) if x not in STOP and len(x) > 1]
w, b = Counter(), Counter()
for s in R0["short_description"]:
    z = toks(s); w.update(set(z)); b.update(set(zip(z, z[1:])))
res_rows = [dict(kind="category | subcategory", value=v, tickets=int(n)) for v, n in (R0["category"].fillna("(empty)") + " | " + R0["subcategory"].fillna("(empty)")).value_counts().items() if n >= MIN_N][:30]
res_rows += [dict(kind="CI class", value=v, tickets=int(n)) for v, n in R0["u_ci_class_name"].fillna("(empty)").value_counts().items() if n >= MIN_N][:15]
res_rows += [dict(kind="title word", value=a, tickets=n) for a, n in w.most_common(300) if n >= MIN_N][:40]
res_rows += [dict(kind="title phrase", value=" ".join(a), tickets=n) for a, n in b.most_common(300) if n >= MIN_N][:40]
pd.DataFrame(res_rows).to_csv(OUT + "T2g_no_issue_tickets_profile.csv", index=False)

# ---- weekly counts
wk = P["wk"].astype(int)
W = pd.DataFrame({i: M[i].groupby(wk).sum().reindex(range(5, 44), fill_value=0) for i in keep}).T
W.columns = ["2026-W%02d" % c for c in W.columns]; W.insert(0, "issue", W.index); W.to_csv(OUT + "T3a_weekly_counts.csv", index=False)

# ---- splits
SPL = {"A": ((5, 31), (32, 36), (37, 41)), "B": ((5, 26), (27, 33), (34, 41)), "C": ((13, 31), (32, 36), (37, 41))}
LIVE = (42, 43)
inb = lambda r: wk.between(*r)
sp = []
for i in keep:
    m = M[i]; row = dict(issue=i, tickets=int(m.sum()))
    flags = []
    for sname, (tr, va, te) in SPL.items():
        for bname, r in (("train", tr), ("val", va), ("test", te)):
            n = int((m & inb(r)).sum()); row[f"{sname}_{bname}"] = n
            if n < MIN_BLOCK: flags.append(f"{sname}_{bname}")
    row["live_W42_W43"] = int((m & inb(LIVE)).sum())
    row["blocks_below_30"] = " ".join(flags); row["n_blocks_below_30"] = len(flags)
    row["live_below_30"] = row["live_W42_W43"] < MIN_BLOCK
    sp.append(row)
SP = pd.DataFrame(sp); SP.to_csv(OUT + "T3b_split_counts.csv", index=False)
pd.DataFrame([dict(split=s, block=bn, weeks=f"W{r[0]:02d}-W{r[1]:02d}", tickets_in_P=int(inb(r).sum())) for s, v in SPL.items() for bn, r in zip(("train", "val", "test"), v)] +
             [dict(split="live", block="live", weeks="W42-W43", tickets_in_P=int(inb(LIVE).sum()))]).to_csv(OUT + "T3c_split_definitions.csv", index=False)
pd.DataFrame([dict(issues_listed=len(keep), issues_with_any_block_below_30=int((SP.n_blocks_below_30 > 0).sum()),
                   **{f"split_{s}_issues_with_a_block_below_30": int(SP[[f"{s}_train", f"{s}_val", f"{s}_test"]].lt(MIN_BLOCK).any(axis=1).sum()) for s in SPL})]).to_csv(OUT + "T3d_split_flag_summary.csv", index=False)

# ---- charts
fig, ax = plt.subplots(figsize=(9, max(6, 0.22 * len(IT)))); d = IT.iloc[::-1]
ax.barh(d["issue"], d["tickets"], color="#4c78a8")
for y, v in enumerate(d["tickets"]): ax.text(v, y, f" {v:,}", va="center", fontsize=7)
ax.tick_params(axis="y", labelsize=7); ax.set_xlabel("tickets in P (a ticket counts under every issue it fits)"); ax.set_title("Tickets per issue")
ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(OUT + "C2_tickets_per_issue.png", dpi=160); plt.close(fig)
top8 = IT["issue"].head(8).tolist(); pal = ["#4c78a8", "#e8832a", "#2a9d8f", "#8e6bb0", "#c44e52", "#7f7f7f", "#b8a02f", "#3d8bcd"]
fig, ax = plt.subplots(figsize=(10, 5))
for j, n in enumerate(top8): ax.plot(range(5, 44), W.loc[n, W.columns[1:]].to_numpy(dtype=float), marker="o", ms=3, color=pal[j], label=n)
ax.set_xticks(range(5, 44)); ax.set_xticklabels([f"W{x:02d}" for x in range(5, 44)], rotation=90, fontsize=7)
ax.set_ylabel("tickets opened"); ax.set_title("Weekly tickets, 8 largest issues"); ax.legend(frameon=False, fontsize=7); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT + "C3_weekly_top8_issues.png", dpi=160); plt.close(fig)
print(len(keep), "issues;", "no issue:", int((k == 0).sum()), "multi:", int((k >= 2).sum()), "of", NP)
