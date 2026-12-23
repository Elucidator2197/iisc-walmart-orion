#!/usr/bin/env python3
"""Prompt 11g step 7: download-time settings, at the final settings, each as 'the earlier download' against 'the D3
download' of the same table, on the same R1 rows (all rows; a row without data has NaN inputs in both):
  * the 15% sample against full data: application performance (d3_app_perf) and event categories (d3_events) for all
    PCs, against the same inputs kept only for the PCs of the 15% hash sample of fleet_uniform (the PCs in its
    application_performance / event_details files) - NaN for the others, as the sampled download would leave them;
  * the event-log filter against all logs: system events of every log and level (d3_system_events, all columns) against
    what the earlier filter downloaded (System log Critical / Error / Warning and the storage class driver log Error:
    system_critical, system_error, system_warning, storage_error);
  * the top user per week against all users (d3_users_all): what the earlier pull kept per PC-week (top user's days,
    distinct users, user-days; derived from d3_users_all for every week, checked against the pull on W18-W39) against
    the same plus what only the full user list gives (distinct users over the window, top-user share, users in >= 2
    weeks, new users in the last week).
Each is added to the 135 inputs; switching rule: the D3 setting replaces the earlier one only with a mean gain >= +0.008
and better on >= 3 of 4 folds (seeds 0, 1, 2; seed-averaged scores; paired bootstrap interval reported).
Writes runs/2026-10-25_11g/step7_download.json and results rows.
"""

import glob
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402
import p11g_step6_addons as S6  # noqa: E402

STUDY = "11g step 7 download settings"
SEEDS = (0, 1, 2)
SRC = "runs/2026-10-25_11g/step7_download.json"


def sample_pcs():
    """pc_keys of the 15% sample: PCs in fleet_uniform's application_performance / event_details files, by short host
    (registry PCs whose short host is unique)."""
    con = duckdb.connect()
    out = {}
    reg = R.registry()
    ok = reg[~reg["ambiguous"].astype(bool)]
    n = ok.groupby("host")["pc_key"].nunique()
    hk = ok[ok["host"].isin(n[n == 1].index)].drop_duplicates("host").set_index("host")["pc_key"]
    for t in ("application_performance_daily_summary", "event_details_daily_log"):
        fl = sorted(glob.glob(str(ROOT / f"data/raw/orion/{t}/*/fleet_uniform.jsonl.gz")))
        h = con.execute(f"""SELECT DISTINCT lower(split_part(trim(computer_name), '.', 1)) AS h FROM read_json({fl}, format='newline_delimited',
                            columns={{'computer_name': 'VARCHAR'}}, ignore_errors=true) WHERE computer_name IS NOT NULL""").df()["h"]
        out[t] = {"raw_hosts": int(len(h)), "pcs": set(h.map(hk).dropna())}
    con.close()
    return out


def top_user_check():
    """The 'top user' inputs are derived from d3_users_all; check the derivation against the pull that kept only the
    top user (fleet_users, W18-W39): share of PC-weeks with equal distinct users, user-days and top-user days."""
    import p11g_build_store as B
    con = duckdb.connect(config={"threads": 8, "memory_limit": "8GB"})
    fl = sorted(f for f in glob.glob(str(ROOT / "data/raw/orion/device_user_weekly/*/fleet_users.jsonl.gz")) if Path(f).parts[-2] <= "2026-W39")
    nk = B.unify(B.namemap(con, fl))
    con.register("NK", nk[["n", "k"]])
    con.execute(f"""CREATE TABLE P AS SELECT NK.k AS pc_key, r.wk AS week, r.top_user_days, r.distinct_users, r.user_days
                    FROM read_json({fl}, format='newline_delimited', columns={{'computer_name': 'VARCHAR', 'wk': 'VARCHAR', 'top_user_days': 'BIGINT',
                         'distinct_users': 'BIGINT', 'user_days': 'BIGINT'}}) r JOIN NK ON NK.n = lower(trim(r.computer_name))""")
    ua = sorted(str(x) for x in (G.FLEET2 / "extra/d3_users_all__device_user_all_weekly").glob("*.parquet") if "2026-W18" <= x.stem <= "2026-W39")
    con.execute(f"""CREATE TABLE A AS SELECT pc_key, week, max(days) AS top_user_days, count(DISTINCT lower("user")) AS distinct_users, sum(days) AS user_days
                    FROM read_parquet({ua}) GROUP BY 1, 2""")
    r = con.execute("""SELECT count(*) AS pc_weeks_both, avg(CAST(P.distinct_users = A.distinct_users AS INT)) AS distinct_users_equal,
                              avg(CAST(P.user_days = A.user_days AS INT)) AS user_days_equal, avg(CAST(P.top_user_days = A.top_user_days AS INT)) AS top_user_days_equal,
                              (SELECT count(*) FROM P) AS pulled_pc_weeks, (SELECT count(*) FROM A) AS derived_pc_weeks
                       FROM P JOIN A USING (pc_key, week)""").df().iloc[0].to_dict()
    con.close()
    return {k: float(v) for k, v in r.items()}


def compare(name, f, x, Xa, Xb, cfg, rows, what_a, what_b):
    for sd in SEEDS:
        a = R.run(f"{name}__d3", f, x, ref=(f, x, Xa), extra_x=Xa, study=STUDY, cfg=cfg, seed=sd)
        b = R.run(f"{name}__earlier", f, x, ref=(f, x, Xb), extra_x=Xb, study=STUDY, cfg=cfg, seed=sd)
        R.log_variant(a, STUDY, f"{name}: 135 + {what_a}", what_a)
        R.log_variant(b, STUDY, f"{name}: 135 + {what_b}", what_b)
    c = R.paired_ci(STUDY, f"{name}__d3", f"{name}__earlier", seeds=SEEDS)
    better = int(sum(g > 0 for g in c["fold_gains"]))
    sw = c["mean_gain"] >= 0.008 and better >= 3
    r = {**c, "better_folds": better, "decision": f"switch to {what_a}" if sw else f"keep {what_b}", "inputs_d3": int(Xa.shape[1]), "inputs_earlier": int(Xb.shape[1])}
    rows += [G.row(STUDY, f"{name}: {what_a} vs {what_b} (seed-averaged, R1 rows)", what_a, k, m, v, r["decision"], SRC)
             for k, m, v in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                             ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]
             + [(fo, "auc_gain", g) for fo, g in zip(R.VAL_WEEKS, c["fold_gains"])]]
    G.log(f"{name}: {c['mean_gain']:+.4f} {better}/4 CI {c['ci95']} -> {r['decision']}")
    return r


def main():
    lb, mc, cfg = S6.settings()
    tm = G.Timer(STUDY)
    f, x, _ = R.build_at({}, "R1", lb, mc)
    span = lb - 3
    res, rows = {"settings": {"lookback": lb, "mincov": mc, "model": cfg}}, []
    sp = sample_pcs()
    res["sample"] = {t: {"raw_hosts": v["raw_hosts"], "registry_pcs": len(v["pcs"]), "frame_rows_in_sample": int(f["host"].isin(v["pcs"]).sum())} for t, v in sp.items()}
    for nm, pull, tab, t in (("app_perf", "d3_app_perf", "app_perf_daily", "application_performance_daily_summary"),
                             ("events", "d3_events", "events_daily", "event_details_daily_log")):
        X, names = S6.g_table(f, span, pull, tab, f"ledger_{nm}" if nm == "app_perf" else "ledger_events",
                              aggs=("mean", "max", "last") if nm == "app_perf" else ("mean", "max"))
        Xs = X.copy()
        Xs[~f["host"].isin(sp[t]["pcs"]).to_numpy()] = np.nan
        res[f"sample_{nm}"] = compare(f"sample_{nm}", f, x, X, Xs, cfg, rows, "full data (all PCs)", "15% sample")
    X, names = S6.g_table(f, span, "d3_system_events", "system_events_daily", "ledger_system_events", aggs=("mean", "max"))
    keep = [i for i, n in enumerate(names) if any(n.startswith(f"ledger_system_events__{c}__") for c in ("system_critical", "system_error", "system_warning", "storage_error"))]
    res["eventlog"] = compare("eventlog", f, x, X, X[:, keep], cfg, rows, "all logs and levels", "the earlier event-log filter")
    res["top_user_check"] = top_user_check()
    for k, v in res["top_user_check"].items():
        rows.append(G.row(STUDY, "top-user inputs derived from d3_users_all vs the top-user pull (fleet_users, W18-W39)", k, "W18-W39", "share" if "equal" in k else "count", v, "information", SRC))
    G.log("top user check", res["top_user_check"])
    Xa, _ = S6.g_users(f, span, top_only=False)
    Xt, _ = S6.g_users(f, span, top_only=True)
    res["users"] = compare("users", f, x, Xa, Xt, cfg, rows, "all users", "the top user per week")
    G.add_rows(rows)
    G.save("step7_download", res)
    tm.done()


if __name__ == "__main__":
    main()
