#!/usr/bin/env python3
"""v5 production stages (run_all.py stages 11, 12, 15, 16). Writes ONLY to models/v5/, reports/v5/ and the given
runs/ folder; never to artifacts/ or outputs/ (v4 stays as it is, selectable with SERVING_VERSION: v4).

  python3 scripts/v5_production.py train_freeze  --run DIR   # fit on W35-W39 with the chosen settings, calibrate, freeze
  python3 scripts/v5_production.py locked_test   --run DIR   # score W40-W41 (locked) and W42-W43 (live) ONCE
  python3 scripts/v5_production.py daily         --run DIR   # alert list for the latest telemetry day
  python3 scripts/v5_production.py monitoring    --run DIR   # drift of inputs and scores vs training

Settings: artifacts/v5/tuned_params.json (tuning on the v5 forward folds) and artifacts/v5/addons.json (add-on
contests: kept input groups, combined model). Labels: the label version of configs/labels.yaml (v5 = DECISION.md).
"""

import argparse
import hashlib
import json
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import calibration as CAL  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()
MODELS, REPORTS = OUT["models"], OUT["reports"]
TUNED, ADDONS = OUT["tuned_params"], OUT["tuned_params"].parent / "addons.json"
FEATURES = OUT.get("features", C.DATA / "features")
M_PRIOR = 20.0


def rel(p):
    """Path relative to the project when it is inside it (as printed in reports), else as is."""
    p = Path(p)
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def sha(p, chunk=1 << 22):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def settings():
    t = json.loads(TUNED.read_text())
    a = json.loads(ADDONS.read_text()) if ADDONS.exists() else {"kept_groups": [], "combined_model": False}
    return t, a


def predictor_cfg(t):
    cfg = dict(t["predictor"])
    p = dict(cfg["params"])
    if "clf__n_estimators" in p:                     # P12: production fits use at least STABLE_TREES trees
        p["clf__n_estimators"] = max(p["clf__n_estimators"], C.STABLE_TREES)
    return {**cfg, "params": p}


def group_cols(frame, groups):
    """Join the kept input groups (data/features/<group>/) onto the examples (host, ref_date, role)."""
    cols = []
    for g in groups:
        f = pd.concat([pd.read_parquet(p) for p in sorted((FEATURES / g).glob("*.parquet"))], ignore_index=True)
        f = f.drop(columns=["week"]).drop_duplicates(["host", "ref_date", "role"])
        f["ref_date"] = pd.to_datetime(f["ref_date"])
        new = [c for c in f.columns if c not in ("host", "ref_date", "role")
               and c not in ("personal__earlier_callers", "personal__earlier_caller_tickets")]   # leaky (addon script)
        frame = frame.merge(f, on=["host", "ref_date", "role"], how="left")
        cols += new
    return frame, cols


_STORE = {}


def shared_store():
    """One telemetry store for every model scored in a locked-test run (v6 fleet: ~31M PC-days; three separate copies
    pushed the machine into swap). Same data as V5.build's own store with include_test=True."""
    if "all" not in _STORE:
        from orion_ew.features import features as F_
        _STORE["all"] = F_.TelemetryStore(ST.telemetry_v5(until=None, pools=("main", "fresh")))
    return _STORE["all"]


def examples(t, a, include_test):
    w = t["window"]
    frame, st = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=include_test,
                         log=lambda *x: None, store=shared_store() if include_test else None)
    frame, extra = group_cols(frame, a.get("kept_groups", []))
    cols = list(C.FEATURE_COLS) + (list(C.PROFILE_COLS) if t.get("features", {}).get("profile") else []) + extra
    return frame, cols, st


def model_rate(train, frame, label="label_hw"):
    """PC-model baseline: smoothed device-health rate of the PC's model (profile code) among training examples."""
    key = "profile_model"
    p0 = train[label].mean()
    g = train.groupby(key)[label].agg(["sum", "count"])
    sm = (g["sum"] + M_PRIOR * p0) / (g["count"] + M_PRIOR)
    return frame[key].map(sm).fillna(p0).to_numpy(float), {"prior": float(p0), "models": int(len(g))}


def current_model():
    cur = MODELS / "CURRENT.json"
    if not cur.exists():
        sys.exit("no frozen v5 model: run train_freeze first")
    d = MODELS / json.loads(cur.read_text())["folder"]
    return joblib.load(d / "model.joblib"), d


# ---------------------------------------------------------------------------------------------------- stage 11
def train_freeze(run):  # noqa: C901
    t, a = settings()
    frame, cols, st = examples(t, a, include_test=False)
    train = frame[frame["role"] == "train"].reset_index(drop=True)
    SP.check_no_leak(train.drop(columns=[c for c in cols if c not in train]), "v5 train_freeze")
    x, y = train[cols].to_numpy(float), train["label_hw"].to_numpy(int)
    cfg, profile = predictor_cfg(t), bool(t.get("features", {}).get("profile"))
    fit = lambda xx, yy: E.build_predictor(cfg, profile=profile).fit(xx, yy)        # noqa: E731
    base = fit(x, y)
    oof, folds = CAL.inner_oof(x, y, fit)
    method = t.get("calibration", {}).get("method", "platt")
    cm = CAL.CalibratedModel(method, base, oof, y, folds)
    learn = cm.calibrated_oof(oof, folds)
    combo = None
    if a.get("combined_model"):                        # risk score + PC-model ticket rate (logistic stack, OOF-fit)
        from sklearn.linear_model import LogisticRegression
        r, _ = model_rate(train, train)
        combo = LogisticRegression().fit(np.column_stack([learn, r]), y)
    stamp = f"{date.today():%Y-%m-%d}"
    d = MODELS / stamp
    i = 2
    while d.exists():                                  # a freeze is never overwritten
        d, i = MODELS / f"{stamp}_{i}", i + 1
    d.mkdir(parents=True)
    rate_tab = train.groupby("profile_model")["label_hw"].agg(["sum", "count"]).reset_index()
    joblib.dump({"model": cm, "feature_cols": cols, "combined": combo, "settings": t, "addons": a,
                 "predictor": cfg, "calibration": method, "label_version": ST.label_version(),
                 "model_rate_table": rate_tab, "model_rate_prior": float(y.mean())}, d / "model.joblib", compress=3)
    shutil.copy2(TUNED, d / "tuned_params.json")
    if ADDONS.exists():
        shutil.copy2(ADDONS, d / "addons.json")
    card = {"frozen_at": datetime.now().isoformat(timespec="seconds"), "protocol": SP.describe(),
            "label_version": ST.label_version(), "training_weeks": SP.P["final_training_weeks"],
            "label_cutoff": SP.P["label_cutoff"], "rows": int(len(train)), "device_health": int(y.sum()),
            "inputs": len(cols), "input_groups": a.get("kept_groups", []), "combined_model": bool(combo is not None),
            "predictor": cfg, "window": t["window"], "calibration": method,
            "train_oof_auc": float(EV.roc_auc_score(y, oof)) if hasattr(EV, "roc_auc_score") else None,
            "build": {k: v for k, v in st.items() if k != "window"}}
    (d / "model_card.json").write_text(json.dumps(card, indent=1, default=str))
    rows = [(f.name, f.stat().st_size, sha(f)) for f in sorted(d.iterdir()) if f.is_file()]
    (d / "MANIFEST.md").write_text(f"# Frozen {SP.VARIANT} model\n\n" + f"*Frozen {card['frozen_at']} by scripts/v5_production.py "
                                   "train_freeze. Never retrained or overwritten.*\n\n| file | bytes | sha256 |\n|---|---:|---|\n"
                                   + "\n".join(f"| {n} | {b:,} | `{h}` |" for n, b, h in rows) + "\n")
    (MODELS / "CURRENT.json").write_text(json.dumps({"folder": d.name, "frozen_at": card["frozen_at"]}, indent=1))
    (run / "train_freeze.json").write_text(json.dumps({**card, "folder": rel(d),
                                                       "files": rows}, indent=1, default=str))
    print(f"frozen {SP.VARIANT} model -> {rel(d)} ({len(train):,} rows, {int(y.sum())} device health, "
          f"{len(cols)} inputs)")


# ---------------------------------------------------------------------------------------------------- stage 12
def metrics(y, s):
    y, s = np.asarray(y, int), np.asarray(s, float)
    if y.min() == y.max():
        return {"n": int(len(y)), "positives": int(y.sum()), "roc_auc": None}
    nb = 1000 if len(y) <= 50_000 else 200              # fleet groups (v6): 200 stratified resamples + DeLong CI
    a = EV.auc_with_ci(y, s, n_boot=nb)
    p = EV.pr_auc_with_ci(y, s, n_boot=nb)
    return {"n": int(len(y)), "positives": int(y.sum()), "roc_auc": a["value"], "ci_low": a["ci_low"],
            "ci_high": a["ci_high"], "delong_ci": [a["delong_ci_low"], a["delong_ci_high"]], "n_boot": nb,
            "pr_auc": p["value"], "base_rate": p["base_rate"]}


def v4_scores(frame):
    """The saved v4 model (models/v4/, labels up to 13 Sep) on the same examples, with its own 30-day window."""
    v4 = joblib.load(ROOT / "models" / "v4" / "model.joblib")
    m = v4["models"]["hw"]
    cols = v4.get("feature_cols", C.FEATURE_COLS)
    f4, _ = V5.build(lookback=30, min_coverage=3, include_test=True, log=lambda *x: None, store=shared_store())
    f4 = f4[["host", "ref_date", "role"] + list(cols)]
    j = frame[["host", "ref_date", "role"]].merge(f4, on=["host", "ref_date", "role"], how="left")
    ok = j[list(cols)].notna().any(axis=1).to_numpy()
    s = np.full(len(j), np.nan)
    s[ok] = m.predict_proba(j.loc[ok, list(cols)].to_numpy(float))[:, 1]
    return s


def reference_scores(frame, version="v5"):
    """A frozen earlier v5 model (models/<version>/CURRENT.json) on the same examples, with its own window and input
    groups (v5 and v5.1 kept none)."""
    d = ROOT / "models" / version
    b = joblib.load(d / json.loads((d / "CURRENT.json").read_text())["folder"] / "model.joblib")
    w = b["settings"]["window"]
    f5, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=True, log=lambda *x: None,
                     store=shared_store())
    f5, cols = group_cols(f5, b["addons"].get("kept_groups", [])) if b["addons"].get("kept_groups") else (f5, [])
    cols = b["feature_cols"]
    j = frame[["host", "ref_date", "role"]].merge(f5[["host", "ref_date", "role"] + list(cols)],
                                                  on=["host", "ref_date", "role"], how="left")
    ok = j[list(cols)].notna().any(axis=1).to_numpy()
    s = np.full(len(j), np.nan)
    s[ok] = b["model"].predict_proba(j.loc[ok, list(cols)].to_numpy(float))[:, 1]
    return s


def locked_test(run):  # noqa: C901
    name = SP.VARIANT                                   # "v5" or "v5.1": the model this run froze
    weeks = SP.open_locked_test(f"{name}: score the locked test W40-W41 and the live check W42-W43 once")
    bundle, mdir = current_model()
    t, a = bundle["settings"], bundle["addons"]
    frame, cols, st = examples(t, a, include_test=True)
    frame = frame[~frame["known_problem"] | (frame["role"] == "train")].reset_index(drop=True)
    SP.check_population(frame, "v5_production.locked_test")
    train = frame[frame["role"] == "train"]
    ev = frame[frame["role"] != "train"].reset_index(drop=True)
    s = bundle["model"].predict_proba(ev[cols].to_numpy(float))[:, 1]
    rate, rate_info = model_rate(train, ev)
    if bundle.get("combined") is not None:
        s_comb = bundle["combined"].predict_proba(np.column_stack([s, rate]))[:, 1]
    else:
        s_comb = None
    s4 = v4_scores(ev)
    refs = ["v5.3"] if name.startswith("v6") else \
        [v for v in ("v5", "v5.1") if v != name and name != "v5" and not (name == "v5.1" and v == "v5.1")]
    ref = bool(refs)
    ev = ev.assign(**{f"score_{name}": s}, score_model_rate=rate, score_v4=s4,
                   **{f"score_{v}": reference_scores(ev, v) for v in refs},
                   **({"score_combined": s_comb} if s_comb is not None else {}))
    res = {"opened_weeks": weeks, "model": name, "model_folder": rel(mdir), "label_version": bundle["label_version"],
           "population": SP.population(), "model_rate_baseline": rate_info, "groups": {}}

    def delong(d, a_, b_):
        ok = d[f"score_{b_}"].notna()
        t_ = EV.delong_test(d.loc[ok, "label_hw"].to_numpy(int), d.loc[ok, f"score_{a_}"].to_numpy(float),
                            d.loc[ok, f"score_{b_}"].to_numpy(float))
        return {**t_, "n": int(ok.sum())}

    def block(gname, d):
        r = {name: metrics(d["label_hw"], d[f"score_{name}"]),
             "pc_model_baseline": metrics(d["label_hw"], d["score_model_rate"])}
        if "score_combined" in d:
            r["combined"] = metrics(d["label_hw"], d["score_combined"])
        if d["label_hw"].nunique() == 2:
            r[f"delong_{name}_vs_pc_model_baseline"] = delong(d.rename(columns={"score_model_rate": "score_base"}),
                                                              name, "base")
        for other in ["v4"] + refs:
            ok = d[f"score_{other}"].notna()
            if ok.any() and d.loc[ok, "label_hw"].nunique() == 2:
                r[f"{other}_same_rows"] = metrics(d.loc[ok, "label_hw"], d.loc[ok, f"score_{other}"])
                r[f"{name}_same_rows_as_{other}"] = metrics(d.loc[ok, "label_hw"], d.loc[ok, f"score_{name}"])
                r[f"delong_{name}_vs_{other}"] = delong(d, name, other)
        if name == "v5" and "v4_same_rows" in r:            # v5 run: keep the old key names
            r["v5_same_rows"] = r.pop("v5_same_rows_as_v4")
        res["groups"][gname] = r

    for role, label in (("test", "locked test W40-W41"), ("live", "live check W42-W43")):
        d = ev[ev["role"] == role]
        block(f"{label}: all PCs", d)
        block(f"{label}: unseen PCs", d[~d["seen"]])
        block(f"{label}: all PCs vs clean negatives", d[(d["label_hw"] == 1) | (d["label_any"] == 0)])
    if ref:                                    # inside the ticket-PC pull: device health vs other tickets
        from v5_addon_contests import store_subpull
        sp = ev["host"].map(store_subpull()).fillna("other")
        for role, label in (("test", "locked test W40-W41"), ("live", "live check W42-W43")):
            for pull in ("sep_incident_pull", "option_a_topup"):
                d = ev[(ev["role"] == role) & (sp == pull) & (ev["label_any"] == 1)]
                if len(d) and d["label_hw"].nunique() == 2:
                    block(f"{label}: inside the {pull} pull (device health vs other tickets)", d)
    if ST.fleet():                             # v6: PCs never in a store pull (never looked at before) vs store PCs
        store_keys = set(pd.read_parquet(C.DAILY / "pcs.parquet")["pc_key"])
        st_ = ev["host"].isin(store_keys)
        for role, label in (("test", "locked test W40-W41"), ("live", "live check W42-W43")):
            d = ev[ev["role"] == role]
            block(f"{label}: never-store PCs", d[~st_[d.index]])
            block(f"{label}: never-store PCs, unseen", d[~st_[d.index] & ~d["seen"]])
            block(f"{label}: store PCs", d[st_[d.index]])
    lt = ev[ev["role"] == "test"]
    fresh = pd.concat([lt[(lt["label_hw"] == 1) & ~lt["seen"]], ev[ev["role"] == "fresh_test"]])
    if (ev["role"] == "fresh_test").any():
        block("fresh-PC test W40-W41 (unseen positives vs fresh-control negatives)", fresh)
    out = OUT["locked_test"] / f"{date.today():%Y-%m-%d}"
    out.mkdir(parents=True, exist_ok=True)
    keep = ["host", "ref_date", "week", "role", "seen", "pull", "label_hw", "label_any", "known_problem",
            f"score_{name}", "score_v4", "score_model_rate"] + [f"score_{v}" for v in refs] \
        + (["score_combined"] if s_comb is not None else [])
    ev[[c for c in keep if c in ev]].to_parquet(out / "predictions.parquet")
    (out / "results.json").write_text(json.dumps(res, indent=1, default=str))
    shutil.copy2(out / "results.json", run / "locked_test_results.json")
    r4 = lambda v: None if v is None else round(v, 4)                      # noqa: E731
    for k, v in res["groups"].items():
        m = v[name]
        line = f"{k:<75} n {m['n']:>6} pos {m['positives']:>4} {name} {r4(m['roc_auc'])} | baseline " \
               f"{r4(v['pc_model_baseline']['roc_auc'])}"
        for other in ["v4"] + refs:
            if f"{other}_same_rows" in v and f"delong_{name}_vs_{other}" in v:
                d_ = v[f"delong_{name}_vs_{other}"]
                line += f" | {other} {r4(v[f'{other}_same_rows']['roc_auc'])} p={d_.get('p_value', d_.get('p')):.3g}"
        print(line)


# ---------------------------------------------------------------------------------------------------- stage 15
def daily(run):
    bundle, mdir = current_model()
    t = bundle["settings"]
    cols = bundle["feature_cols"]
    if any(c not in list(C.FEATURE_COLS) + list(C.PROFILE_COLS) for c in cols):
        print("note: kept input groups are scored only where their files cover the day (example keys)")
    w = t["window"]
    tel = ST.telemetry_v5(None, ("main",))
    tel["date"] = pd.to_datetime(tel["date"])
    end = tel["date"].max()
    store = F.TelemetryStore(tel)
    hosts = sorted(set(store.index) & ST.usable_pcs_v5(("main",), population="all"))   # every PC in operation
    x, cov = F.feature_matrix(store, hosts, [F.to_day(end)] * len(hosts), w["lookback"] - C.GAP)
    ok = cov >= w["min_coverage"]
    frame = pd.DataFrame(x[ok], columns=C.FEATURE_COLS)
    frame.insert(0, "host", np.asarray(hosts)[ok])
    if any(c in cols for c in C.PROFILE_COLS):
        reg = ST.pcs_v5().set_index("pc_key")
        frame[C.PROFILE_COLS] = V5._profile_codes(frame["host"], np.full(len(frame), F.to_day(end)),
                                                  ST.profile_history_v5(None), reg)
    for c in cols:
        if c not in frame:
            frame[c] = np.nan
    risk = bundle["model"].predict_proba(frame[cols].to_numpy(float))[:, 1]
    inc = ST.tickets_v5()
    known = F.recent_ticket_hosts(inc[inc["host"] != ""], end)
    from orion_ew.models import model as M
    list_day = end
    if getattr(C, "LIST_CADENCE", "daily") == "weekly":   # v6: tiers from the latest Monday's ranking (weekly list)
        list_day = end - pd.Timedelta(days=end.weekday())
        xl, cl = F.feature_matrix(store, list(frame["host"]), [F.to_day(list_day)] * len(frame), w["lookback"] - C.GAP)
        okl = cl >= w["min_coverage"]
        rl = np.full(len(frame), np.nan)
        fl = pd.DataFrame(xl, columns=C.FEATURE_COLS)
        for c in cols:
            if c not in fl:
                fl[c] = np.nan
        rl[okl] = bundle["model"].predict_proba(fl.loc[okl, cols].to_numpy(float))[:, 1]
        known_l = F.recent_ticket_hosts(inc[inc["host"] != ""], list_day)
        tier, edge = M.capacity_tiers(rl, frame["host"].isin(known_l).to_numpy())
    else:
        tier, edge = M.capacity_tiers(risk, frame["host"].isin(known).to_numpy())
    reg = ST.pcs_v5().set_index("pc_key")
    al = pd.DataFrame({"host": frame["host"], "risk": risk, "tier": tier, "coverage_days": cov[ok],
                       "status": np.where(frame["host"].isin(known), "known problem", "new"),
                       "model": frame["host"].map(reg["model"]), "manufacturer": frame["host"].map(reg["manufacturer"]),
                       "chassis_type": frame["host"].map(reg["chassis_type"]),
                       "operating_system": frame["host"].map(reg["operating_system"]),
                       "disk_pct_last": frame.get("disk_pct_last"), "disk_free_last": frame.get("disk_free_last"),
                       "mem_util_mean": frame.get("mem_util_mean"), "cpu_util_mean": frame.get("cpu_util_mean"),
                       "crash_count_mean": frame.get("crash_count_mean"), "uptime_last": frame.get("uptime_last"),
                       "window_end": end, "list_day": list_day, "scored_at": pd.Timestamp.now(),
                       "model_version": SP.VARIANT})
    al = al.sort_values("risk", ascending=False).reset_index(drop=True)
    al.insert(0, "rank", np.arange(1, len(al) + 1))
    # every column of the v4 alert list, so the dashboard and API views work on v5 (explanation columns empty:
    # the v5 run does not rebuild the knowledge-graph patterns, root-cause memory or Shapley drivers per alert)
    import pyarrow.parquet as pq
    v4 = ROOT / "artifacts" / "alerts.parquet"
    if v4.exists():
        for f in pq.read_schema(v4):
            if f.name in al:
                continue
            t = str(f.type)
            al[f.name] = ([[] for _ in range(len(al))] if t.startswith("list") else 0 if "int" in t
                          else np.nan if "double" in t or "float" in t else pd.NaT if "timestamp" in t else None)
    out = REPORTS / "daily"
    out.mkdir(parents=True, exist_ok=True)
    al.to_parquet(out / f"alerts_{end:%Y-%m-%d}.parquet", index=False)
    al.to_parquet(REPORTS / "alerts.parquet", index=False)
    summ = {"window_end": str(end.date()), "list_day": str(list_day.date()),
            "list_cadence": getattr(C, "LIST_CADENCE", "daily"), "scored": int(len(al)), "tiers": al["tier"].value_counts().to_dict(),
            "model_folder": rel(mdir), "model_version": SP.VARIANT}
    (run / "daily.json").write_text(json.dumps(summ, indent=1, default=str))
    print(summ)


# ---------------------------------------------------------------------------------------------------- stage 16
def monitoring(run):
    bundle, mdir = current_model()
    t = bundle["settings"]
    frame, cols, _ = examples(t, bundle["addons"], include_test=False)
    train = frame[frame["role"] == "train"]
    al = pd.read_parquet(REPORTS / "alerts.parquet")
    tel = ST.telemetry_v5(None, ("main",))
    tel["date"] = pd.to_datetime(tel["date"])
    end = tel["date"].max()
    store = F.TelemetryStore(tel)
    hosts = list(al["host"])
    x, _ = F.feature_matrix(store, hosts, [F.to_day(end)] * len(hosts), t["window"]["lookback"] - C.GAP)
    now = pd.DataFrame(x, columns=C.FEATURE_COLS)
    tab = EV.psi_table(train[C.FEATURE_COLS], now, C.FEATURE_COLS)
    tab = tab.sort_values("psi", ascending=False) if "psi" in tab else tab
    s_train = bundle["model"].predict_proba(train[bundle["feature_cols"]].to_numpy(float))[:, 1]
    score_psi = EV.psi(s_train, al["risk"].to_numpy(float))
    status = "ALERT" if score_psi > 0.25 else "WATCH" if score_psi > 0.10 else "OK"
    out = REPORTS / "monitoring"
    out.mkdir(parents=True, exist_ok=True)
    tab.to_csv(out / f"psi_{end:%Y-%m-%d}.csv", index=False)
    lines = [f"# v5 monitoring ({end:%Y-%m-%d})", "", f"Model `{rel(mdir)}`. Score PSI training -> latest "
             f"day: **{score_psi:.3f}** ({status}; > 0.10 watch, > 0.25 alert).", "", "Top input drift (PSI):", "",
             "```", tab.head(15).to_string(index=False), "```"]
    (out / "MONITORING.md").write_text("\n".join(lines) + "\n")
    (run / "monitoring.json").write_text(json.dumps({"score_psi": score_psi, "status": status,
                                                     "top": tab.head(10).to_dict("records")}, indent=1, default=str))
    print(f"score PSI {score_psi:.3f} -> {status}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["train_freeze", "locked_test", "daily", "monitoring"])
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v5"))
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    {"train_freeze": train_freeze, "locked_test": locked_test, "daily": daily, "monitoring": monitoring}[a.stage](run)


if __name__ == "__main__":
    main()
