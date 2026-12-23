"""Worked numbers for part A of docs/build_log/ISSUE_B_EXPLAINED.md (read only; writes facts_A.json next to this script). No PC key or ticket number is written.
Run from the project root: PYTHONPATH=src .venv/bin/python docs/build_log/ISSUE_B_EXPLAINED_scripts/explain_facts_A.py"""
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
targets, excluded = population.issues()
P = population.load()
c = FR.cfg()
f = {}
ref = FR.ref_day(32)
end = ref - timedelta(days=c["gap_days"])
f["window_W32"] = {"reference_day": str(ref.date()), "reference_weekday": ref.day_name(), "window_start": str((end - timedelta(days=c["window_days"] - c["gap_days"])).date()), "window_end": str(end.date()), "window_end_weekday": end.day_name(),
                   "days_in_window": c["window_days"] - c["gap_days"] + 1, "label_window": f"{ref.date()} to {(ref + timedelta(days=c['horizon_days'] - 1)).date()}", "unseen_days_between": [str((end + timedelta(days=d)).date()) for d in (1, 2)]}
sc = pd.read_csv(FR.frame_dir() / "saturday_counts.csv")
f["saturday_counts_W32"] = sc[sc["week"] == "2026-W32"].iloc[0].drop([k for k in sc.columns if k.startswith("positives_")]).to_dict()
rv = pd.read_parquet(FR.frame_dir() / "rows_validation.parquet")
w32 = rv[rv["week"] == "2026-W32"]
tcols = [f"t{i}" for i in range(len(targets))]
f["rows_W32"] = {"rows": int(len(w32)), "case rows": int((w32["label"] == 1).sum()), "healthy rows": int((w32["label"] == 0).sum()), "rows with two or more labels": int((w32[tcols].sum(axis=1) >= 2).sum()),
                 "weight of cases": float(w32.loc[w32["label"] == 1, "weight"].unique()[0]), "healthy weight min/mean/max": [float(x) for x in (w32.loc[w32["label"] == 0, "weight"].min(), w32.loc[w32["label"] == 0, "weight"].mean(), w32.loc[w32["label"] == 0, "weight"].max())],
                 "sum of healthy weights": float(w32.loc[w32["label"] == 0, "weight"].sum())}
st = w32.groupby("days").agg(cases=("label", "sum"), rows=("label", "size"), healthy_kept=("label", lambda s: int((s == 0).sum())), weight_h=("weight", lambda s: float(s[s > 1].mean()) if (s > 1).any() else np.nan)).reset_index()
d43 = st[st["days"] == st["days"].max()].iloc[0].to_dict()
f["stratum_example"] = {k: (float(v) if not isinstance(v, str) else v) for k, v in d43.items()}
f["stratum_example"]["healthy_candidates_in_stratum"] = float(d43["weight_h"] * d43["healthy_kept"]) if d43["weight_h"] == d43["weight_h"] else None
tr = pd.read_parquet(FR.frame_dir() / "rows_train.parquet")
f["train"] = {"rows": int(len(tr)), "kept_after_purge": int((~tr["purged"]).sum()), "positives_slow": int(tr.loc[~tr["purged"], "t0"].sum()), "healthy_to_case_ratio_per_case": c["healthy_per_case"]}
f["train"]["scale_pos_weight_slow"] = float((f["train"]["kept_after_purge"] - f["train"]["positives_slow"]) / f["train"]["positives_slow"])
rec = FR.load_record()
f["inputs"] = {"core": len([n for n in rec["input_columns"]["core"]]), "core_events": len(rec["input_columns"]["core_events"])}
# standardisation: weekly mean and SD of perf_score in W32 and a worked z-score
con = duckdb.connect()
keep = FR.keep_columns()
ws = FR.week_stats(con, "telemetry", keep["telemetry"], FR.ref_day(22) - timedelta(days=45), FR.ref_day(41) - timedelta(days=3))
f["week_stats_W32"] = {k: float(ws.loc["2026-W32", k]) for k in ("m_perf_score", "s_perf_score", "m_disk_free", "s_disk_free", "m_uptime", "s_uptime")}
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
f["population_pcs_in_registry_flag"] = int(reg["in_population"].sum())
files = FR._files("telemetry")
con.register("popk", reg[reg["in_population"]][["pc_key"]])
f["pcs_with_telemetry_W32"] = int(con.execute(f"SELECT count(DISTINCT pc_key) FROM read_parquet({files}) WHERE CAST(date AS DATE) BETWEEN DATE '2026-08-03' AND DATE '2026-08-09' AND pc_key IN (SELECT pc_key FROM popk)").fetchone()[0])
f["z_example_perf_score"] = {"raw value 85": round((85 - f["week_stats_W32"]["m_perf_score"]) / f["week_stats_W32"]["s_perf_score"], 3)}
# the 8 labels: counts of tickets that fit 2 or more issues in P and excluded-only rows
f["P_tickets_two_or_more_targets"] = int((P[[f"t{i}" for i in range(len(targets))]].sum(axis=1) >= 2).sum())
f["P_target_tickets"] = int(P["any_target"].sum())
f["excluded_only_rows_dropped_validation"] = int(sc[sc["block"] == "validation"]["dropped_excluded_hardware_only"].sum())
# validation ticket facts
rows_v = pd.read_parquet(FR.frame_dir() / "rows_validation.parquet", columns=["pc_key", "ref_day", "label"] + tcols)
t, cnt = ME.validation_tickets(P, rows_v)
f["tickets"] = {**cnt, "distinct_pcs_scored": int(t["pc"].nunique()), "rows_validation": int(len(rows_v)), "validation_positive_rows_of_scored_tickets_pcs": None}
f["auc_rows"] = {"validation_rows": int(len(rows_v)), "cases": int(rows_v["label"].sum())}
order = ME.train_order(P)
f["rule_a_named"] = [targets[i] for i in order[:3]]
refs = ME.reference_scores(P, t, order)
def named(rank_row):
    return [targets[j] for j in np.argsort(rank_row, kind="mergesort")[:3]]
ex = []
tk = t.assign(tk8=t["tk"].str[:11])
for key in ("tk_00895dc7", "tk_0183a269", "tk_008ece9b"):
    i = int(tk.index[tk["tk8"] == key][0])
    ex.append({"ticket": key, "rule_a": named(refs["reference_a_train_top3"][i]), "rule_b": named(refs["reference_b_own_last3"][i]), "rule_c": named(refs["reference_c_random3"][i]), "ticket_issues": [targets[j] for j in range(len(targets)) if bool(t.loc[i, f"t{j}"])]})
# a ticket whose PC has own history
pt = P[P["any_target"]][["pc", "opened"]].assign(day=lambda d: pd.to_datetime(d["opened"]).dt.normalize())
hist = pt.groupby("pc")["day"].min()
j = [i for i in range(len(t)) if hist.get(t.loc[i, "pc"], pd.Timestamp("2100-01-01")) < t.loc[i, "sat"]][0]
ex.append({"ticket": t.loc[j, "tk"][:11], "note": "PC with an earlier target ticket", "rule_a": named(refs["reference_a_train_top3"][j]), "rule_b": named(refs["reference_b_own_last3"][j]), "rule_c": named(refs["reference_c_random3"][j]), "ticket_issues": [targets[k] for k in range(len(targets)) if bool(t.loc[j, f"t{k}"])]})
f["reference_examples"] = ex
f["bootstrap"] = {"distinct_pcs_resampled": int(t["pc"].nunique()), "resamples": c["bootstrap_resamples"], "seed": c["reference_seed"]}
json.dump(f, open(OUT + "facts_A.json", "w"), indent=1, default=str)
print(json.dumps(f, indent=1, default=str)[:4500])
