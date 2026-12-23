"""Measure v2 of Issue B: alert-based success and time saved, on the saved round 1 validation predictions (W32-W36 only; nothing is retrained and no stored result is changed).

Alerts: on each validation Saturday S every PC with a row gets one alert candidate, its highest-scored issue; the B candidates with the highest score are alerts (B a week). The saved
rows hold every case row (weight 1) and a weighted sample of healthy rows (weight = healthy PCs of its stratum / rows kept), so fleet counts are weighted estimates: the alerts are the
top rows until the cumulative weight reaches B, the last row taken in part. Strata of the fleet without a case have no healthy row (about 3% of the eligible PCs) and are not represented.
Window of S = tickets opened from S 00:00 up to but not including S+7 days (the same assignment as round 1's 'latest Saturday on or before the opening'). Intervals: PCs are resampled
1,000 times (Poisson(1) multiplicity per PC, seed 7) and the whole selection is repeated in every resample.
Run: PYTHONPATH=src .venv/bin/python -m ew.issue_b.measure_v2
"""

from __future__ import annotations

import json
import shutil
import time
from datetime import timedelta
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import average_precision_score  # noqa: E402

from ew.core import config, paths  # noqa: E402
from ew.issue_b import frame as FR  # noqa: E402
from ew.issue_b import measures as ME  # noqa: E402
from ew.issue_b import population  # noqa: E402

BUDGETS = [50, 100, 250, 500, 1000]
SWEEP = [25, 50, 100, 150, 250, 350, 500, 750, 1000, 1500, 2000, 3000, 5000]
MINUTES = [15, 30, 60]
CAP_HOURS = 168.0
SEED = 7
N_BOOT = 1000
WEEKS = list(range(32, 37))


def out_dir():
    """reports/issue_b_measure_v2/."""
    p = paths.get_reports_dir() / "issue_b_measure_v2"
    p.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    """Print and append to reports/issue_b_measure_v2/run.log; stops (exit 2) when free disk is under 15 GB."""
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with (out_dir() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if shutil.disk_usage(paths.get_results_dir()).free / 1e9 < 15.0:
        raise SystemExit("STOP: free disk is under 15 GB")


class SatSet:
    """What one alert rule needs on one Saturday: rows (weight, PC, naming probabilities, tickets of their PC in the window) and the window tickets."""

    def __init__(self, w, pcid, name_p, tick, order, mode, tpos, tflag, thours, tpcid, thas):
        self.w, self.pcid, self.name_p, self.tick, self.order, self.mode = w, pcid, name_p, tick, order, mode
        self.rp = (name_p * tick).sum(1)
        self.anyt = tick.any(1).astype(float)
        self.tpos, self.tflag, self.thours, self.tpcid, self.thas = tpos, tflag, thours, tpcid, thas
        ok = tpos >= 0
        self.q = np.zeros(len(tpos))
        self.q[ok] = (name_p[tpos[ok]] * tflag[ok]).sum(1)


def evaluate(sets: List[SatSet], budget: int, mult: np.ndarray = None, detail: bool = False) -> Dict[str, Any]:
    """Alerts, RIGHT, RIGHT-PC, tickets and hours over the Saturdays for one budget; `mult` = [resamples, PCs] multiplicities (None = the data as they are)."""
    R = 1 if mult is None else mult.shape[0]
    z = lambda: np.zeros(R)
    o = {k: z() for k in ("alerts", "right", "rightpc", "tickets_all", "tickets_row", "caught", "hours_all", "hours_caught", "hours_caught_rowonly")}
    k = len(sets[0].name_p[0])
    iss = {k_: np.zeros((R, k)) for k_ in ("alerts_i", "right_i", "caught_i", "tickets_i", "hours_i", "hours_caught_i")} if detail else None
    for sd in sets:
        m = np.ones((R, len(sd.w))) if mult is None else mult[:, sd.pcid].astype(np.float64)
        W = sd.w[None, :] * m
        if sd.mode == "top":
            Ws = W[:, sd.order]
            c = np.cumsum(Ws, axis=1)
            inc_s = np.clip(budget - (c - Ws), 0, Ws)
            inc = np.zeros_like(W)
            inc[:, sd.order] = inc_s
        else:
            tot = W.sum(1, keepdims=True)
            inc = W * np.minimum(1.0, budget / np.maximum(tot, 1e-12))
        o["alerts"] += inc.sum(1)
        o["right"] += (inc * sd.rp[None, :]).sum(1)
        o["rightpc"] += (inc * sd.anyt[None, :]).sum(1)
        mt = np.ones((R, len(sd.tpcid))) if mult is None else mult[:, sd.tpcid].astype(np.float64)
        o["tickets_all"] += mt.sum(1)
        o["hours_all"] += (mt * sd.thours[None, :]).sum(1)
        o["tickets_row"] += (mt * sd.thas[None, :]).sum(1)
        ok = sd.tpos >= 0
        fm = inc / np.maximum(sd.w[None, :], 1e-12)
        caught = fm[:, sd.tpos[ok]] * sd.q[ok][None, :]
        o["caught"] += caught.sum(1)
        o["hours_caught"] += (caught * sd.thours[ok][None, :]).sum(1)
        if detail:
            iss["alerts_i"] += np.einsum("rn,ni->ri", inc, sd.name_p)
            iss["right_i"] += np.einsum("rn,ni->ri", inc, sd.name_p * sd.tick)
            tq = fm[:, sd.tpos[ok]][:, :, None] * sd.name_p[sd.tpos[ok]][None, :, :]       # [R, ticket, issue]: alert names that issue
            iss["caught_i"] += np.einsum("rti,ti->ri", tq, sd.tflag[ok].astype(float))
            iss["tickets_i"] += np.einsum("rt,ti->ri", mt, sd.tflag.astype(float))
            iss["hours_i"] += np.einsum("rt,ti->ri", mt * sd.thours[None, :], sd.tflag.astype(float))
            iss["hours_caught_i"] += np.einsum("rti,ti->ri", tq * sd.thours[ok][None, :, None], sd.tflag[ok].astype(float))
    if detail:
        o["issue"] = iss
    return o


def summary_row(o: Dict[str, Any], idx: int = 0) -> Dict[str, float]:
    """Point numbers (one replicate) of an evaluate() result, with precision, recall and net hours."""
    a = float(o["alerts"][idx])
    r = {"alerts": a, "right_alerts": float(o["right"][idx]), "precision": float(o["right"][idx] / a) if a else np.nan, "right_pc_share": float(o["rightpc"][idx] / a) if a else np.nan,
         "tickets_all": float(o["tickets_all"][idx]), "tickets_with_row": float(o["tickets_row"][idx]), "tickets_caught": float(o["caught"][idx]),
         "recall_all": float(o["caught"][idx] / o["tickets_all"][idx]), "recall_with_row": float(o["caught"][idx] / o["tickets_row"][idx]),
         "hours_total": float(o["hours_all"][idx]), "hours_caught": float(o["hours_caught"][idx]), "hours_share": float(o["hours_caught"][idx] / o["hours_all"][idx]),
         "issue_accuracy": float(o["right"][idx] / o["rightpc"][idx]) if o["rightpc"][idx] else np.nan}
    for mi in MINUTES:
        r[f"net_hours_{mi}min"] = float(o["hours_caught"][idx] - a * mi / 60.0)
    return r


class Data:
    """Everything read once: rows, tickets, scores, training rates."""

    def __init__(self):
        self.targets, _ = population.issues()
        self.k = len(self.targets)
        self.tcols = [f"t{i}" for i in range(self.k)]
        rows = pd.read_parquet(FR.frame_dir() / "rows_validation.parquet")
        self.rows = rows.sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True)
        P = population.load()
        end = FR.ref_day(WEEKS[-1]) + timedelta(days=7)
        P = P[(pd.to_datetime(P["opened"]) < end)].reset_index(drop=True)          # nothing from W37 on is used
        P["day"] = pd.to_datetime(P["opened"]).dt.normalize()
        self.P = P[P["any_target"]].reset_index(drop=True)
        tr = pd.read_parquet(FR.frame_dir() / "rows_train.parquet")
        tr = tr[~tr["purged"]]
        self.rate = np.array([float((tr[c] * tr["weight"]).sum() / tr["weight"].sum()) for c in self.tcols])
        self.train_order = ME.train_order(self.P)
        sats = [FR.ref_day(w) for w in WEEKS]
        t = self.P[(self.P["day"] >= sats[0]) & (self.P["day"] < sats[-1] + timedelta(days=7))].copy()
        t["sat"] = ME.saturday_on_or_before(t["day"])
        t = t.reset_index(drop=True)
        t["hours"] = t["res_hours"].clip(upper=CAP_HOURS).fillna(0.0)
        t["res_missing"] = t["res_hours"].isna()
        self.t = t
        self.sats = sats
        allpc = pd.concat([self.rows["pc_key"], t["pc"], self.P["pc"]]).unique()
        self.pcindex = pd.Series(np.arange(len(allpc)), index=allpc)
        self.npc = len(allpc)
        # model scores
        ranked = pd.read_csv(paths.get_reports_dir() / "issue_b" / "settings_ranked_with_reference_rules.csv")
        jobs = ME.stored_jobs()
        self.score = {}
        self.best = {}
        for a in ("random_forest", "xgboost", "logistic_regression"):
            r = ranked[(ranked["kind"] == "model") & (ranked["algorithm"] == a)].iloc[0]
            self.best[a] = r["setting"]
            self.score[a] = ME.score_matrix(jobs[jobs["group"] == r["name"]], self.rows, self.targets)
        self.rows_pcid = self.pcindex.reindex(self.rows["pc_key"]).to_numpy()
        # ticket -> row position (global) and window tick matrix per row
        key = pd.MultiIndex.from_arrays([self.rows["pc_key"], pd.to_datetime(self.rows["ref_day"])])
        pos = pd.Series(np.arange(len(self.rows)), index=key)
        self.t["row"] = pos.reindex(pd.MultiIndex.from_arrays([t["pc"], t["sat"]])).fillna(-1).astype(int).to_numpy()
        self.tflag = self.t[self.tcols].to_numpy(bool)
        self.tick = np.zeros((len(self.rows), self.k), dtype=bool)
        for i in np.flatnonzero(self.t["row"].to_numpy() >= 0):
            self.tick[self.t["row"].iat[i]] |= self.tflag[i]
        self.t_pcid = self.pcindex.reindex(self.t["pc"]).to_numpy()


def model_sets(d: Data, scores: np.ndarray, mode: str, name_p_fn) -> List[SatSet]:
    """One SatSet per Saturday for a rule that names issues from the validation rows. `scores` = alert score per row (None for random rules)."""
    out = []
    for S in d.sats:
        idx = np.flatnonzero((pd.to_datetime(d.rows["ref_day"]) == S).to_numpy())
        tt = d.t[d.t["sat"] == S]
        pos_in = pd.Series(np.arange(len(idx)), index=idx).reindex(tt["row"].to_numpy()).fillna(-1).astype(int).to_numpy()
        order = np.argsort(-scores[idx], kind="mergesort") if scores is not None else None
        out.append(SatSet(d.rows["weight"].to_numpy(float)[idx], d.rows_pcid[idx], name_p_fn(idx), d.tick[idx], order, mode, pos_in, d.tflag[tt.index], tt["hours"].to_numpy(),
                          d.t_pcid[tt.index], (tt["row"].to_numpy() >= 0).astype(float)))
    return out


def one_hot(j: np.ndarray, k: int) -> np.ndarray:
    """[n, k] float matrix with a 1 in column j."""
    m = np.zeros((len(j), k), dtype=np.float64)
    m[np.arange(len(j)), j] = 1.0
    return m


def model_alert_sets(d: Data, algo: str, scale: str) -> List[SatSet]:
    """Alert = the highest-scored issue of the PC; score raw or divided by the issue's training-block rate."""
    S = d.score[algo] / (d.rate[None, :] if scale == "per_training_rate" else 1.0)
    j = np.argmax(S, axis=1)
    top = S[np.arange(len(S)), j]
    return model_sets(d, top, "top", lambda idx: one_hot(j[idx], d.k))


def random_sets(d: Data, kind: str) -> List[SatSet]:
    """r2: random PCs naming the most common training issue; r3: random PCs with a random issue (expected values: every row is alerted with the same fraction B / total weight)."""
    if kind == "r2":
        return model_sets(d, None, "frac", lambda idx: one_hot(np.full(len(idx), d.train_order[0]), d.k))
    return model_sets(d, None, "frac", lambda idx: np.full((len(idx), d.k), 1.0 / d.k))


def recent_sets(d: Data, log_fn=log) -> List[SatSet]:
    """r1: PCs with a ticket of the 8 issues in the 28 days before S, most recent first, naming the issue of that ticket (the first of its issues in training-block order if it has two).
    Only PCs that would have a row (registry population, 7 days with readings in the window) are candidates."""
    import duckdb
    con = duckdb.connect()
    files = sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("*.parquet") if p.stem <= "2026-W36")
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    pop = set(reg.loc[reg["in_population"], "pc_key"])
    out = []
    c = FR.cfg()
    for S in d.sats:
        prev = d.P[(d.P["day"] >= S - timedelta(days=28)) & (d.P["day"] < S)].copy()
        prev = prev.sort_values("opened", ascending=False).drop_duplicates("pc")
        prev = prev[prev["pc"].isin(pop)]
        end = S - timedelta(days=int(c["gap_days"]))
        a = end - timedelta(days=int(c["window_days"]) - int(c["gap_days"]))
        con.register("cand", prev[["pc"]].rename(columns={"pc": "pc_key"}))
        cov = con.execute(f"SELECT t.pc_key, count(DISTINCT CAST(t.date AS DATE)) AS days FROM read_parquet({files}) t JOIN cand USING (pc_key) "
                          f"WHERE CAST(t.date AS DATE) BETWEEN DATE '{a.date()}' AND DATE '{end.date()}' GROUP BY 1 HAVING count(DISTINCT CAST(t.date AS DATE)) >= {int(c['min_days'])}").df()
        prev = prev[prev["pc"].isin(set(cov["pc_key"]))].reset_index(drop=True)
        first = np.array([int(np.flatnonzero(r)[np.argsort([d.train_order.index(i) for i in np.flatnonzero(r)])[0]]) for r in prev[d.tcols].to_numpy(bool)])
        pcid = d.pcindex.reindex(prev["pc"]).to_numpy()
        tt = d.t[d.t["sat"] == S]
        cand_pos = pd.Series(np.arange(len(prev)), index=prev["pc"].to_numpy())
        tpos = cand_pos.reindex(tt["pc"].to_numpy()).fillna(-1).astype(int).to_numpy()
        tick = np.zeros((len(prev), d.k), dtype=bool)
        for i, p_ in enumerate(tpos):
            if p_ >= 0:
                tick[p_] |= d.tflag[tt.index[i]]
        score = pd.to_datetime(prev["opened"]).astype("int64").to_numpy().astype(float)
        out.append(SatSet(np.ones(len(prev)), pcid, one_hot(first, d.k), tick, np.argsort(-score, kind="mergesort"), "top", tpos, d.tflag[tt.index], tt["hours"].to_numpy(),
                          d.t_pcid[tt.index], (tt["row"].to_numpy() >= 0).astype(float)))
        log_fn(f"r1 {FR.week_label(int(S.isocalendar()[1]))}: candidates {len(prev)} (eligible PCs with a ticket of the 8 issues in the previous 28 days)")
    return out


def average_precision(d: Data) -> pd.DataFrame:
    """Weighted average precision per issue over all validation rows: label = the PC opens a ticket of the issue in the window of its Saturday."""
    rows = []
    for a, S in d.score.items():
        for i, issue in enumerate(d.targets):
            y = d.tick[:, i].astype(int)
            rows.append({"algorithm": a, "issue": issue, "rows": len(y), "positive_rows": int(y.sum()), "weighted_positive_share": float((y * d.rows["weight"]).sum() / d.rows["weight"].sum()),
                         "average_precision_weighted": float(average_precision_score(y, S[:, i], sample_weight=d.rows["weight"].to_numpy()))})
    return pd.DataFrame(rows)


def run() -> Dict[str, Any]:
    """Compute every table and write reports/issue_b_measure_v2/*.csv|png and docs/build_log/ISSUE_B_MEASURE_V2.csv."""
    log("measure v2: loading rows, tickets and saved predictions")
    d = Data()
    k = d.k
    sets: Dict[str, List[SatSet]] = {}
    for a in ("random_forest", "xgboost", "logistic_regression"):
        for sc in ("raw", "per_training_rate"):
            sets[f"{a} | {sc}"] = model_alert_sets(d, a, sc)
    sets["r1 own tickets of the previous 28 days, most recent first"] = recent_sets(d)
    sets["r2 random PCs, most common training issue"] = random_sets(d, "r2")
    sets["r3 random PCs, random issue"] = random_sets(d, "r3")
    log(f"sets: {len(sets)}; tickets in the windows: {len(d.t)}; rows {len(d.rows)}")
    # reproduction of round 1
    t1, cnt = ME.validation_tickets(d.P, d.rows[["pc_key", "ref_day", "weight", "label"] + d.tcols])
    rank = ME.rank_from_scores(d.score["random_forest"], t1["row"].to_numpy())
    m3 = ME.ticket_measures(rank, t1)
    rep = pd.DataFrame([{"item": "tickets in the windows (P, 8 issues, opened from the first Saturday to before the last Saturday + 7 days)", "value": len(d.t)},
                        {"item": "of them with a row (PC eligible)", "value": int((d.t["row"] >= 0).sum())},
                        {"item": "round 1 validation tickets / with a row", "value": f"{cnt['validation_tickets']} / {cnt['tickets_with_a_row']}"},
                        {"item": "top-3 right-issue rate, random forest, rebuilt from the saved predictions", "value": round(float(m3["top3"].mean()), 4)},
                        {"item": "round 1 total resolution hours of the scored tickets (uncapped)", "value": round(float(t1["res_hours"].sum()), 1)},
                        {"item": "same tickets, hours capped at 7 days", "value": round(float(t1["res_hours"].clip(upper=CAP_HOURS).sum()), 1)},
                        {"item": "all window tickets, hours capped at 7 days", "value": round(float(d.t["hours"].sum()), 1)},
                        {"item": "all window tickets, hours uncapped", "value": round(float(d.t["res_hours"].fillna(0).sum()), 1)},
                        {"item": "tickets without a resolved time (all / with a row)", "value": f"{int(d.t['res_missing'].sum())} / {int((d.t['res_missing'] & (d.t['row'] >= 0)).sum())}"}])
    rep.to_csv(out_dir() / "t7_reproduction.csv", index=False)
    log("reproduction: " + rep.to_string(index=False).replace("\n", " | "))
    # point estimates over budgets
    recs = []
    for name, sd in sets.items():
        for B in sorted(set(BUDGETS + SWEEP)):
            o = evaluate(sd, B)
            recs.append({"set": name, "budget": B, "in_main_budgets": B in BUDGETS, **summary_row(o)})
    T = pd.DataFrame(recs)
    T.to_csv(out_dir() / "all_metrics_by_set_and_budget.csv", index=False)
    main = T[T["in_main_budgets"]]
    main[["set", "budget", "alerts", "right_alerts", "precision", "right_pc_share"]].to_csv(out_dir() / "t1_alerts_precision.csv", index=False)
    main[["set", "budget", "tickets_all", "tickets_with_row", "tickets_caught", "recall_all", "recall_with_row"]].to_csv(out_dir() / "t2_tickets_recall.csv", index=False)
    main[["set", "budget", "hours_total", "hours_caught", "hours_share", "net_hours_15min", "net_hours_30min", "net_hours_60min"]].to_csv(out_dir() / "t3_hours.csv", index=False)
    main[["set", "budget", "issue_accuracy"]].to_csv(out_dir() / "t4_issue_accuracy.csv", index=False)
    peaks = []
    for name in sets:
        for mi in MINUTES:
            g = main[main["set"] == name]
            gs = T[T["set"] == name]
            peaks.append({"set": name, "minutes_per_alert": mi, "best_budget_of_the_5": int(g.loc[g[f"net_hours_{mi}min"].idxmax(), "budget"]), "net_hours_there": float(g[f"net_hours_{mi}min"].max()),
                          "best_budget_of_the_finer_grid": int(gs.loc[gs[f"net_hours_{mi}min"].idxmax(), "budget"]), "net_hours_there_grid": float(gs[f"net_hours_{mi}min"].max())})
    pd.DataFrame(peaks).to_csv(out_dir() / "t3b_best_budget_net_hours.csv", index=False)
    # per issue at B = 250
    per = []
    for name, sd in sets.items():
        o = evaluate(sd, 250, detail=True)["issue"]
        for i, issue in enumerate(d.targets):
            per.append({"set": name, "issue": issue, "alerts_naming_it": float(o["alerts_i"][0, i]), "right_alerts": float(o["right_i"][0, i]), "tickets_of_issue_in_windows": float(o["tickets_i"][0, i]),
                        "tickets_caught": float(o["caught_i"][0, i]), "hours_total": float(o["hours_i"][0, i]), "hours_caught": float(o["hours_caught_i"][0, i])})
    pd.DataFrame(per).to_csv(out_dir() / "t5_per_issue_B250.csv", index=False)
    ap = average_precision(d)
    ap.to_csv(out_dir() / "t5b_average_precision_per_issue.csv", index=False)
    # intervals at B = 250 by resampling PCs
    ci_rows = []
    chunk = 100
    for name, sd in sets.items():
        acc: Dict[str, List[np.ndarray]] = {x: [] for x in ("precision", "recall_with_row", "recall_all", "hours_share", "issue_accuracy")}
        r2 = np.random.RandomState(SEED)
        for _ in range(N_BOOT // chunk):
            mult = r2.poisson(1.0, size=(chunk, d.npc)).astype(np.uint8)
            o = evaluate(sd, 250, mult)
            acc["precision"].append(o["right"] / o["alerts"])
            acc["recall_with_row"].append(o["caught"] / o["tickets_row"])
            acc["recall_all"].append(o["caught"] / o["tickets_all"])
            acc["hours_share"].append(o["hours_caught"] / o["hours_all"])
            acc["issue_accuracy"].append(o["right"] / np.maximum(o["rightpc"], 1e-12))
        pt = summary_row(evaluate(sd, 250))
        for x, v in acc.items():
            v = np.concatenate(v)
            ci_rows.append({"set": name, "measure": x, "point": pt[x], "ci_low": float(np.percentile(v, 2.5)), "ci_high": float(np.percentile(v, 97.5)), "resamples": len(v)})
        log(f"intervals: {name}")
    ci = pd.DataFrame(ci_rows)
    ci.to_csv(out_dir() / "t8_intervals_B250.csv", index=False)
    charts(T, sets)
    long = T.copy()
    long.to_csv(paths.get_build_log_dir() / "ISSUE_B_MEASURE_V2.csv", index=False)
    meta = {"best_settings": d.best, "training_rates": {d.targets[i]: float(d.rate[i]) for i in range(k)}, "train_order": [d.targets[i] for i in d.train_order],
            "tickets": int(len(d.t)), "tickets_with_row": int((d.t["row"] >= 0).sum()), "hours_capped_all": float(d.t["hours"].sum()), "missing_hours_all": int(d.t["res_missing"].sum()),
            "sum_weights_by_saturday": {str(S.date()): float(d.rows.loc[pd.to_datetime(d.rows["ref_day"]) == S, "weight"].sum()) for S in d.sats}}
    (out_dir() / "meta.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    return {"T": T, "ci": ci, "per": pd.DataFrame(per), "ap": ap, "rep": rep, "peaks": pd.DataFrame(peaks), "meta": meta}


def charts(T: pd.DataFrame, sets: Dict[str, Any]) -> None:
    """Precision and net hours (30 minutes per alert) against the budget."""
    g = T[T["budget"].isin(SWEEP)]
    fig, axs = plt.subplots(1, 2, figsize=(13, 5))
    for name in sets:
        x = g[g["set"] == name].sort_values("budget")
        ls = "-" if name.startswith(("random", "xgboost", "logistic")) and "raw" in name else ("--" if "per_training_rate" in name else ":")
        axs[0].plot(x["budget"], x["precision"], ls, marker="o", ms=3, label=name[:46])
        axs[1].plot(x["budget"], x["net_hours_30min"], ls, marker="o", ms=3, label=name[:46])
    axs[0].set_xscale("log")
    axs[1].set_xscale("log")
    axs[0].set_xlabel("alerts per week (budget)")
    axs[1].set_xlabel("alerts per week (budget)")
    axs[0].set_ylabel("precision (RIGHT alerts / alerts)")
    axs[1].set_ylabel("net hours saved at 30 minutes per alert (5 weeks)")
    axs[1].axhline(0, color="#888", lw=0.8)
    axs[0].set_title("Precision")
    axs[1].set_title("Net hours, hours capped at 7 days")
    axs[1].legend(fontsize=6)
    for a in axs:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_dir() / "chart_precision_and_net_hours_by_budget.png", dpi=130)
    plt.close(fig)


def config_note() -> str:
    """The frame settings the windows are built on (documentation helper)."""
    c = config.load_contest_config("issue_b")["frame_variant"]
    return f"window {c['window_days'] - c['gap_days'] + 1} days ending {c['gap_days']} days before the Saturday"


if __name__ == "__main__":
    run()
