"""Step 90 (item 9): signal check. No model, nothing tuned.
For each of the 8 issues and each Saturday W13-W41: cases = registry PCs (in_population) with a ticket of that issue opened in (S, S+14 days];
controls = PCs of group C (no P ticket in the horizon) on the same Saturday, same hardware model where possible, up to 5 per case
(matched by model in aggregate: per model, as many controls as 5 x its cases, then the shortfall from other models; fixed seed 7).
For every numeric column of telemetry and of the store d3_* tables, window summaries over days S-45 .. S-3: mean, maximum and trend (least-squares slope per day).
Per issue, column and summary: share of PCs with a value, median in each group, Cohen's d (cases minus controls, pooled SD, among PCs with a value; reported only with >= 30 PCs
with a value in both groups). Tables that start after the window (or only cover a few Saturdays) simply have fewer PCs with a value.
Raw detail tables (battery, SMART/hygiene, drivers, ...) are not included: they exist only from 25 Jul (W30), so a full 43-day window exists for 5 Saturdays only (W37-W41),
and only the 1-in-20 PC sample is available for them.
Run in the background: .venv/bin/python3 docs/eda/orion/scripts/90_signal_check.py"""
import sys, os, glob, time, traceback
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import cases
import numpy as np, pandas as pd

log("90_signal_check start; free disk %.1f GB" % check_disk())
con = connect()
rg = pd.read_parquet(SCR + "registry_groups.parquet", columns=["pc_key", "model", "in_population"])
U = rg[rg["in_population"]].drop_duplicates("pc_key").reset_index(drop=True)
Uset = set(U["pc_key"]); model = dict(zip(U["pc_key"], U["model"].fillna("(unknown)")))
tf = cases.ticket_flags(); tf = tf[tf["pc"].isin(Uset)]
sat = cases.saturdays()
rng = np.random.RandomState(7)
case_rows, ctrl_rows, build = [], [], []
for w, S in zip(sat["week"], sat["sat"]):
    h = tf[(tf["opened"] > S) & (tf["opened"] <= S + pd.Timedelta(days=cases.HORIZON))]
    ticketed = set(h["pc"])
    pool = U[~U["pc_key"].isin(ticketed)].copy(); pool["model"] = pool["model"].fillna("(unknown)")
    by_model = {m: g["pc_key"].to_numpy() for m, g in pool.groupby("model")}
    for i in cases.ISSUES:
        cs = h.loc[h[i], "pc"].unique()
        if len(cs) == 0:
            continue
        used, want = set(), {}
        for pc in cs:
            want[model[pc]] = want.get(model[pc], 0) + 5
        short = 0
        for m, k in want.items():
            arr = by_model.get(m, np.array([]))
            take = rng.choice(arr, size=min(k, len(arr)), replace=False) if len(arr) else np.array([])
            used.update(take.tolist()); short += k - len(take)
        n_same = len(used)
        if short > 0:
            rest = pool.loc[~pool["pc_key"].isin(used), "pc_key"].to_numpy()
            used.update(rng.choice(rest, size=min(short, len(rest)), replace=False).tolist())
        for pc in cs:
            case_rows.append((i, w, pc))
        for pc in used:
            ctrl_rows.append((i, w, pc))
        build.append(dict(issue=i, week=w, cases=len(cs), controls=len(used), controls_same_model=n_same, controls_per_case=len(used) / len(cs)))
B = pd.DataFrame(build)
B.to_csv(OUT + "9_case_control_counts_by_issue_saturday.csv", index=False)
cc = pd.DataFrame(case_rows, columns=["issue", "week", "pc"]); ct = pd.DataFrame(ctrl_rows, columns=["issue", "week", "pc"])
S9 = B.groupby("issue").agg(cases=("cases", "sum"), controls=("controls", "sum"), controls_same_model=("controls_same_model", "sum"), saturdays_with_cases=("week", "nunique")).reset_index()
S9["controls_per_case"] = S9["controls"] / S9["cases"]; S9["share_controls_same_model"] = S9["controls_same_model"] / S9["controls"]
S9.to_csv(OUT + "9_case_control_counts.csv", index=False)
log("cases/controls: " + S9[["issue", "cases", "controls"]].to_string(index=False).replace("\n", " | "))
pairs = pd.concat([cc.assign(role="case"), ct.assign(role="ctrl")])
pw = pairs.groupby(["week", "pc", "issue", "role"]).size().unstack(["role", "issue"], fill_value=0).gt(0)
pw.columns = [f"{r}__{i}" for r, i in pw.columns]
pw = pw.reset_index()
con.register("pairs_df", pw[["week", "pc"]].rename(columns={"pc": "pc_key"}))
con.execute("CREATE TABLE pairs AS SELECT * FROM pairs_df")
con.register("sat_df", sat); con.execute("CREATE TABLE satd AS SELECT week, CAST(sat AS DATE) AS s FROM sat_df")
log(f"pairs (Saturday, PC): {len(pw)}")

OUTPUT_TABLES = ("d3_predictions", "d3_remediation", "d3_targets")
res = []
tables = ["telemetry"] + sorted(d for d in os.listdir("data/store/fleet/extra") if d.startswith("d3_"))
for name in tables:
    cp = f"{SCR}parts/{name}/column_stats.csv"
    if not os.path.exists(cp) or name.startswith("d3_users_all"):
        continue
    cs = pd.read_csv(cp)
    cs = cs[(cs["kind"] == "numeric") & (~cs["all_empty"].astype(bool)) & (~cs["constant"].astype(bool))]
    if cs.empty:
        continue
    t0 = time.time(); check_disk(name)
    glb = "data/store/fleet/telemetry/*.parquet" if name == "telemetry" else f"data/store/fleet/extra/{name}/*.parquet"
    dexpr = "CAST(d.date AS DATE)" if name == "telemetry" else "CAST(d.day AS DATE)"
    cols = cs["column"].tolist(); text = dict(zip(cs["column"], cs["type"].str.contains("numeric text")))
    try:
        for k in range(0, len(cols), 20):
            ch = cols[k:k + 20]
            val = {c: (f"try_cast(d.{qi(c)} AS DOUBLE)" if text[c] else f"CAST(d.{qi(c)} AS DOUBLE)") for c in ch}
            sel = ", ".join(f"avg({val[c]}) AS {qi('mean__' + c)}, max({val[c]}) AS {qi('max__' + c)}, regr_slope({val[c]}, CAST({dexpr} - (x.s - {cases.WINDOW_LOOKBACK}) AS DOUBLE)) AS {qi('trend__' + c)}" for c in ch)
            df = con.execute(f"""SELECT p.week, p.pc_key, {sel} FROM pairs p JOIN satd x ON x.week = p.week
                                 JOIN {safe_parquet(glb)} d ON d.pc_key = p.pc_key AND {dexpr} BETWEEN x.s - {cases.WINDOW_LOOKBACK} AND x.s - {cases.GAP}
                                 GROUP BY 1, 2""").df()
            m = pw.rename(columns={"pc": "pc_key"}).merge(df, on=["week", "pc_key"], how="left")
            for i in cases.ISSUES:
                ic, ik = m[f"case__{i}"].to_numpy() if f"case__{i}" in m else None, m[f"ctrl__{i}"].to_numpy() if f"ctrl__{i}" in m else None
                if ic is None or ic.sum() == 0:
                    continue
                for stat in ("mean", "max", "trend"):
                    X = m[[f"{stat}__{c}" for c in ch]].to_numpy(dtype=float)
                    a, b = X[ic], X[ik]
                    na, nb = np.sum(~np.isnan(a), 0), np.sum(~np.isnan(b), 0)
                    with np.errstate(all="ignore"):
                        ma, mb = np.nanmean(a, 0), np.nanmean(b, 0)
                        va, vb = np.nanvar(a, 0, ddof=1), np.nanvar(b, 0, ddof=1)
                        sp = np.sqrt(((na - 1) * va + (nb - 1) * vb) / np.maximum(na + nb - 2, 1))
                        d_ = np.where((na >= 30) & (nb >= 30) & (sp > 0), (ma - mb) / sp, np.nan)
                        meda, medb = np.nanmedian(a, 0), np.nanmedian(b, 0)
                    for j, c in enumerate(ch):
                        res.append((i, name, c, stat, int(ic.sum()), int(ik.sum()), na[j] / ic.sum(), nb[j] / ik.sum(), meda[j], medb[j], ma[j], mb[j], sp[j], d_[j]))
        log(f"[{name}] {len(cols)} columns done in {time.time() - t0:.0f}s")
    except Exception as e:
        log(f"[{name}] FAILED {e!r}"); log(traceback.format_exc()[-700:])
R = pd.DataFrame(res, columns=["issue", "table", "column", "summary", "n_cases", "n_controls", "share_cases_with_value", "share_controls_with_value", "median_cases", "median_controls",
                               "mean_cases", "mean_controls", "pooled_sd", "cohens_d"])
R["table_kind"] = np.where(R["table"].str.startswith(OUTPUT_TABLES), "prediction / remediation / target output", "reading")
R.to_csv(OUT + "9_signal_all_columns.csv", index=False)
top = []
for kind_name, sub in (("all tables", R), ("readings only (no prediction / remediation outputs)", R[R["table_kind"] == "reading"])):
    for i, g in sub.dropna(subset=["cohens_d"]).groupby("issue"):
        g = g.assign(abs_d=g["cohens_d"].abs()).sort_values("abs_d", ascending=False).head(5)
        g.insert(0, "rank", range(1, len(g) + 1)); g.insert(0, "set", kind_name); top.append(g)
T = pd.concat(top); T.to_csv(OUT + "9_top5_per_issue.csv", index=False)
mx = R.dropna(subset=["cohens_d"]).assign(abs_d=lambda x: x["cohens_d"].abs()).groupby(["issue"]).agg(max_abs_d=("abs_d", "max")).reset_index()
mx2 = R[R["table_kind"] == "reading"].dropna(subset=["cohens_d"]).assign(abs_d=lambda x: x["cohens_d"].abs()).groupby("issue").agg(max_abs_d_readings=("abs_d", "max")).reset_index()
mx = mx.merge(mx2, on="issue", how="outer"); mx["no_column_above_0.2"] = mx["max_abs_d_readings"].fillna(0) < 0.2
mx.to_csv(OUT + "9_issues_with_no_signal.csv", index=False)
log("90_signal_check done; rows " + str(len(R)))
