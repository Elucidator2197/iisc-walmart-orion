#!/usr/bin/env python3
"""v6 studies on the forward folds (Prompt 12 steps 1-5; ORION_VARIANT=v6). Nothing after the label cut-off (27 Sep)
is read: horizons and follow-up are cut there.

  python3 scripts/v6_studies.py types        # 1: fold AUC per issue type; a model trained on telemetry-visible types
  python3 scripts/v6_studies.py ownnormal    # 2: each PC against its own normal (z-scores), add-on contest
  python3 scripts/v6_studies.py modelrate    # 3: the PC model's device-health rate (per fold) as one input
  python3 scripts/v6_studies.py survival     # 4: Cox and random survival forest vs the classifier's risk
  python3 scripts/v6_studies.py listdesign   # 5: alert-list design on fleet-wide lists

Settings: the Prompt 11 choice (outputs/tuning_v6/runs/2026-10-23: Random Forest, 45 / 7, missing as missing), 400
trees as in tuning. Writes reports/v6/studies/<study>.json and the run folder.
"""

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.models import model as M  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()["reports"] / "studies"
TYPES = {"Disk / Storage": "disk or storage", "Crash / Freeze": "crash or freeze", "Boot / Power": "boot or power",
         "Performance / Slowness": "slow performance", "Hardware Fault": "hardware fault",
         "Network": "PC's own network adapter"}


def settings():
    r = sorted((SP.outputs()["tuning"] / "runs").glob("*"))[-1]
    rj = lambda n: json.loads((r / f"{n}_results.json").read_text())["decision"]      # noqa: E731
    return rj("1_windows"), rj("2_predictor")


def frame():
    w, cfg = settings()
    f, _ = V5.build(lookback=w["lookback"], min_coverage=w["min_coverage"], include_test=False, log=lambda *x: None)
    d, _ = M.target_frame(f[f["role"] == "train"], "hw")
    d = d.reset_index(drop=True)
    SP.check_population(d, "v6_studies")
    return d, w, cfg


def save(name, res, run):
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (OUT / f"{name}.json", run / f"{name}.json"):
        p.write_text(json.dumps(res, indent=1, default=str))


def fit(cfg, x, y):
    return E.build_predictor(cfg).fit(x, y)


# ------------------------------------------------------------------------------------------------------ 1. types
def types(run):
    d, w, cfg = frame()
    x, y, wk = d[C.FEATURE_COLS].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy()
    typ = d["issue_type"].fillna("None").to_numpy()
    folds = SP.cv_folds(wk)
    scores = []
    for tr, va in folds:
        scores.append((va, fit(cfg, x[tr], y[tr]).predict_proba(x[va])[:, 1]))
    res = {"settings": {"window": w, "predictor": cfg}, "types": {}}
    for t, name in TYPES.items():
        aucs, n = [], 0
        for va, s in scores:
            pos = (y[va] == 1) & (typ[va] == t)
            keep = pos | (y[va] == 0)
            n += int(pos.sum())
            aucs.append(float(roc_auc_score(pos[keep], s[keep])) if pos.sum() else np.nan)
        res["types"][name] = {"issue_type": t, "cases_validation": n, "cases_train_all_weeks": int(((y == 1) & (typ == t)).sum()),
                              "fold_aucs": aucs, "mean": float(np.nanmean(aucs)) if n else None}
        print(name, n, [None if a != a else round(a, 3) for a in aucs], flush=True)
    other = (y == 1) & ~np.isin(typ, list(TYPES))
    res["types"]["other"] = {"cases_train_all_weeks": int(other.sum()), "issue_types": sorted(set(typ[other]))}
    visible = [t for t, name in TYPES.items() if (res["types"][name]["mean"] or 0) > 0.60]
    res["visible_types"] = visible
    # model trained on the visible types only: other device-health rows left out of training (neither class)
    vis_all, vis_vis, std_vis = [], [], []
    for (tr, va), (_, s_std) in zip(folds, scores):
        keep_tr = tr[(y[tr] == 0) | np.isin(typ[tr], visible)]
        s = fit(cfg, x[keep_tr], y[keep_tr]).predict_proba(x[va])[:, 1]
        vis_all.append(float(roc_auc_score(y[va], s)))
        m = (y[va] == 0) | np.isin(typ[va], visible)
        vis_vis.append(float(roc_auc_score(y[va][m], s[m])))
        std_vis.append(float(roc_auc_score(y[va][m], s_std[m])))
    std_all = [float(roc_auc_score(y[va], s)) for va, s in scores]
    res["visible_only_model"] = {"fold_aucs_all_device_health": vis_all, "mean_all": float(np.mean(vis_all)),
                                 "fold_aucs_visible_types": vis_vis, "mean_visible": float(np.mean(vis_vis))}
    res["standard_model"] = {"fold_aucs_all_device_health": std_all, "mean_all": float(np.mean(std_all)),
                             "fold_aucs_visible_types": std_vis, "mean_visible": float(np.mean(std_vis))}
    print("visible", visible, res["visible_only_model"]["mean_all"], res["standard_model"]["mean_all"],
          res["visible_only_model"]["mean_visible"], res["standard_model"]["mean_visible"])
    save("types", res, run)


# ------------------------------------------------------------------------------------------------- 2. own normal
def own_normal_features(d, w):
    """Per reading: z of the last 3 days' mean against the rest of the window, and against the PC's previous 30 days
    (the 30 days before the last 3). 15 x 2 inputs + days / has-data."""
    store = F.TelemetryStore(ST.telemetry_v5(until=SP.label_cutoff()))
    span = w["lookback"] - C.GAP
    out = np.full((len(d), len(C.METRICS) * 2), np.nan)
    days = np.zeros(len(d), int)
    for i, (h, ref) in enumerate(zip(d["host"], d["ref_date"])):
        if h not in store.index:
            continue
        end = F.to_day(ref) - C.GAP
        dd, v = store.window(h, end, span)
        if not len(dd):
            continue
        days[i] = len(dd)
        last = dd > end - 3
        rest, prev = ~last, (dd > end - 33) & ~last
        if not last.any() or rest.sum() < 2:
            continue
        with np.errstate(all="ignore"):
            ml = np.nanmean(v[last], axis=0)
            for j, m in ((0, rest), (1, prev)):
                if m.sum() < 2:
                    continue
                mu, sd = np.nanmean(v[m], axis=0), np.nanstd(v[m], axis=0)
                z = np.where(sd > 0, (ml - mu) / np.where(sd > 0, sd, 1), np.where(ml == mu, 0.0, np.nan))
                out[i, j::2] = np.clip(z, -10, 10)
    cols = [f"own__{m}__z_{k}" for m in C.METRICS for k in ("rest", "prev30")]
    f = pd.DataFrame(out, columns=cols)
    f["own__days"] = days
    f["own__has_data"] = (days > 3).astype(int)
    return f, cols + ["own__days", "own__has_data"]


def contest(d, cfg, extra_x, name):
    from v5_addon_contests import fold_scores
    x0 = d[C.FEATURE_COLS].to_numpy(float)
    y, wk = d["label_hw"].to_numpy(int), d["week"].to_numpy()
    base = fold_scores(x0, y, wk, cfg, False)
    sc = fold_scores(np.column_stack([x0, extra_x]), y, wk, cfg, False)
    gains = [a - b for a, b in zip(sc, base)]
    adopt, mean, nb, rule = SP.addon_adopt(gains)
    print(name, [round(g, 4) for g in gains], round(mean, 4), nb, adopt, flush=True)
    return {"baseline_fold_aucs": base, "with_fold_aucs": sc, "gains": gains, "mean_gain": mean, "better_weeks": nb,
            "kept": adopt, "rule": rule, "mean_with": float(np.mean(sc)), "mean_baseline": float(np.mean(base))}


def ownnormal(run):
    d, w, cfg = frame()
    t0 = time.time()
    f, cols = own_normal_features(d, w)
    hd = f["own__has_data"].to_numpy() == 1
    res = {"inputs": cols, "has_data": float(hd.mean()),
           "coverage_by_week": pd.Series(hd).groupby(d["week"].to_numpy()).mean().round(4).to_dict(),
           "coverage_by_class": pd.Series(hd).groupby(d["label_hw"].to_numpy()).mean().round(4).to_dict(),
           "seconds_features": round(time.time() - t0)}
    res.update(contest(d, cfg, f[cols].to_numpy(float), "own normal"))
    save("own_normal", res, run)


# ------------------------------------------------------------------------------------------------- 3. model rate
def modelrate(run):
    d, w, cfg = frame()
    x0 = d[C.FEATURE_COLS].to_numpy(float)
    y, wk, mdl = d["label_hw"].to_numpy(int), d["week"].to_numpy(), d["profile_model"].to_numpy()
    base, sc = [], []
    for lab, tr, va in SP.fold_masks(wk):
        tri, vai = np.flatnonzero(tr), np.flatnonzero(va)
        p0 = y[tri].mean()
        g = pd.DataFrame({"m": mdl[tri], "y": y[tri]}).groupby("m")["y"].agg(["sum", "count"])
        sm = (g["sum"] + 20 * p0) / (g["count"] + 20)
        # training rows: leave-one-out (the row's own label is not in its rate)
        s_tr, c_tr = pd.Series(mdl[tri]).map(g["sum"]).to_numpy(), pd.Series(mdl[tri]).map(g["count"]).to_numpy()
        r_tr = (s_tr - y[tri] + 20 * p0) / (c_tr - 1 + 20)
        r_va = pd.Series(mdl[vai]).map(sm).fillna(p0).to_numpy()
        m0 = fit(cfg, x0[tri], y[tri])
        base.append(float(roc_auc_score(y[vai], m0.predict_proba(x0[vai])[:, 1])))
        m1 = fit(cfg, np.column_stack([x0[tri], r_tr]), y[tri])
        sc.append(float(roc_auc_score(y[vai], m1.predict_proba(np.column_stack([x0[vai], r_va]))[:, 1])))
        print(lab, round(base[-1], 4), round(sc[-1], 4), flush=True)
    gains = [a - b for a, b in zip(sc, base)]
    adopt, mean, nb, rule = SP.addon_adopt(gains)
    res = {"input": "smoothed (m = 20) device-health rate of the PC's hardware model in the fold's training weeks "
                    "(leave-one-out on training rows)", "baseline_fold_aucs": base, "with_fold_aucs": sc, "gains": gains,
           "mean_gain": mean, "better_weeks": nb, "kept": adopt, "rule": rule, "mean_with": float(np.mean(sc))}
    print(res["mean_gain"], adopt)
    save("model_rate", res, run)


# ------------------------------------------------------------------------------------------------------ 4. survival
def cohorts(store, hosts, tk_hw, days, w, n_neg, seed=0):
    """One cohort per scoring day: every population PC with >= min_coverage days in the window ending that day; time
    to its first device-health ticket after the day, censored at the cut-off. All PCs with an event + n_neg others."""
    cut = SP.label_cutoff() + pd.Timedelta(days=1)
    first = tk_hw.groupby("host")["opened_at"].apply(list)
    rng = np.random.default_rng(seed)
    out = []
    for day in days:
        x, cov = F.feature_matrix(store, hosts, [F.to_day(day)] * len(hosts), w["lookback"] - C.GAP)
        ok = cov >= w["min_coverage"]
        h = np.asarray(hosts)[ok]
        t = np.full(len(h), np.nan)
        for i, k in enumerate(h):
            for o in first.get(k, []):
                if day < o < cut:
                    t[i] = (o.normalize() - day).days or 0.5
                    break
        ev = ~np.isnan(t)
        neg = np.flatnonzero(~ev)
        pick = np.r_[np.flatnonzero(ev), rng.choice(neg, min(n_neg, len(neg)), replace=False)]
        cens = (cut - pd.Timedelta(days=1) - day).days
        out.append(pd.DataFrame({"host": h[pick], "day": day, "event": ev[pick], "time": np.where(ev[pick], t[pick], cens),
                                 "weight": np.where(ev[pick], 1.0, len(neg) / min(n_neg, len(neg)))})
                   .join(pd.DataFrame(x[ok][pick], columns=C.FEATURE_COLS)))
    return pd.concat(out, ignore_index=True)


def survival(run):
    from lifelines import CoxPHFitter
    from sksurv.ensemble import RandomSurvivalForest
    from sksurv.metrics import concordance_index_censored
    from sklearn.impute import SimpleImputer
    d, w, cfg = frame()
    x, y, wk = d[C.FEATURE_COLS].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy()
    store = F.TelemetryStore(ST.telemetry_v5(until=SP.label_cutoff()))
    hosts = sorted(set(store.index) & ST.usable_pcs_v5(("main",)))
    tk = ST.tickets_v5(until=SP.label_cutoff())
    tk_hw = tk[(tk["host"] != "") & tk["is_hardware"].astype(bool)].sort_values("opened_at")
    weeks = ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]
    days = {wk_: pd.Timestamp.fromisocalendar(2026, int(wk_[-2:]), 3) for wk_ in weeks}
    t0 = time.time()
    cache = run / "survival_cohorts.parquet"
    if cache.exists():
        co = pd.read_parquet(cache)
    else:
        co = cohorts(store, hosts, tk_hw, list(days.values()), w, n_neg=6000)
        co.to_parquet(cache, index=False)
    print("cohorts", len(co), int(co["event"].sum()), round(time.time() - t0), flush=True)
    rows = []
    for (tr, va), vw in zip(SP.cv_folds(wk), weeks[1:]):
        vday = days[vw]
        train = co[co["day"] < vday].copy()
        # training follow-up is cut at the validation day (later events are not known then)
        lim = (vday - train["day"]).dt.days
        late = train["event"] & (train["time"] > lim)
        train.loc[late, "event"] = False
        train["time"] = np.minimum(train["time"], lim)
        test = co[co["day"] == vday]
        imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(train[C.FEATURE_COLS])
        xtr, xte = imp.transform(train[C.FEATURE_COLS]), imp.transform(test[C.FEATURE_COLS])
        sd = xtr.std(0)
        keep = sd > 1e-9                                 # constant columns (e.g. a reading missing all fold) out
        mu = xtr.mean(0)
        ztr, zte = ((xtr - mu) / np.where(keep, sd, 1))[:, keep], ((xte - mu) / np.where(keep, sd, 1))[:, keep]
        cols = [c for c, k in zip(C.FEATURE_COLS, keep) if k]
        cox = CoxPHFitter(penalizer=2.0)
        cox.fit(pd.DataFrame(ztr, columns=cols).assign(T=train["time"].to_numpy(), E=train["event"].to_numpy(),
                                                       W=train["weight"].to_numpy()),
                duration_col="T", event_col="E", weights_col="W", robust=False, fit_options={"step_size": 0.5})
        r_cox = cox.predict_partial_hazard(pd.DataFrame(zte, columns=cols)).to_numpy()
        ys = np.array(list(zip(train["event"].astype(bool), train["time"].astype(float))), dtype=[("e", bool), ("t", float)])
        rsf = RandomSurvivalForest(n_estimators=200, min_samples_leaf=20, max_features="sqrt", n_jobs=-1, random_state=0)
        rsf.fit(xtr, ys, sample_weight=train["weight"].to_numpy())
        r_rsf = rsf.predict(xte)
        clf = fit(cfg, x[tr], y[tr])
        r_clf = clf.predict_proba(test[C.FEATURE_COLS].to_numpy(float))[:, 1]
        e, t = test["event"].astype(bool).to_numpy(), test["time"].to_numpy(float)
        c = lambda r: float(concordance_index_censored(e, t, r)[0])                    # noqa: E731
        rows.append({"validation_week": vw, "day": str(vday.date()), "train_rows": int(len(train)),
                     "train_events": int(train["event"].sum()), "test_rows": int(len(test)), "test_events": int(e.sum()),
                     "follow_up_days": int((SP.label_cutoff() - vday).days), "cox": c(r_cox),
                     "random_survival_forest": c(r_rsf), "classifier_risk": c(r_clf)})
        print(rows[-1], flush=True)
    res = {"design": "cohorts on the Wednesday of W35-W39: every population PC with >= min days of data, all PCs with a "
                     "device-health ticket after the day (to 27 Sep) + 6,000 others (weighted); time = days to the first "
                     "device-health ticket, censored at 27 Sep (21 Oct is after the cut-off: not read); training cohorts "
                     "censored at the validation day; Cox (lifelines, penalizer 2.0, the standardised non-constant inputs of the 135), random "
                     "survival forest (scikit-survival 0.23.1, 200 trees, leaf 20), classifier = the fold's Random Forest",
           "folds": rows, **{f"mean_{k}": float(np.mean([r[k] for r in rows])) for k in ("cox", "random_survival_forest",
                                                                                         "classifier_risk")}}
    save("survival", res, run)


# ---------------------------------------------------------------------------------------------------- 5. list design
def listdesign(run):
    d, w, cfg = frame()
    x, y, wk = d[C.FEATURE_COLS].to_numpy(float), d["label_hw"].to_numpy(int), d["week"].to_numpy()
    cut = SP.label_cutoff()
    end = cut + pd.Timedelta(days=1)
    store = F.TelemetryStore(ST.telemetry_v5(until=cut))
    hosts = sorted(set(store.index) & ST.usable_pcs_v5(("main",)))
    tk = ST.tickets_v5(until=cut)
    tk = tk[tk["host"] != ""].sort_values("opened_at")
    sizes, horizons = (50, 100, 500), (7, 14, 30)
    rows = []
    for (tr, va), vw in zip(SP.cv_folds(wk), ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]):
        clf = fit(cfg, x[tr], y[tr])
        mon = pd.Timestamp.fromisocalendar(2026, int(vw[-2:]), 1)
        for day in (mon, mon + pd.Timedelta(days=2), mon + pd.Timedelta(days=4)):       # Mon, Wed, Fri
            xf, cov = F.feature_matrix(store, hosts, [F.to_day(day)] * len(hosts), w["lookback"] - C.GAP)
            ok = cov >= w["min_coverage"]
            h = np.asarray(hosts)[ok]
            p = clf.predict_proba(xf[ok])[:, 1]
            recent = set(tk.loc[(tk["opened_at"].dt.normalize() > day - pd.Timedelta(days=C.RECENT_TICKET_DAYS))
                                & (tk["opened_at"].dt.normalize() <= day), "host"])
            new = ~pd.Series(h).isin(recent).to_numpy()
            hn, pn = h[new], p[new]
            order = np.argsort(-pn)
            after = tk[(tk["opened_at"] > day + pd.Timedelta(days=1)) & (tk["opened_at"] < end)]
            for hz in horizons:
                lim = min(day + pd.Timedelta(days=hz + 1), end)
                win = after[after["opened_at"] < lim]
                dh_first = win[win["is_hardware"].astype(bool)].groupby("host")["opened_at"].min()
                any_t = set(win["host"])
                is_dh = pd.Series(hn).isin(dh_first.index).to_numpy()
                is_any = pd.Series(hn).isin(any_t).to_numpy()
                base, base_any = is_dh.mean(), is_any.mean()
                for n in sizes:
                    top = order[:n]
                    hits = is_dh[top]
                    warn = [(dh_first[k].normalize() - day).days for k in hn[top][hits]]
                    rows.append({"week": vw, "day": str(day.date()), "weekday": day.day_name()[:3], "horizon": hz,
                                 "effective_horizon_days": int((lim - day).days - 1), "size": n,
                                 "pcs_scored": int(new.sum()), "hits": int(hits.sum()), "precision": float(hits.mean()),
                                 "recall": float(hits.sum() / max(1, is_dh.sum())), "base_rate": float(base),
                                 "lift": float(hits.mean() / base) if base else None,
                                 "precision_any_ticket": float(is_any[top].mean()),
                                 "lift_any_ticket": float(is_any[top].mean() / base_any) if base_any else None,
                                 "mean_warning_days": float(np.mean(warn)) if warn else None, "warnings": warn})
            print(vw, day.date(), [(r["horizon"], r["size"], r["hits"]) for r in rows[-9:]], flush=True)
    r = pd.DataFrame(rows)
    summ = []
    for cadence, sel in (("daily", r), ("weekly (Monday list, kept 7 days)", r[r["weekday"] == "Mon"])):
        for (hz, n), g in sel.groupby(["horizon", "size"]):
            warn = [x_ for ws in g["warnings"] for x_ in ws]
            per_day = n if cadence == "daily" else n / 7
            summ.append({"cadence": cadence, "horizon": int(hz), "size": int(n), "lists": int(len(g)),
                         "precision": float(g["hits"].sum() / (n * len(g))), "recall": float(g["recall"].mean()),
                         "lift": float((g["hits"].sum() / (n * len(g))) / g["base_rate"].mean()),
                         "precision_any_ticket": float(g["precision_any_ticket"].mean()),
                         "mean_warning_days": float(np.mean(warn)) if warn else None,
                         "median_warning_days": float(np.median(warn)) if warn else None,
                         "false_alarms_per_day": float(per_day * (1 - g["hits"].sum() / (n * len(g)))),
                         "effective_horizon_days": [int(g["effective_horizon_days"].min()), int(g["effective_horizon_days"].max())]})
    s = pd.DataFrame(summ)
    ok = s[(s["median_warning_days"].fillna(0) >= 3)]
    best = ok.sort_values(["precision", "lift"], ascending=False).iloc[0].to_dict() if len(ok) else None
    res = {"design": "fleet-wide lists from each fold's model (trained on the weeks before) on Mon / Wed / Fri of the "
                     "validation week; known problems excluded; hits = a linked device-health ticket after the day within "
                     "the horizon, cut at 27 Sep (effective horizon given); exact fleet counts, so no reweighting needed",
           "per_list": rows, "summary": summ, "chosen": best,
           "rule": "best precision among designs whose median warning is >= 3 days"}
    print(s.drop(columns=["effective_horizon_days"]).round(4).to_string())
    print("chosen", best)
    save("list_design", res, run)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["types", "ownnormal", "modelrate", "survival", "listdesign"])
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v6_studies"))
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    if not ST.fleet():
        sys.exit("run with ORION_VARIANT=v6")
    {"types": types, "ownnormal": ownnormal, "modelrate": modelrate, "survival": survival,
     "listdesign": listdesign}[a.what](run)


if __name__ == "__main__":
    main()
