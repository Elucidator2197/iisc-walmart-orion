"""24-E part 4: readings behind the predicted tickets (validation, 1% list).

(1) Reasons: the saved TreeSHAP reasons of every alert (results/explain_v1/why_direct.parquet, weekly A4 boosters of the fleet lists; one row per alerted PC-Saturday, reasons for the issue the list names). A ticket is
    counted when the alert of its PC on its list Saturday has at least one of its top-3 reasons in a reading family (not PROFILE, PRESENCE = installed software and drivers, HISTORY).
(2) Unusual: the daily readings of the 12 rows of Table 3.5 (NORMALS_23T; unusual = 95th percentile, 5th for free disk, free disk share, performance score, network adapters, battery health) in the 7 days S-7 .. S-1.
    'A daily value beyond unusual' = at least one of the 7 daily values is above (or below) the unusual value; 'a 7-day mean beyond unusual' = the 23-T statistic itself (mean of the days with a value, 4 or more days).
Only validation days 1 Aug - 4 Sep are read (daily files of ISO weeks 30-36). Read-only. Output: reports/e2e_24e/readings_*.csv.
"""
import os
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))
from ew.dashboard import settings as DS  # noqa: E402
from ew.frame_v3b import features as FE  # noqa: E402

WORK = ROOT / "reports" / "e2e_24e" / "_work"
OUT = ROOT / "reports" / "e2e_24e"
ISS = list(DS.ISSUES)
READ_GROUPS_EXCLUDED = {"PROFILE", "PRESENCE", "HISTORY"}
SATS = [pd.Timestamp.fromisocalendar(2026, w, 6) for w in range(32, 37)]
D0, D1 = SATS[0] - pd.Timedelta(days=7), SATS[-1] - pd.Timedelta(days=1)
NDAY = (D1 - D0).days + 1
assert D0 == pd.Timestamp("2026-08-01") and D1 == pd.Timestamp("2026-09-04")

X = pd.read_parquet(WORK / "val_tickets.parquet")
L = np.load(WORK / "val_lists5.npz")
nsc = [int(L[f"n_{i}"][0]) for i in range(5)]
# ---- the alerts of the 1% and 5% lists as rebuilt from the saved scores (same lists as the 341 / 561)
al = []
for w in range(5):
    nl5 = int(round(0.05 * nsc[w])); nl1 = int(round(0.01 * nsc[w]))
    al.append(pd.DataFrame({"wi": w, "pc": L[f"keys_{w}"][:nl5], "rank": L[f"rank_{w}"][:nl5], "named": L[f"top3_{w}"][:nl5, 0], "in1": np.arange(nl5) < nl1, "day": pd.Timestamp(str(L[f"sat_{w}"][0]))}))
al = pd.concat(al, ignore_index=True)
why = pd.read_parquet(ROOT / "results/explain_v1/why_direct.parquet", columns=["source", "day", "pc_key", "issue", "in_1pct", "in_5pct", "reason1_group", "reason2_group", "reason3_group"])
why = why[why["source"] == "alert"].rename(columns={"pc_key": "pc"})
m = al.merge(why, on=["day", "pc"], how="outer", indicator=True)
chk = dict(alerts_rebuilt=len(al), alerts_saved_reasons=len(why), both=int((m["_merge"] == "both").sum()), only_rebuilt=int((m["_merge"] == "left_only").sum()), only_saved=int((m["_merge"] == "right_only").sum()))
b = m[m["_merge"] == "both"]
chk["same_named_issue"] = int((b["named"] == b["issue"]).sum())
chk["in1_agrees"] = int((b["in1"] == b["in_1pct"]).sum())
chk["in1_rebuilt"], chk["in1_saved"] = int(al["in1"].sum()), int(why["in_1pct"].sum())
print(chk)
al = al.merge(why[["day", "pc", "issue", "reason1_group", "reason2_group", "reason3_group"]], on=["day", "pc"], how="left")
al["reason_reading"] = ~(al[["reason1_group", "reason2_group", "reason3_group"]].isin(list(READ_GROUPS_EXCLUDED))).all(axis=1)
al.loc[al["issue"].isna(), "reason_reading"] = np.nan

# ---- unusual values (Table 3.5, run 1)
N = pd.read_csv(ROOT / "reports/normals_23t/table_3_5_normals_run1.csv")
UN = {r["key"]: (float(r["unusual"]), r["worse"]) for _, r in N.iterrows()}
NAME = {r["key"]: r["reading"] for _, r in N.iterrows()}
print({k: v for k, v in UN.items()})

# ---- daily readings of the alerted PCs of the 1% list
a1 = al[al["in1"]]
need = np.unique(a1["pc"].to_numpy())
pc_index = pd.Index(need)
con = duckdb.connect()
con.execute("SET threads=2; SET memory_limit='4GB'; SET preserve_insertion_order=false")
con.register("pcs_df", pd.DataFrame({"pc_key": need}))
con.execute("CREATE TEMP TABLE pcs AS SELECT * FROM pcs_df")
SP = FE.specs()
SOURCES = {"telemetry": ["perf_score", "cpu_util", "cpu_kernel", "mem_util", "disk_pct", "disk_free", "uptime", "event_total", "crash_count"],
           "system_events": ["evid_41"], "drverr": ["de_error_rows"], "netadapter": ["adapters"], "battery": ["bat_health_pct"]}
FIRST_W, LAST_W = 30, 36


def read(spec_name, cols):
    sp = SP[spec_name]
    files = [f for f in sp.files() if os.path.basename(f).startswith("2026-W") and FIRST_W <= int(os.path.basename(f)[6:8]) <= LAST_W]
    assert files and all(int(os.path.basename(f)[6:8]) <= LAST_W for f in files)
    parts = []
    c2 = duckdb.connect()
    for f in files:
        names = {r[0] for r in c2.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()}
        dc = "date" if "date" in names else "day"
        have = [x for x in cols if x in names]
        sel = ", ".join(FE.num('t."' + x + '"', x) + f' AS "{x}"' for x in have)
        parts.append(f"SELECT t.pc_key, CAST(t.{dc} AS DATE) AS day, {sel} FROM read_parquet('{f}') t JOIN pcs p USING (pc_key) WHERE CAST(t.{dc} AS DATE) BETWEEN DATE '{D0.date()}' AND DATE '{D1.date()}'")
    c2.close()
    agg = ", ".join(f'max("{x}") AS "{x}"' for x in cols)
    df = con.execute(f"SELECT pc_key, day, {agg} FROM ({' UNION ALL BY NAME '.join(parts)}) GROUP BY pc_key, day").df()
    i = pc_index.get_indexer(df["pc_key"])
    o = (pd.to_datetime(df["day"]) - D0).dt.days.to_numpy()
    assert (i >= 0).all() and (o >= 0).all() and (o < NDAY).all()
    out = {}
    for x in cols:
        A = np.full((len(pc_index), NDAY), np.nan)
        A[i, o] = df[x].to_numpy(dtype=np.float64)
        out[x] = A
    print(f"read {spec_name}: {len(files)} files, {len(df):,} PC-days", flush=True)
    return out


DAILY = {}
for sn, cols in SOURCES.items():
    DAILY.update(read(sn, cols))
DAILY["disk_free_pct"] = 100.0 - DAILY["disk_pct"]

# ---- per alert: any daily value beyond unusual, and the 7-day mean beyond unusual
row_of = pc_index.get_indexer(a1["pc"])
off = ((a1["day"] - D0).dt.days.to_numpy() - 7)             # first day index of S-7
any_daily = np.zeros(len(a1), bool); any_mean = np.zeros(len(a1), bool)
per_reading_daily = {k: np.zeros(len(a1), bool) for k in UN}
per_reading_mean = {k: np.zeros(len(a1), bool) for k in UN}
for k, (u, worse) in UN.items():
    A = DAILY[k]
    for j in range(len(a1)):
        v = A[row_of[j], off[j]: off[j] + 7]
        ok = ~np.isnan(v)
        if not ok.any():
            continue
        beyond = (v[ok] > u).any() if worse == "higher" else (v[ok] < u).any()
        per_reading_daily[k][j] = beyond
        if ok.sum() >= 4:
            mu = v[ok].mean()
            per_reading_mean[k][j] = (mu > u) if worse == "higher" else (mu < u)
for k in UN:
    any_daily |= per_reading_daily[k]; any_mean |= per_reading_mean[k]
a1 = a1.assign(any_daily_beyond=any_daily, any_mean_beyond=any_mean)
for k in UN:
    a1[f"d_{k}"] = per_reading_daily[k]

# ---- the predicted tickets of the 1% list
P = X[X["pred_1.0"] & X["scor"]].copy()
P["day"] = P["s"]
P = P.merge(a1[["day", "pc", "issue", "named", "reason_reading", "any_daily_beyond", "any_mean_beyond"]], on=["day", "pc"], how="left")
assert len(P) == 341 and P["reason_reading"].notna().all(), (len(P), int(P["reason_reading"].isna().sum()))
P["alert_issue"] = P["named"].astype(int)
P["ticket_issue"] = P["matched"].astype(int)
P["reason_reading"] = P["reason_reading"].astype(bool)


def by(col):
    rows = []
    for i, nm in enumerate(ISS):
        g = P[P[col] == i]
        if len(g):
            rows.append(dict(issue=nm, predicted_tickets=len(g), reading_among_top3_reasons=int(g["reason_reading"].sum()), daily_value_beyond_unusual=int(g["any_daily_beyond"].sum()),
                             mean_beyond_unusual=int(g["any_mean_beyond"].sum()), both_reasons_and_beyond=int((g["reason_reading"] & g["any_daily_beyond"]).sum())))
    g = P
    rows.append(dict(issue="TOTAL", predicted_tickets=len(g), reading_among_top3_reasons=int(g["reason_reading"].sum()), daily_value_beyond_unusual=int(g["any_daily_beyond"].sum()),
                     mean_beyond_unusual=int(g["any_mean_beyond"].sum()), both_reasons_and_beyond=int((g["reason_reading"] & g["any_daily_beyond"]).sum())))
    return pd.DataFrame(rows)


by_alert = by("alert_issue"); by_ticket = by("ticket_issue")
by_alert.to_csv(OUT / "readings_predicted_by_alert_issue.csv", index=False)
by_ticket.to_csv(OUT / "readings_predicted_by_ticket_issue.csv", index=False)
# context: all 14,460 alerts of the 1% list
ctx = dict(alerts_1pct=len(a1), with_reading_among_top3_reasons=int(a1["reason_reading"].fillna(False).astype(bool).sum()), daily_value_beyond_unusual=int(a1["any_daily_beyond"].sum()),
           mean_beyond_unusual=int(a1["any_mean_beyond"].sum()), alerts_without_saved_reasons=int(a1["issue"].isna().sum()))
pa = a1.merge(P[["day", "pc"]].drop_duplicates().assign(has_pred=True), on=["day", "pc"], how="left")
pa["has_pred"] = pa["has_pred"].fillna(False).astype(bool)
ctx["alerts_with_a_predicted_ticket"] = int(pa["has_pred"].sum())
ctx["alerts_without_ticket_beyond"] = int((~pa["has_pred"] & pa["any_daily_beyond"]).sum()); ctx["alerts_without_ticket"] = int((~pa["has_pred"]).sum())
ctx["alerts_without_ticket_reading_reason"] = int((~pa["has_pred"] & pa["reason_reading"].fillna(False).astype(bool)).sum())
pd.DataFrame([ctx]).to_csv(OUT / "readings_context_all_1pct_alerts.csv", index=False)
which = pd.DataFrame([{"reading": NAME[k], "unusual": UN[k][0], "bad_direction": UN[k][1], "predicted_tickets_with_a_daily_value_beyond": int(P.merge(a1[["day", "pc", f"d_{k}"]], on=["day", "pc"])[f"d_{k}"].sum()),
                       "all_1pct_alerts_with_a_daily_value_beyond": int(a1[f"d_{k}"].sum())} for k in UN])
which.to_csv(OUT / "readings_by_reading.csv", index=False)
pd.DataFrame([chk]).to_csv(OUT / "readings_alert_match_check.csv", index=False)
pd.set_option("display.width", 250)
print(by_alert.to_string()); print(by_ticket.to_string()); print(ctx); print(which.to_string())
print("PC-Saturdays of the 341:", len(P[["day", "pc"]].drop_duplicates()), "alert issue == ticket issue:", int((P["alert_issue"] == P["ticket_issue"]).sum()))
