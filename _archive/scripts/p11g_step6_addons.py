#!/usr/bin/env python3
"""Prompt 11g step 6: add-on input groups at the final settings (window, coverage minimum and model of steps 3-4,
runs/2026-10-25_11g/final_settings.json), by the add-on rule (mean gain >= +0.02 over the 4 folds and better on >= 3),
each on the rows where the group has data (training and validation alike: the 135 inputs alone against the 135 inputs +
the group on the same rows). Seeds 0, 1, 2; fold gains and the paired bootstrap interval on the seed-averaged scores.

Groups (window = the final look-back, ending gap days before the reference day; W40-W43 files never read):
  * driver / app presence: Prompt 11c's top-100 driver and top-100 app flags (data/incoming/fleet_names), joined on the
    last full ISO week before the window end ('safe week', Prompt 11f F9); data W31-W43 only;
  * every Prompt D3 group: Orion's predictions as inputs (storage, stability, slowness; each and together); remediation
    with the three tests of NEXT_DOWNLOADS item 2; disk latency; GPU; device-detail columns (identifiers left out: AD
    primary user, gateway, computer id, serial; custom tags as flags of the 30 most common tags); category scores (only
    days with full data: Windows PCs have none 2 May - 20 Sep, a gap at the source, D4-source closed); driver classes
    (versions first seen per driver class, the 20 most common classes, plus driver age); certificates and user profiles
    (data from 14 Oct only: cannot be tested on folds that end 27 Sep - reported); and every ledger column D3 added,
    grouped by table (application performance, per application, event categories, network adapters, performance
    extras, system events, logged-in users, Orion targets);
  * extras top 25, 50, 100, 200: every input above in one pool; per fold a Random Forest (v6 settings, seed 0) on the
    fold's training rows with the 135 inputs + the pool ranks the pool by impurity importance; the top k are added.
Writes runs/2026-10-25_11g/step6_addons.json and results rows.
  p11g_step6_addons.py [--only group,group]
"""

import argparse
import json
import sys
import zlib
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11g_addons_lib as AL  # noqa: E402
import p11g_common as G  # noqa: E402
import p11g_frame as R  # noqa: E402

STUDY = "11g step 6 add-ons"
SEEDS = (0, 1, 2)
SRC = "runs/2026-10-25_11g/step6_addons.json"
GX = G.RUN / "addon_inputs"
GX.mkdir(parents=True, exist_ok=True)
ID_TXT = ("serial", "computer_id", "ad_primary_user", "network_gateway", "custom_tags", "hardware_model", "model", "error",
          "precondition_detail", "tag_1", "gpu_name", "action_version", "model_version")
CAT_GAP = "NOT (t.date BETWEEN DATE '2026-05-02' AND DATE '2026-09-20')"


def settings():
    p = G.RUN / "final_settings.json"
    s = json.loads(p.read_text())
    return s["lookback"], s["mincov"], s["model"]


def cols_of(pull, tab, drop=ID_TXT):
    ty = AL.columns(pull, tab)
    return [c for c in ty if c not in {"pc_key", "date", "day", "week", "wk", *drop}]


def cached(name, fn):
    p = GX / f"{name}.parquet"
    if p.exists():
        d = pd.read_parquet(p)
        return d.to_numpy(float), list(d.columns)
    X, names = fn()
    pd.DataFrame(X, columns=names).to_parquet(p, index=False)
    return X, names


def has(X, names):
    d = [i for i, n in enumerate(names) if n.endswith("__days")]
    if d:
        return (np.nan_to_num(X[:, d]) > 0).any(axis=1)
    return np.isfinite(X).any(axis=1)


# ── group builders: each returns (X, names) aligned with the frame ─────────────────────────────────────────────────
def g_table(f, span, pull, tab, group, where=None, cols=None, aggs=("mean", "max", "last")):
    return cached(group, lambda: AL.window(f, pull, tab, span, cols=cols or cols_of(pull, tab), group=group, aggs=aggs, where=where))


def g_device_extra(f, span):
    def fn():
        X, names = AL.window(f, "d3_device_extra", "device_extra_daily", span, cols=cols_of("d3_device_extra", "device_extra_daily") ,
                             group="device_detail", aggs=("last", "max"))
        con = AL.con_()
        fl = sorted(str(x) for x in AL.table_dir("d3_device_extra", "device_extra_daily").glob("*.parquet") if x.stem <= AL.LAST_WEEK)
        top = con.execute(f"""SELECT tag FROM (SELECT DISTINCT pc_key, trim(unnest(string_split(lower(CAST(custom_tags AS VARCHAR)), ','))) AS tag
                               FROM read_parquet({fl}) WHERE date < DATE '2026-09-28') GROUP BY 1 ORDER BY count(*) DESC LIMIT 30""").df()["tag"].tolist()
        con.close()
        # the latest tag string per row (re-read as text: the coded value cannot be split)
        con = AL.con_()
        q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].astype(str).to_numpy(), "e": pd.to_datetime(f["end_day"].astype(int), unit="D").to_numpy()})
        q["s"] = q["e"] - pd.to_timedelta(span, unit="D")
        con.register("Q", q)
        con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
        lt = con.execute(f"""WITH t AS (SELECT pc_key, date, lower(CAST(custom_tags AS VARCHAR)) AS tags FROM read_parquet({fl}) WHERE pc_key IN (SELECT pc_key FROM H))
                             SELECT Q.i, arg_max(t.tags, t.date) AS tags FROM Q JOIN t ON t.pc_key = Q.host AND t.date BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)
                             GROUP BY Q.i""").df()
        con.close()
        tags = pd.Series([None] * len(f))
        tags.loc[lt["i"].to_numpy()] = lt["tags"].to_numpy()
        sets = tags.map(lambda s: {x.strip() for x in s.split(",")} if isinstance(s, str) else None)
        F = np.array([[np.nan if s is None else float(t in s) for t in top] for s in sets])
        return np.column_stack([X, F]), names + [f"device_detail__tag_{t}" for t in top]
    return cached("device_detail", fn)


def g_drivers(f, span):
    def fn():
        con = AL.con_()
        fl = sorted(str(x) for x in AL.table_dir("d3_drivers", "driver_class_daily").glob("*.parquet") if x.stem <= AL.LAST_WEEK)
        top = con.execute(f"""SELECT driver_class FROM read_parquet({fl}) WHERE kind = 'first_seen' AND date < DATE '2026-09-28'
                               GROUP BY 1 ORDER BY count(DISTINCT pc_key) DESC LIMIT 20""").df()["driver_class"].tolist()
        q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].astype(str).to_numpy(), "e": pd.to_datetime(f["end_day"].astype(int), unit="D").to_numpy()})
        q["s"] = q["e"] - pd.to_timedelta(span, unit="D")
        con.register("Q", q)
        con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
        con.execute(f"CREATE TABLE T AS SELECT pc_key, date, kind, driver_class, n_versions, n_drivers, driver_age_days_min, driver_age_days_max FROM read_parquet({fl}) WHERE pc_key IN (SELECT pc_key FROM H)")
        piv = ", ".join(f"sum(n_versions) FILTER (WHERE kind = 'first_seen' AND driver_class = '{c.replace(chr(39), chr(39) * 2)}') AS \"drivers__new_versions__{c}\"" for c in top)
        out = con.execute(f"""SELECT Q.i, {piv}, sum(n_versions) FILTER (WHERE kind = 'first_seen') AS drivers__new_versions__all,
                                     count(DISTINCT driver_class) FILTER (WHERE kind = 'first_seen') AS drivers__classes_changed,
                                     min(driver_age_days_min) AS drivers__age_min, max(driver_age_days_max) AS drivers__age_max,
                                     count(DISTINCT date) AS drivers__days
                              FROM Q JOIN T ON T.pc_key = Q.host AND T.date BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE) GROUP BY Q.i""").df()
        # a PC with no change in the window but a baseline row before it: 0 changes, not missing
        base = con.execute("""SELECT Q.i FROM Q JOIN T ON T.pc_key = Q.host AND T.kind = 'baseline' AND T.date <= CAST(Q.e AS DATE) GROUP BY Q.i""").df()["i"]
        con.close()
        full = pd.DataFrame({"i": np.arange(len(f))}).merge(out, on="i", how="left")
        seen = full["i"].isin(set(base))
        for c in full.columns:
            if c.startswith("drivers__new_versions") or c == "drivers__classes_changed":
                full.loc[seen, c] = full.loc[seen, c].fillna(0)
        full["drivers__days"] = np.where(seen | full["drivers__days"].notna(), full["drivers__days"].fillna(0) + seen.astype(int), 0)
        full = full.drop(columns="i")
        return full.to_numpy(float), list(full.columns)
    return cached("driver_classes", fn)


def g_users(f, span, top_only=False):
    """Logged-in users over the ISO weeks whose Sunday lies in the window [E - span, E] (no week after E).
    top user only = what the earlier pulls (fleet_users) kept per PC-week: the top user's days, distinct users,
    user-days; summarised over the window (mean / max) plus the distinct top users. all users (d3_users_all): the same
    plus what only the full list gives: distinct users over the whole window, the top user's share of the window's
    user-days, users seen in >= 2 weeks, and users of the last week not seen in the earlier weeks of the window."""
    name = "users_top" if top_only else "users_all"

    def fn():
        con = AL.con_()
        fl = sorted(str(x) for x in AL.table_dir("d3_users_all", "device_user_all_weekly").glob("*.parquet") if x.stem <= AL.LAST_WEEK)
        q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].astype(str).to_numpy(), "e": pd.to_datetime(f["end_day"].astype(int), unit="D").to_numpy()})
        q["s"] = q["e"] - pd.to_timedelta(span, unit="D")
        con.register("Q", q)
        con.register("H", pd.DataFrame({"pc_key": sorted(set(q["host"]))}))
        con.execute(f"""CREATE TABLE T AS SELECT pc_key, CAST(strptime(week || '-7', '%G-W%V-%u') AS DATE) AS wend, lower(CAST("user" AS VARCHAR)) AS u, days
                        FROM read_parquet({fl}) WHERE pc_key IN (SELECT pc_key FROM H)""")
        con.execute("""CREATE TABLE W AS SELECT pc_key, wend, arg_max(u, days) AS top_u, max(days) AS top_days, count(DISTINCT u) AS distinct_users,
                       sum(days) AS user_days FROM T GROUP BY 1, 2""")
        out = con.execute(f"""SELECT Q.i, avg(top_days) AS {name}__top_user_days_mean, max(top_days) AS {name}__top_user_days_max,
                                     avg(distinct_users) AS {name}__distinct_users_mean, max(distinct_users) AS {name}__distinct_users_max,
                                     avg(user_days) AS {name}__user_days_mean, max(user_days) AS {name}__user_days_max,
                                     count(DISTINCT top_u) AS {name}__distinct_top_users, count(*) AS {name}__days
                              FROM Q JOIN W ON W.pc_key = Q.host AND W.wend BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE) GROUP BY Q.i""").df()
        if not top_only:
            more = con.execute(f"""WITH w AS (SELECT Q.i, T.wend, T.u, T.days FROM Q JOIN T ON T.pc_key = Q.host AND T.wend BETWEEN CAST(Q.s AS DATE) AND CAST(Q.e AS DATE)),
                                        lw AS (SELECT i, max(wend) AS lw FROM w GROUP BY 1),
                                        pu AS (SELECT w.i, w.u, sum(w.days) AS d, count(DISTINCT w.wend) AS nw, min(w.wend) AS first_w FROM w GROUP BY 1, 2)
                                   SELECT pu.i, count(*) AS {name}__window_distinct_users, max(d) / sum(d) AS {name}__window_top_user_share,
                                          count(*) FILTER (WHERE nw >= 2) AS {name}__users_in_2plus_weeks,
                                          count(*) FILTER (WHERE first_w = lw.lw AND lw.lw > (SELECT min(wend) FROM w w2 WHERE w2.i = pu.i)) AS {name}__new_users_last_week
                                   FROM pu JOIN lw USING (i) GROUP BY pu.i""").df()
            out = out.merge(more, on="i", how="left")
        con.close()
        full = pd.DataFrame({"i": np.arange(len(f))}).merge(out, on="i", how="left").drop(columns="i")
        full[f"{name}__days"] = full[f"{name}__days"].fillna(0)
        return full.to_numpy(float), list(full.columns)
    return cached(name, fn)


def g_targets(f, span):
    parts = [g_table(f, span, "d3_targets", t, f"targets_{t}", cols=["tag_count"], aggs=("max",)) for t in
             ("tanium_targets", "slowness_tanium_targets", "stability_tanium_targets")]
    X = np.column_stack([p[0] for p in parts])
    names = [n for p in parts for n in p[1]]
    return X, names


def g_presence(f):
    def fn():
        reg = R.registry()
        ok = reg[~reg["ambiguous"].astype(bool)]
        n = ok.groupby("host")["pc_key"].nunique()
        hk = ok[ok["host"].isin(n[n == 1].index)].drop_duplicates("host").set_index("host")["pc_key"]     # short host of exactly one PC
        e = pd.to_datetime(f["end_day"].astype(int), unit="D")
        last_sunday = e - pd.to_timedelta((e.dt.weekday + 1) % 7, unit="D")       # the last full ISO week ending on or before E
        safe = R.iso_week(last_sunday)
        out, names = [], []
        for kind in ("drivers", "apps"):
            p = pd.read_parquet(ROOT / "data/incoming/fleet_names" / f"{kind}_presence.parquet")
            p = p[p["week"] <= AL.LAST_WEEK]
            p["pc_key"] = p["host"].map(hk)
            p = p.dropna(subset=["pc_key"]).drop(columns="host").drop_duplicates(["pc_key", "week"]).set_index(["pc_key", "week"])
            cols = [f"r{i}" for i in range(1, 101)]
            j = pd.DataFrame({"pc_key": f["host"].to_numpy(), "week": safe}).join(p[cols], on=["pc_key", "week"])
            out.append(j[cols].to_numpy(float))
            names += [f"presence_{kind}__{c}" for c in cols]
        X = np.column_stack(out)
        d = np.isfinite(X).any(axis=1).astype(float)
        X = np.nan_to_num(X, nan=0.0)
        X[d == 0] = np.nan
        return np.column_stack([X, d]), names + ["presence__days"]
    return cached("driver_app_presence", fn)


def groups(f, span):
    """name -> (X, names, note)."""
    g = {}
    g["driver_app_presence"] = (*g_presence(f), "Prompt 11c top-100 driver + top-100 app flags, safe week; data W31-W43")
    for t in ("storage_predictions", "stability_predictions", "slowness_predictions"):
        g[f"orion_{t}"] = (*g_table(f, span, "d3_predictions", t, f"orion_{t}"), "Orion prediction table read as of the window end")
    X = np.column_stack([g[f"orion_{t}"][0] for t in ("storage_predictions", "stability_predictions", "slowness_predictions")])
    g["orion_predictions_all"] = (X, [n for t in ("storage_predictions", "stability_predictions", "slowness_predictions") for n in g[f"orion_{t}"][1]],
                                  "the three Orion prediction tables together")
    g["remediation"] = (*g_table(f, span, "d3_remediation", "remediation_actions", "remediation",
                                 cols=["retry_count", "disk_free_gb_before", "disk_free_gb_after", "freed_mb", "cleanup_error_count", "user_profile_resolved",
                                       "duration_s", "action", "status", "remediation_tag"]), "remediated in the window (NEXT_DOWNLOADS item 2 b)")
    g["disk_latency"] = (*g_table(f, span, "d3_gpu_disk", "disk_latency_daily", "disk_latency"), "from 12 Aug")
    g["gpu"] = (*g_table(f, span, "d3_gpu_disk", "gpu_daily", "gpu"), "from 16 Apr")
    g["device_detail"] = (*g_device_extra(f, span), "device-detail columns, identifiers left out, 30 tag flags")
    g["category_scores"] = (*g_table(f, span, "d3_perf_category", "perf_category_daily", "category_scores", where=CAT_GAP),
                            "days 2 May - 20 Sep left out (Windows PCs have no rows then; gap at the source, D4-source closed)")
    g["driver_classes"] = (*g_drivers(f, span), "versions first seen per driver class (20 most common), driver age")
    g["ledger_app_perf"] = (*g_table(f, span, "d3_app_perf", "app_perf_daily", "ledger_app_perf"), "application performance for all PCs")
    g["ledger_app_perf_by_app"] = (*g_table(f, span, "d3_app_perf_by_app", "app_perf_by_app_daily", "ledger_app_perf_by_app", aggs=("mean", "max")), "12 applications")
    g["ledger_events"] = (*g_table(f, span, "d3_events", "events_daily", "ledger_events", aggs=("mean", "max")), "event categories for all PCs")
    g["ledger_netadapter"] = (*g_table(f, span, "d3_netadapter", "netadapter_daily", "ledger_netadapter", aggs=("max", "last")), "adapters by family")
    g["ledger_perf_extra"] = (*g_table(f, span, "d3_perf_extra", "perf_extra_daily", "ledger_perf_extra"), "ten performance-summary columns")
    g["ledger_system_events"] = (*g_table(f, span, "d3_system_events", "system_events_daily", "ledger_system_events", aggs=("mean", "max")),
                                 "every log and level, 25 event ids")
    g["ledger_users_all"] = (*g_users(f, span), "every logged-in user per week")
    g["ledger_targets"] = (*g_targets(f, span), "Orion action targets (days targeted, tags)")
    return g


def addon(name, f, x, X, mask, cfg, rows, note):
    """Add-on rule on the rows with data; returns the result dict."""
    fs, xs, Xs = f[mask].reset_index(drop=True), x[mask], X[mask]
    val = [v for v in R.VAL_WEEKS if 0 < fs.loc[fs["week"] == v, "label_hw"].sum() < (fs["week"] == v).sum()]
    r = {"note": note, "inputs": int(X.shape[1]), "rows_with_data": int(mask.sum()), "cases_with_data": int(fs["label_hw"].sum()),
         "validation_rows": {v: int((fs["week"] == v).sum()) for v in R.VAL_WEEKS}, "validation_cases": {v: int(fs.loc[fs["week"] == v, "label_hw"].sum()) for v in R.VAL_WEEKS},
         "training_rows_with_data": {v: int(((fs["week"] < v) & ~fs[f"purge_{v}"].fillna(False)).sum()) for v in R.VAL_WEEKS}}
    if len(val) < 4 or min(r["training_rows_with_data"].values()) < 200:
        r["decision"] = "cannot be judged by the add-on rule (a validation week without cases or too few training rows with data)"
        rows.append(G.row(STUDY, f"add-on {name}", note, "", "rows_with_data", r["rows_with_data"], r["decision"], SRC))
        return r
    full = bool(mask.all())
    base = "base__all" if full else f"base__{name}"
    for sd in SEEDS:
        b = R.run(base, fs, xs, ref=(fs, xs), study=STUDY, cfg=cfg, seed=sd)
        a = R.run(f"add__{name}", fs, xs, ref=(fs, xs, Xs), extra_x=Xs, study=STUDY, cfg=cfg, seed=sd)
        R.log_variant(b, STUDY, f"add-on {name}: 135 inputs on the rows with data", "135 inputs")
        R.log_variant(a, STUDY, f"add-on {name}: 135 inputs + group on the rows with data", f"135 + {name} ({X.shape[1]})")
    c = R.paired_ci(STUDY, f"add__{name}", base, seeds=SEEDS)
    better = int(sum(g > 0 for g in c["fold_gains"]))
    kept = c["mean_gain"] >= 0.02 and better >= 3
    r.update({**c, "better_folds": better, "decision": "kept (add-on rule)" if kept else "not kept"})
    rows += [G.row(STUDY, f"add-on {name} (seed-averaged, rows with data)", f"135 + {name} vs 135", k, m, v, r["decision"], SRC)
             for k, m, v in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                             ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]
             + [(fo, "auc_gain", g) for fo, g in zip(R.VAL_WEEKS, c["fold_gains"])]]
    G.log(f"{name}: {c['mean_gain']:+.4f} {better}/4 CI {c['ci95']} rows {mask.sum():,} -> {r['decision']}")
    return r


def pool_topk(f, x, P, pnames, k, cfg, rows):
    """Per fold: rank the pool by a v6 Random Forest's impurity importance on the fold's training rows; add the top k."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    y = f["label_hw"].to_numpy(int)
    sel = {}
    for v in R.VAL_WEEKS:
        p = GX / f"pool_rank_{v}.json"
        if not p.exists():
            tr = (f["week"] < v).to_numpy() & ~f[f"purge_{v}"].fillna(False).to_numpy(bool)
            Z = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([x[tr], P[tr]]))
            rf = RandomForestClassifier(n_estimators=400, max_depth=None, max_features="sqrt", min_samples_leaf=5, class_weight="balanced",
                                        n_jobs=-1, random_state=0).fit(Z, y[tr])
            imp = rf.feature_importances_[x.shape[1]:]
            p.write_text(json.dumps([int(i) for i in np.argsort(-imp)]))
        sel[v] = json.loads(p.read_text())[:k]
    for sd in SEEDS:
        parts, folds = [], []
        for v in R.VAL_WEEKS:
            Xk = P[:, sel[v]]
            r = R.run(f"pool_top{k}_{v}", f, x, ref=(f, x, Xk), extra_x=Xk, study=STUDY, cfg=cfg, seed=sd, val_weeks=[v])
            folds += r["folds"]
            parts.append(pd.read_parquet(ROOT / r["predictions"]))
        d = R.PRED / STUDY.replace(" ", "_")
        pd.concat(parts).to_parquet(d / f"pool_top{k}__s{sd}.parquet", index=False)
        R.log_variant({"name": f"pool_top{k}", "seed": sd, "folds": folds}, STUDY, f"extras pool top {k} (per-fold importance)", f"135 + pool top {k}")
        R.run("base__all", f, x, ref=(f, x), study=STUDY, cfg=cfg, seed=sd)
    c = R.paired_ci(STUDY, f"pool_top{k}", "base__all", seeds=SEEDS)
    better = int(sum(g > 0 for g in c["fold_gains"]))
    kept = c["mean_gain"] >= 0.02 and better >= 3
    res = {**c, "better_folds": better, "decision": "kept (add-on rule)" if kept else "not kept",
           "selected_per_fold": {v: [pnames[i] for i in sel[v]] for v in R.VAL_WEEKS}}
    rows += [G.row(STUDY, f"extras pool top {k} (seed-averaged, all R1 rows)", f"135 + pool top {k} vs 135", kk, m, vv, res["decision"], SRC)
             for kk, m, vv in [("mean of 4 folds", "auc_gain", c["mean_gain"]), ("folds better", "count", better),
                               ("bootstrap 95% low", "auc_gain", c["ci95"][0]), ("bootstrap 95% high", "auc_gain", c["ci95"][1])]
             + [(fo, "auc_gain", g) for fo, g in zip(R.VAL_WEEKS, c["fold_gains"])]]
    G.log(f"pool top {k}: {c['mean_gain']:+.4f} {better}/4 -> {res['decision']}")
    return res


def remediation_tests(f, x, X, names, cfg, rows):
    """NEXT_DOWNLOADS item 2: (a) remediated PCs per week among positives / negatives; (b) the add-on test is run as
    the group 'remediation'; here the folds with remediated rows marked: AUC inside remediated / not remediated rows;
    (c) the known-problem rule with 'Orion target in the last 14 days' added: precision of the top 50 / 100 of each
    validation week with known-problem rows removed, with and without the targeted rows also removed."""
    out = {}
    rem = np.nan_to_num(X[:, names.index("remediation__days")]) > 0
    t = f.assign(rem=rem)
    out["a_per_week"] = {w: {"positives": int(g["label_hw"].sum()), "positives_remediated": int((g["rem"] & (g["label_hw"] == 1)).sum()),
                             "negatives": int((g["label_hw"] == 0).sum()), "negatives_remediated": int((g["rem"] & (g["label_hw"] == 0)).sum())}
                         for w, g in t.groupby("week")}
    for w, v in out["a_per_week"].items():
        for k, n in v.items():
            rows.append(G.row(STUDY, "remediation (a): remediated in the window, per week", k, w, "count", n, "information", SRC))
    d = R.PRED / STUDY.replace(" ", "_")
    ps = [pd.read_parquet(d / f"base__all__s{s}.parquet") for s in SEEDS]
    p = ps[0][ps[0]["eval"] == "ref"].reset_index(drop=True)
    p["score"] = np.mean([q[q["eval"] == "ref"]["score"].to_numpy() for q in ps], axis=0)
    key = f[["host", "ref_date", "week"]].assign(rem=rem, known=f["known"].to_numpy(bool)).rename(columns={"host": "pc_key"})
    p = p.merge(key, on=["pc_key", "ref_date", "week"], how="left")
    from sklearn.metrics import roc_auc_score
    out["b_inside"] = {}
    for v in R.VAL_WEEKS:
        q = p[p["week"] == v]
        o = {}
        for nm, m in (("remediated", q["rem"] == True), ("not remediated", q["rem"] != True)):  # noqa: E712
            y = q.loc[m, "label"].to_numpy(int)
            o[nm] = {"rows": int(m.sum()), "cases": int(y.sum()), "auc": float(roc_auc_score(y, q.loc[m, "score"])) if 0 < y.sum() < len(y) else None}
            if o[nm]["auc"] is not None:
                rows.append(G.row(STUDY, "remediation (b): AUC inside remediated / not remediated validation rows (base model)", nm, v, "auc", o[nm]["auc"], "information", SRC))
        out["b_inside"][v] = o
    # (c) Orion targets in the 14 days before the window end
    con = duckdb.connect()
    tg = []
    for t_ in ("tanium_targets", "slowness_tanium_targets", "stability_tanium_targets"):
        fl = sorted(str(x_) for x_ in AL.table_dir("d3_targets", t_).glob("*.parquet") if x_.stem <= AL.LAST_WEEK)
        tg.append(con.execute(f"SELECT DISTINCT pc_key, date FROM read_parquet({fl}) WHERE pc_key IS NOT NULL").df())
    con.close()
    tg = pd.concat(tg).drop_duplicates()
    q = f[["host", "ref_date", "week", "end_day"]].reset_index().rename(columns={"host": "pc_key"})
    m = q.merge(tg, on="pc_key")
    m["dd"] = (pd.to_datetime(m["date"]) - pd.Timestamp("1970-01-01")).dt.days
    hit = set(m[(m["dd"] > m["end_day"] - 14) & (m["dd"] <= m["end_day"])]["index"])
    key = f[["host", "ref_date", "week"]].assign(targeted=[i in hit for i in range(len(f))]).rename(columns={"host": "pc_key"})
    p = p.merge(key, on=["pc_key", "ref_date", "week"], how="left")
    out["c_list"] = {}
    for v in R.VAL_WEEKS:
        q = p[p["week"] == v]
        o = {"targeted_rows": int(q["targeted"].sum()), "targeted_cases": int(q.loc[q["targeted"] == True, "label"].sum())}  # noqa: E712
        for nm, keep in (("known-problem rows removed", ~q["known"].fillna(False)), ("known-problem or Orion-targeted rows removed", ~(q["known"].fillna(False) | q["targeted"].fillna(False)))):
            qq = q[keep].sort_values("score", ascending=False)
            for kk in (50, 100):
                o[f"{nm} p@{kk}"] = float(qq["label"].head(kk).mean())
                rows.append(G.row(STUDY, "remediation (c): alert-list precision with the known-problem rule", f"{nm}, top {kk}", v, "precision", o[f"{nm} p@{kk}"], "information", SRC))
        out["c_list"][v] = o
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    lb, mc, cfg = settings()
    tm = G.Timer(STUDY + (" " + a.only if a.only else ""))
    f, x, _ = R.build_at({}, "R1", lb, mc)
    span = lb - 3
    out = G.RUN / "step6_addons.json"
    res = json.loads(out.read_text()) if out.exists() else {}
    res["settings"] = {"lookback": lb, "mincov": mc, "model": cfg}
    rows = []
    gs = groups(f, span)
    only = a.only.split(",") if a.only else list(gs)
    for name in only:
        if name not in gs:
            continue
        X, names, note = gs[name]
        tg = G.Timer(f"{STUDY} {name}")
        res[name] = addon(name, f, x, X, has(X, names), cfg, rows, note)
        tg.done()
        out.write_text(json.dumps(res, indent=1, default=str))
    for name in ("certificates", "user_profiles"):
        res[name] = {"decision": "cannot be tested", "reason": "Prompt D3 pulled them from 14 Oct (the source keeps no earlier days); the folds end on 27 Sep and "
                     "W40-W43 are never read, so no training or validation row has data. Possible once the folds move past mid-October with labels "
                     "(a later fold whose validation weeks start after 14 Oct + the window)."}
        rows.append(G.row(STUDY, f"add-on {name}", "data from 14 Oct only", "", "rows_with_data", 0, "cannot be tested", SRC))
    if not a.only or "remediation_tests" in only:
        Xr, nr, _ = gs["remediation"]
        R.run("base__all", f, x, ref=(f, x), study=STUDY, cfg=cfg, seed=0)
        for sd in SEEDS:
            R.run("base__all", f, x, ref=(f, x), study=STUDY, cfg=cfg, seed=sd)
        res["remediation_tests"] = remediation_tests(f, x, Xr, nr, cfg, rows)
    if not a.only or "pool" in only:
        P = np.column_stack([gs[n][0] for n in gs if n != "orion_predictions_all"])
        pn = [c for n in gs if n != "orion_predictions_all" for c in gs[n][1]]
        res["pool"] = {"inputs": int(P.shape[1])}
        for k in (25, 50, 100, 200):
            res[f"pool_top{k}"] = pool_topk(f, x, P, pn, k, cfg, rows)
            out.write_text(json.dumps(res, indent=1, default=str))
    G.add_rows(rows)
    out.write_text(json.dumps(res, indent=1, default=str))
    tm.done()


if __name__ == "__main__":
    main()
