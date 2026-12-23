"""Checks and worked examples for docs/build_log/ISSUE_B_EXPLAINED.md. Read only on every project file; writes only next to this script (parts_B.md, parts_C.md, facts.json).
Run from the project root: PYTHONPATH=src .venv/bin/python docs/build_log/ISSUE_B_EXPLAINED_scripts/explain_checks.py
No PC key, ticket number or text is written: tickets are shown by the first 8 characters of their salted id."""
import json
import os
from datetime import timedelta

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.issue_b import frame as FR
from ew.issue_b import measures as ME
from ew.issue_b import population

OUT = os.path.dirname(os.path.abspath(__file__)) + "/"
targets, _ = population.issues()
K = len(targets)
tcols = [f"t{i}" for i in range(K)]
P = population.load()
RV = FR.load_block("validation", "core", "raw")
rows_v = RV[["pc_key", "ref_day", "wk", "days", "weight", "label"] + tcols]
ranked = pd.read_csv(paths.get_reports_dir() / "issue_b" / "settings_ranked_with_reference_rules.csv")
jobs = ME.stored_jobs()
best = {a: ranked[(ranked["kind"] == "model") & (ranked["algorithm"] == a)].iloc[0] for a in ("random_forest", "xgboost", "logistic_regression")}
S = {}
for a, r in best.items():
    S[a] = ME.score_matrix(jobs[jobs["group"] == r["name"]], rows_v, targets)
facts = {"best_group": {a: r["setting"] for a, r in best.items()}}

# ---- validation tickets (same code as the report), plus the ones without a row
sats = {FR.ref_day(w) for w in range(FR.cfg()["blocks"]["validation"][0], FR.cfg()["blocks"]["validation"][1] + 1)}
t_all = P[P["any_target"]].copy()
t_all["day"] = pd.to_datetime(t_all["opened"]).dt.normalize()
t_all["sat"] = ME.saturday_on_or_before(t_all["day"])
t_all = t_all[t_all["sat"].isin(sats)].reset_index(drop=True)
t, cnt = ME.validation_tickets(P, rows_v)
t["tk8"] = t["tk"].str[:11]
t["lead"] = (t["day"] - (t["sat"] - timedelta(days=int(FR.cfg()["gap_days"])))).dt.days
t["dow"] = t["day"].dt.day_name()
rank = {a: ME.rank_from_scores(S[a], t["row"].to_numpy()) for a in S}
order = ME.train_order(P)
refs = ME.reference_scores(P, t, order)
rank.update({"rule_a": refs["reference_a_train_top3"], "rule_b": refs["reference_b_own_last3"], "rule_c": refs["reference_c_random3"]})
M = {a: ME.ticket_measures(rank[a], t) for a in rank}
tc = t[tcols].to_numpy(bool)
t["two_issues"] = tc.sum(1) >= 2
facts.update(counts=cnt, rows_validation=int(len(rows_v)), tickets_two_issues=int(t["two_issues"].sum()), top3_ties_at_boundary={})
for a in ("random_forest", "xgboost", "logistic_regression"):
    sub = np.sort(S[a][t["row"].to_numpy()], axis=1)[:, ::-1]
    facts["top3_ties_at_boundary"][a] = int((sub[:, 2] == sub[:, 3]).sum())

L_B, L_C = [], []
def md(df):
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join("" if (isinstance(v, float) and v != v) else (f"{v:.3f}" if isinstance(v, float) else str(v)) for v in r) + " |" for r in df.itertuples(index=False)]

# ---------------------------------------------------------------- B: five worked tickets (random forest best setting)
rf = "random_forest"
hit = M[rf]["top3"]
t["hit"] = hit
cand_single_hit = t[(~t["two_issues"]) & t["hit"]].sort_values("tk")
cand_single_miss = t[(~t["two_issues"]) & ~t["hit"]].sort_values("tk")
cand_two = t[t["two_issues"]].sort_values("tk")
pick = pd.concat([cand_single_hit.iloc[[0, 1]], cand_single_miss.iloc[[0, 1]], cand_two.iloc[[0]]])
rows_ex = []
for i, r in pick.iterrows():
    sc = S[rf][int(r["row"])]
    top3 = list(np.argsort(-sc, kind="mergesort")[:3])
    names = [targets[j] for j in np.flatnonzero(tc[i])]
    rows_ex.append({"ticket (salted id)": r["tk8"], "issue(s)": " + ".join(names), "opened on": f"{r['dow']} {r['day'].date()}", "Saturday row used": str(r["sat"].date()), "window end (Saturday - 3 days)": str((r["sat"] - timedelta(days=3)).date()),
                    "days from window end to opening": int(r["lead"]), "top 3 named": ", ".join(targets[j] for j in top3), "result": "hit" if r["hit"] else "miss", "resolution hours": round(float(r["res_hours"]), 1)})
    L_B.append(f"**Ticket {r['tk8']}** ({' + '.join(names)}): scores in the order of the 8 issues:")
    L_B.append("")
    L_B += md(pd.DataFrame([dict(zip(targets, [round(float(x), 3) for x in sc]))]))
    L_B.append("")
L_B = ["Scores are the random forest's (best setting) probabilities, one model per issue, in the order of the 8 issues.", ""] + md(pd.DataFrame(rows_ex)) + [""] + L_B

# ---------------------------------------------------------------- C1 once each
dup_tk = int(t["tk"].duplicated().sum())
dup_rowissue = int(t.duplicated(["tk"]).sum())
C1 = pd.DataFrame([{"validation tickets (P, target issue, latest Saturday W32-W36)": cnt["validation_tickets"], "with a row": cnt["tickets_with_a_row"], "scored (rows of the rank matrix)": len(t), "distinct ticket ids among scored": int(t["tk"].nunique()),
                    "duplicated ticket ids": dup_tk, "tickets whose (PC, Saturday) row appears for 2+ tickets": int(t.duplicated(["row"], keep=False).sum()), "score matrix rows with a missing score": int(np.isnan(S[rf][t["row"].to_numpy()]).any(1).sum())}])
L_C += ["### C1. Every validation ticket scored once", ""] + md(C1.T.reset_index().rename(columns={"index": "check", 0: "value"})) + [""]

# ---------------------------------------------------------------- C2 lead time
bands = pd.cut(t["lead"], [-100, 2, 5, 8, 100], labels=["0-2", "3-5", "6-8", "9+"])
t["band"] = bands
lt = []
for b, g in t.groupby("band", observed=False):
    lt.append({"lead band (days)": b, "tickets": len(g), **{f"{a} top-3 rate": (round(float(M[a]["top3"][g.index].mean()), 3) if len(g) else np.nan) for a in ("random_forest", "xgboost", "logistic_regression", "rule_a", "rule_b")}})
L_C += ["### C2. Lead time (days from the end of the input window to the ticket opening)", "", f"min {int(t['lead'].min())}, median {t['lead'].median():g}, max {int(t['lead'].max())}, mean {t['lead'].mean():.2f}.", ""] + md(pd.DataFrame(lt)) + [""]
L_C += ["By construction a ticket is scored on the latest Saturday on or before its opening, and the window ends 3 days before that Saturday: lead = 3 (Saturday) to 9 (Friday) days; the 0-2 band is empty.", ""]
facts["lead"] = {"min": int(t["lead"].min()), "median": float(t["lead"].median()), "max": int(t["lead"].max()), "by_band": {str(b): int(n) for b, n in t["band"].value_counts().items()}}
by_dow = t.groupby("dow").agg(tickets=("tk", "size")).reindex(["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]).reset_index()
by_dow["lead"] = [3, 4, 5, 6, 7, 8, 9]
by_dow["random_forest top-3"] = [round(float(M[rf]["top3"][t["dow"] == d].mean()), 3) if (t["dow"] == d).any() else np.nan for d in by_dow["dow"]]
L_C += ["By weekday of opening (one lead value each):", ""] + md(by_dow) + [""]

# ---------------------------------------------------------------- C3 hours sensitivity
h = t["res_hours"].to_numpy()
tot = float(h.sum())
top10 = float(np.sort(h)[::-1][:10].sum())
rows_h = []
for a in ("random_forest", "xgboost", "logistic_regression", "rule_a", "rule_b", "rule_c"):
    hit3 = M[a]["top3"]
    cap = np.minimum(h, 168.0)
    r = {"set": a, "hours saved (as reported)": round(float(h[hit3].sum()), 1), "share of all hours": round(float(h[hit3].sum() / tot), 3),
         "share with each ticket capped at 7 days": round(float(cap[hit3].sum() / cap.sum()), 3),
         "share, hit tickets with lead >= 3 days (all of them)": round(float(h[hit3 & (t['lead'].to_numpy() >= 3)].sum() / tot), 3),
         "share, hit tickets with lead >= 6 days": round(float(h[hit3 & (t['lead'].to_numpy() >= 6)].sum() / tot), 3),
         "share of tickets that are hits": round(float(hit3.mean()), 3)}
    rows_h.append(r)
tk10 = t.assign(h=h).sort_values("h", ascending=False).head(10)
L_C += ["### C3. Hours saved: sensitivity", "", f"All hours of the {len(t)} scored tickets: {tot:,.1f} h. The 10 longest tickets hold {top10:,.1f} h = {100 * top10 / tot:.1f}% of it (longest {h.max():,.0f} h = {h.max() / 24:.0f} days; {int((h > 168).sum())} tickets are over 7 days and hold {100 * (h[h > 168].sum()) / tot:.1f}% of the hours). "
        f"Capped at 7 days (168 h) the total is {np.minimum(h, 168).sum():,.1f} h.", ""] + md(pd.DataFrame(rows_h)) + [""]
top10_hits = pd.DataFrame({"rank by hours": range(1, 11), "hours": tk10["h"].round(1).to_numpy(), "issue(s)": [" + ".join(targets[j] for j in np.flatnonzero(tc[i])) for i in tk10.index],
                           **{f"{a} hit": ["yes" if M[a]["top3"][i] else "no" for i in tk10.index] for a in ("random_forest", "rule_b")}})
top10_hits["opened"] = [str(t.loc[i, "day"].date()) for i in tk10.index]
top10_hits["resolved"] = [str(pd.to_datetime(P.set_index("tk").loc[t.loc[i, "tk"], "resolved"]).date()) for i in tk10.index]
L_C += ["The 10 longest tickets (opened and resolved dates; " + str(tk10["pc"].nunique()) + " distinct PCs among them):", ""] + md(top10_hits) + [""]
ex = np.ones(len(t), bool)
ex[tk10.index] = False
rows_ex2 = [{"set": a, "share of all hours without the 10 longest tickets": round(float(h[M[a]["top3"] & ex].sum() / h[ex].sum()), 3)} for a in ("random_forest", "xgboost", "logistic_regression", "rule_a", "rule_b", "rule_c")]
L_C += ["Hours-saved share after taking the 10 longest tickets out of both the hits and the total:", ""] + md(pd.DataFrame(rows_ex2)) + [""]
facts["hours"] = {"total": tot, "top10": top10, "top10_share": top10 / tot, "rows": rows_h}

# ---------------------------------------------------------------- C4 leakage
con = duckdb.connect()
c = FR.cfg()
files = FR._files("telemetry")
# (a) recompute two inputs of 300 validation rows from the telemetry days up to the window end only
sample = RV.sample(300, random_state=7)
con.register("samp", sample[["pc_key", "ref_day"]].assign(ref_day=lambda d: pd.to_datetime(d["ref_day"]).dt.date))
q = f"""SELECT s.pc_key, s.ref_day, avg(CAST(t.disk_pct AS DOUBLE)) AS m_disk, arg_max(CAST(t.uptime AS DOUBLE), t.date) AS last_uptime, max(t.date) AS last_day
        FROM samp s JOIN read_parquet({files}) t ON t.pc_key = s.pc_key AND CAST(t.date AS DATE) BETWEEN s.ref_day - 3 - 42 AND s.ref_day - 3 GROUP BY 1, 2"""
rc = con.execute(q).df()
rc["ref_day"] = pd.to_datetime(rc["ref_day"])
m = sample.assign(ref_day=lambda d: pd.to_datetime(d["ref_day"])).merge(rc, on=["pc_key", "ref_day"], how="left")
ok_mean = np.isclose(m["disk_pct_mean"], m["m_disk"], atol=1e-3, equal_nan=True)
ok_last = np.isclose(m["uptime_last"], m["last_uptime"], atol=1e-3, equal_nan=True)
latest_ok = bool((pd.to_datetime(m["last_day"]).dt.normalize() <= (pd.to_datetime(m["ref_day"]) - timedelta(days=3))).all())
# (b) training label windows
tr = pd.read_parquet(FR.frame_dir() / "rows_train.parquet")
trk = tr[~tr["purged"]]
first_val_monday = FR.monday_after_block("train")
first_val_ticket = t_all["day"].min()
leak = pd.DataFrame([{"check": "stored disk_pct_mean equals the mean recomputed from days <= window end (300 validation rows)", "result": f"{int(ok_mean.sum())} of {len(m)} equal"},
                     {"check": "stored uptime_last equals the last reading recomputed from days <= window end", "result": f"{int(ok_last.sum())} of {len(m)} equal"},
                     {"check": "latest reading day used by the recomputation is <= window end", "result": str(latest_ok)},
                     {"check": "training rows kept (not purged)", "result": f"{len(trk):,}; last Saturday {trk['ref_day'].max().date()}; latest label-window end {trk['label_end'].max().date()}"},
                     {"check": "first Monday of the validation block", "result": str(first_val_monday.date())},
                     {"check": "kept training rows whose label window reaches that Monday", "result": str(int((trk['label_end'] >= first_val_monday).sum()))},
                     {"check": "earliest validation ticket opening day", "result": str(first_val_ticket.date())},
                     {"check": "latest day any training label looks at vs earliest validation ticket", "result": f"{trk['label_end'].max().date()} < {first_val_ticket.date()}: {bool(trk['label_end'].max() < first_val_ticket)}"}])
L_C += ["### C4. No leakage", ""] + md(leak) + [""]
# (c) the within-week scaling: fleet mean / SD of the ISO week that contains the window end uses days after the window end
keep = FR.keep_columns()["telemetry"]
rowsw = []
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
con.register("popk", reg[reg["in_population"]][["pc_key"]])
for w in range(32, 37):
    ref = FR.ref_day(w)
    end = ref - timedelta(days=3)
    mon = ref - timedelta(days=5)
    sel = ", ".join(f"avg(CAST({k} AS DOUBLE)) AS m_{k}, stddev_samp(CAST({k} AS DOUBLE)) AS s_{k}" for k in keep)
    full = con.execute(f"SELECT {sel} FROM read_parquet({files}) WHERE CAST(date AS DATE) BETWEEN DATE '{mon.date()}' AND DATE '{(mon + timedelta(days=6)).date()}' AND pc_key IN (SELECT pc_key FROM popk)").df().iloc[0]
    upto = con.execute(f"SELECT {sel} FROM read_parquet({files}) WHERE CAST(date AS DATE) BETWEEN DATE '{mon.date()}' AND DATE '{end.date()}' AND pc_key IN (SELECT pc_key FROM popk)").df().iloc[0]
    d = {k: abs(full[f"m_{k}"] - upto[f"m_{k}"]) / full[f"s_{k}"] for k in keep if full[f"s_{k}"] > 0}
    rowsw.append({"week": FR.week_label(w), "reference day": str(ref.date()), "window end": str(end.date()), "days of that week after the window end used by the scaling": (mon + timedelta(days=6) - end).days,
                  "largest shift of the weekly mean, in SDs": round(max(d.values()), 4), "reading": max(d, key=d.get),
                  "largest relative shift of the weekly SD": round(max(abs(full[f"s_{k}"] - upto[f"s_{k}"]) / full[f"s_{k}"] for k in keep if full[f"s_{k}"] > 0), 4)})
L_C += ["**Finding on the within-week scaling.** The fleet mean and SD of an ISO week (`frame.week_stats`, lines 173-181) are taken over the whole Monday-Sunday week, and the window ends on a Wednesday, so the last three window days (Mon-Wed) are scaled with a mean and SD that also include the Thursday-Sunday readings after the window end, the reference Saturday and the day after. These are fleet averages, not a PC's own readings, and they do not carry any ticket information; the size of the effect:", ""] + md(pd.DataFrame(rowsw)) + [""]
facts["scaling_leak"] = rowsw

# ---------------------------------------------------------------- C5 tickets without a row
reg2 = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population", "operating_system", "exclusion"])
nr = t_all.copy()
idx = pd.Series(np.arange(len(rows_v)), index=pd.MultiIndex.from_arrays([rows_v["pc_key"], pd.to_datetime(rows_v["ref_day"])]))
nr["row"] = idx.reindex(pd.MultiIndex.from_arrays([nr["pc"], nr["sat"]])).fillna(-1).astype(int).to_numpy()
nr = nr[nr["row"] < 0].copy()
nr = nr.merge(reg2, left_on="pc", right_on="pc_key", how="left")
nr["in_population"] = nr["in_population"].fillna(False).astype(bool)
con.register("nr_df", nr[["pc", "sat"]].drop_duplicates().assign(sat=lambda d: pd.to_datetime(d["sat"]).dt.date))
cov = con.execute(f"SELECT n.pc, n.sat, count(DISTINCT CAST(t.date AS DATE)) AS days FROM nr_df n LEFT JOIN read_parquet({files}) t ON t.pc_key = n.pc AND CAST(t.date AS DATE) BETWEEN n.sat - 3 - 42 AND n.sat - 3 GROUP BY 1, 2").df()
cov["sat"] = pd.to_datetime(cov["sat"])
nr = nr.merge(cov, on=["pc", "sat"], how="left")
nr["reason"] = np.where(~nr["in_population"], "PC not in the registry population", np.where(nr["days"] < 7, "fewer than 7 days with readings in the window", "other"))
nr["os"] = np.where(nr["operating_system"].fillna("").str.lower().str.startswith("mac"), "Mac", np.where(nr["exclusion"].fillna("").str.contains("virtual"), "virtual machine", np.where(nr["exclusion"].fillna("").str.contains("retired"), "retired", "other / not in registry")))
by_reason = nr.groupby("reason").size().rename("tickets").reset_index()
by_issue = pd.DataFrame({issue: nr[nr[f"t{i}"]].groupby("reason").size() for i, issue in enumerate(targets)}).fillna(0).astype(int).reset_index().rename(columns={"index": "reason"})
sub_np = nr[nr["reason"] == "PC not in the registry population"].groupby("os").size().rename("tickets").reset_index()
t["res_raw"] = t["tk"].map(P.set_index("tk")["res_hours"])
hrs = pd.DataFrame([{"group": "scored (with a row)", "tickets": len(t), "tickets with a resolution time": int(t["res_raw"].notna().sum()), "mean hours": round(float(t["res_raw"].mean()), 1), "median hours": round(float(t["res_raw"].median()), 1), "total hours": round(float(t["res_raw"].sum()), 0)},
                    {"group": "without a row", "tickets": len(nr), "tickets with a resolution time": int(nr["res_hours"].notna().sum()), "mean hours": round(float(nr["res_hours"].mean()), 1), "median hours": round(float(nr["res_hours"].median()), 1), "total hours": round(float(nr["res_hours"].sum()), 0)}])
iss_share = pd.DataFrame({"issue": targets, "scored tickets": [int(t[f"t{i}"].sum()) for i in range(K)], "tickets without a row": [int(nr[f"t{i}"].sum()) for i in range(K)]})
iss_share["share without a row"] = (iss_share["tickets without a row"] / (iss_share["scored tickets"] + iss_share["tickets without a row"])).round(3)
L_C += ["### C5. The tickets without a row", "", f"{len(nr)} tickets (EDA-consistent count: {cnt['tickets_without_a_row']}).", ""] + md(by_reason) + ["", "Of those outside the population:", ""] + md(sub_np) + ["", "By issue and reason (a two-issue ticket is counted under both issues):", ""] + md(by_issue) + ["", "Share without a row per issue:", ""] + md(iss_share) + ["", "Resolution hours (opened to resolved; means and medians use only tickets that have a resolved time):", ""] + md(hrs) + [""]
facts["no_row"] = {"by_reason": by_reason.set_index("reason")["tickets"].to_dict()}

# ---------------------------------------------------------------- C6 macro averages
def spec_rate(a, i):
    m_ = tc[:, i]
    return float(M[a]["top3"][m_].mean()) if False else float(np.mean((rank[a][:, i] < 3)[m_]))
macro = []
for a in ("random_forest", "xgboost", "logistic_regression", "rule_a", "rule_b", "rule_c"):
    spec = [float(np.mean((rank[a][tc[:, i], i] < 3))) for i in range(K)]
    either = [float(M[a]["top3"][tc[:, i]].mean()) for i in range(K)]
    macro.append({"set": a, "micro (all tickets, either issue)": round(float(M[a]["top3"].mean()), 3), "macro of issue-specific rates": round(float(np.mean(spec)), 3), "macro of either-issue rates": round(float(np.mean(either)), 3), **{targets[i].split(" /")[0]: round(spec[i], 3) for i in range(K)}})
share = pd.DataFrame({"issue": targets, "tickets of the issue": [int(tc[:, i].sum()) for i in range(K)], "share of the 1,345 tickets": [round(float(tc[:, i].mean()), 3) for i in range(K)]})
L_C += ["### C6. Macro average of the top-3 rate over the 8 issues", "", "Issue-specific rate = share of the issue's tickets for which that issue is among the 3 highest-scored (or named). Either-issue rate = share of the issue's tickets that are hits by the overall rule (either of its issues). Macro = plain mean of the 8 issue rates.", ""] + md(pd.DataFrame(macro)) + ["", "Tickets per issue used (a two-issue ticket is in both issues):", ""] + md(share) + [""]
facts["macro"] = macro

# ---------------------------------------------------------------- C7 Wi-Fi by week
wi = targets.index("Wi-Fi")
wrows = []
for w in range(32, 37):
    sat = FR.ref_day(w)
    g = (t["sat"] == sat).to_numpy() & tc[:, wi]
    wrows.append({"week of the Saturday row": FR.week_label(w), "Saturday": str(sat.date()), "Wi-Fi tickets scored": int(g.sum()),
                  **{f"{a} Wi-Fi named in top 3": (round(float(np.mean(rank[a][g, wi] < 3)), 3) if g.any() else np.nan) for a in ("random_forest", "xgboost", "logistic_regression", "rule_a", "rule_b")}})
L_C += ["### C7. Wi-Fi by validation week", ""] + md(pd.DataFrame(wrows)) + [""]
facts["wifi"] = wrows
tr_wifi = P[P["t" + str(wi)]]
facts["wifi_in_train_block_tickets"] = int(((ME.saturday_on_or_before(pd.to_datetime(tr_wifi["opened"]).dt.normalize())).isin({FR.ref_day(w) for w in range(22, 32)})).sum())

pt = P[P["any_target"]][["pc", "opened"] + tcols].copy()
pt["day"] = pd.to_datetime(pt["opened"]).dt.normalize()
rep = []
for i, issue in enumerate(targets):
    hist = pt[pt[f"t{i}"]].groupby("pc")["day"].min()
    sel = tc[:, i]
    first_day = t.loc[sel, "pc"].map(hist)
    rep.append({"issue": issue, "validation tickets": int(sel.sum()), "PC had an earlier ticket of the same issue before the Saturday": int((first_day < t.loc[sel, "sat"]).sum()),
                "share": round(float((first_day < t.loc[sel, "sat"]).mean()), 3)})
L_C += ["### C7b. How much of rule b comes from the PC's own history: repeat tickets", "", "Share of each issue's validation tickets whose PC already had a ticket of the same issue (anywhere in P) before the Saturday row. Rule b names the PC's own last issues first and fills the rest from rule a's three issues (Slow, Driver reinstall, Wi-Fi): its Wi-Fi success is mostly that fill, not history:", ""] + md(pd.DataFrame(rep)) + [""]
open(OUT + "parts_B.md", "w").write("\n".join(L_B) + "\n")
open(OUT + "parts_C.md", "w").write("\n".join(L_C) + "\n")
json.dump(facts, open(OUT + "facts.json", "w"), indent=1, default=str)
print(json.dumps({k: facts[k] for k in ("counts", "tickets_two_issues", "top3_ties_at_boundary", "lead", "hours")}, default=str)[:1500])
