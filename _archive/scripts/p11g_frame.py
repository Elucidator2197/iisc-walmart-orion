#!/usr/bin/env python3
"""Prompt 11g frame R1 on the rebuilt data (data/fleet_2026-10-25, data/tickets_2026-10-25), and the training /
scoring harness of every 11g study. Choices on the folds only; W40-W43 never read (tickets cut at the 27 Sep label
cut-off from the W05-W39 week files, telemetry days before 28 Sep).

Frame R1 (Prompt 11f, DECISIONS 11f F3), now from W05:
  * Saturday part, W05-W34: reference day = the week's Saturday; positive = a device-health ticket (v5 labels) opened
    in the `horizon` days from the reference day (14); healthy = every other population PC with >= 7 days of data in
    the 46 days ending `gap` (3) days before the reference day, sampled at `per_case` (50) per case per week by the
    salted hash 'v6-sample' of the PC key; links full name / short name / serial / PC name in the text (no caller);
    PCs with a physical-damage ticket in the label window left out;
  * v6 part, W35-W39: Prompt 11's design (v5_dataset.assign + sample_healthy: one example per PC, first device-health
    ticket by the cut-off; half the clean PCs held out; physical damage left out), tickets from 23 Aug 23:00 (what
    data/examples_v6 was built from);
  * population = registry in_population (Windows desktops / laptops + retired); the v6 part the 'in' group;
  * fold-safe answer windows: for validation week V, Saturday rows whose label window reaches V's Monday are left out
    of that fold's training.
Folds: validate W36, W37, W38, W39 (v6 design rows), train on every earlier week. Inputs: the 135 inputs at the chosen
window (default 45 days = 42-day span, >= 7 days of data; rows below are dropped, counted). Model default: the v6
Random Forest (balanced, unlimited depth, sqrt, leaf 5, 400 trees, missing as missing), seed 0.
The all-Saturday frame (option all_sat) uses the Saturday design for every week up to `sat_last` and no v6 part; its
folds validate the last four weeks (setup rechecks of step 1).
"""

import hashlib
import json
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("ORION_VARIANT", "v6")
import p11g_common as G  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402

RUN = G.RUN
CACHE = RUN / "cache"
PRED = RUN / "predictions"
for d in (CACHE, PRED):
    d.mkdir(parents=True, exist_ok=True)
FLEET, TICK = G.FLEET2, G.TICKETS2
CUTOFF = pd.Timestamp("2026-09-28")
VAL_WEEKS = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
V6_WEEKS = ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]
LINKS = ("full name", "short name", "serial", "text name")
SEED = 0
RF = {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": None, "clf__max_features": "sqrt",
                                               "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"}
R1 = {"sat_first": 5, "sat_last": 34, "dow": 6, "horizon": 14, "gap": 3, "per_case": 50, "sat_label": "v5", "links": LINKS,
      "phys_excl": True, "salt_by_week": False, "purge": True, "v6_from": pd.Timestamp("2026-08-23 23:00"), "v6_share": 0.5,
      "all_sat": False, "no_sat": False, "pop_extra": (), "sat_pop_base": "in_population", "v6_pop_base": "in", "val_weeks": VAL_WEEKS, "extra_links": None}
EPOCH = np.datetime64("1970-01-01", "D")
_M = {}


def to_day(ts):
    return int((np.datetime64(pd.Timestamp(ts).date(), "D") - EPOCH).astype(int))


def _u(key, salt):
    return int(hashlib.sha256(f"{key}|{salt}".encode()).hexdigest()[:15], 16) / 16 ** 15


def iso_week(ts):
    iso = pd.to_datetime(pd.Series(ts)).dt.isocalendar()
    return (iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)).to_numpy()


def duck():
    import duckdb
    con = duckdb.connect(config={"threads": 8, "memory_limit": "8GB", "max_temp_directory_size": "4GB"})
    con.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    con.execute("SET preserve_insertion_order=false")
    return con


def registry():
    if "reg" not in _M:
        _M["reg"] = pd.read_parquet(FLEET / "pcs.parquet")
    return _M["reg"]


def population(extra=(), base="in_population"):
    r = registry()
    b = r["in_population"] if base == "in_population" else r["exclusion"].eq(base)
    return set(r.loc[b | r["exclusion"].isin(extra), "pc_key"])


def tickets():
    p = CACHE / "tickets.parquet"
    if "tk" in _M:
        return _M["tk"]
    if p.exists():
        _M["tk"] = pd.read_parquet(p)
        return _M["tk"]
    cols = ["number", "opened_at_ts", "is_device_health", "issue_type", "resolution", "cmdb_ci", "u_serial_number", "u_ci_class_name",
            "caller_id", "short_description", "description", "source_week"]
    wk = [f"2026-W{w:02d}" for w in range(5, 40)]
    t = pd.concat([pd.read_parquet(TICK / f"{w}.parquet", columns=cols) for w in wk if (TICK / f"{w}.parquet").exists()], ignore_index=True)
    t["number"] = t["number"].astype(str)
    t["opened_at"] = pd.to_datetime(t.pop("opened_at_ts"))
    t = t[t["opened_at"] < CUTOFF].drop_duplicates("number").reset_index(drop=True)
    lab = pd.concat([pd.read_parquet(TICK / "labels" / f"{w}.parquet") for w in wk if (TICK / "labels" / f"{w}.parquet").exists()], ignore_index=True)
    v5 = lab[lab["label_version"] == "v5"].drop_duplicates("number").set_index("number")
    t["dh_v4"] = t.pop("is_device_health").astype(bool)
    t["issue_v4"] = t.pop("issue_type").astype(str)
    t["dh_v5"] = t["number"].map(v5["is_device_health"]).fillna(False).astype(bool)
    t["issue_v5"] = t["number"].map(v5["issue_type"]).astype(str)
    t["physical_damage"] = t["number"].map(v5["physical_damage"]).fillna(False).astype(bool)
    lk = pd.read_parquet(TICK / "ticket_links.parquet").drop_duplicates("number", keep="last").set_index("number")
    t["pc_key"] = t["number"].map(lk["pc_key_fleet"])
    t["link"] = t["number"].map(lk["link_fleet"]).fillna("none").astype(str)
    t["day"] = t["opened_at"].dt.normalize()
    for c in ("resolution", "cmdb_ci", "u_serial_number", "u_ci_class_name", "caller_id", "short_description", "description", "source_week"):
        t[c] = t[c].astype(str)
    t.to_parquet(p, index=False)
    _M["tk"] = t
    return t


def tickets_o(o):
    """tickets() with the extra links of option `extra_links` (a parquet of number, pc_key, link; step 8) filled in for
    tickets that have no PC under the rule in use; their link names are then accepted with the variant's links."""
    t = tickets()
    if not o.get("extra_links"):
        return t, o["links"]
    x = pd.read_parquet(o["extra_links"]).drop_duplicates("number").set_index("number")
    t = t.copy()
    free = ~t["link"].isin(LINKS) & t["number"].isin(x.index)
    t.loc[free, "pc_key"] = t.loc[free, "number"].map(x["pc_key"])
    t.loc[free, "link"] = t.loc[free, "number"].map(x["link"])
    return t, tuple(o["links"]) + tuple(sorted(set(x["link"])))


def ref_day(w, dow, year=2026):
    return date.fromisocalendar(year, w, dow)


def sat_coverage(dow, gap, weeks):
    """Eligibility count: days of data in the 46 days [ref - gap - 45, ref - gap] (Prompt 11c's rule)."""
    p = CACHE / f"sat_cov_d{dow}_g{gap}.parquet"
    have = pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=["pc_key", "days", "week"])
    need = [w for w in weeks if f"2026-W{w:02d}" not in set(have["week"])]
    if need:
        con = duck()
        parts = [have] if len(have) else []
        for w in need:
            end = ref_day(w, dow) - timedelta(days=gap)
            start = end - timedelta(days=45)
            fl = sorted({str(FLEET / "telemetry" / f"{(start + timedelta(days=i)).isocalendar()[0]}-W{(start + timedelta(days=i)).isocalendar()[1]:02d}.parquet")
                         for i in range(0, 47)})
            fl = [f for f in fl if Path(f).exists()]
            d = con.execute(f"""SELECT pc_key, count(DISTINCT date) AS days FROM read_parquet({fl})
                                WHERE date >= DATE '{start}' AND date <= DATE '{end}' GROUP BY 1""").df()
            d["week"] = f"2026-W{w:02d}"
            parts.append(d)
        have = pd.concat(parts, ignore_index=True)
        have.to_parquet(p, index=False)
    return have


def sat_rows(o):
    pop = population(o["pop_extra"], o["sat_pop_base"])
    t, links = tickets_o(o)
    t = t[t["pc_key"].isin(pop) & t["link"].isin(links)]
    lab = "dh_" + o["sat_label"]
    weeks = list(range(o["sat_first"], o["sat_last"] + 1))
    cov = sat_coverage(o["dow"], o["gap"], weeks)
    out, st = [], {}
    for w in weeks:
        wk = f"2026-W{w:02d}"
        ref = pd.Timestamp(ref_day(w, o["dow"]))
        last = ref + pd.Timedelta(days=o["horizon"] - 1)
        if last >= CUTOFF:                                   # labels only as known on 27 Sep
            last = CUTOFF - pd.Timedelta(days=1)
        win = t[(t["day"] >= ref) & (t["day"] <= last)]
        dh = win[win[lab]].sort_values("opened_at").drop_duplicates("pc_key")
        any_pcs = set(win["pc_key"])
        c = cov[(cov["week"] == wk) & (cov["days"] >= 7)]
        elig = set(c["pc_key"]) & pop
        phys = set(win.loc[win["physical_damage"], "pc_key"]) if o["phys_excl"] else set()
        dh_f = sorted((set(dh["pc_key"]) & elig) - phys)
        healthy = sorted(elig - set(dh["pc_key"]) - phys)
        rate = min(1.0, o["per_case"] * len(dh_f) / len(healthy)) if dh_f and healthy else 1.0
        salt = f"v6-sample|{wk}" if o["salt_by_week"] else "v6-sample"
        samp = [h for h in healthy if _u(h, salt) < rate]
        dmap = dh.set_index("pc_key")
        for h in dh_f:
            out.append((h, ref, 1, 1, wk, 1.0, dmap.at[h, "number"], dmap.at[h, "opened_at"], "sat", last))
        for h in samp:
            out.append((h, ref, 0, int(h in any_pcs), wk, 1.0 / rate, "", pd.NaT, "sat", last))
        st[wk] = {"dh_in_window": int(dh["pc_key"].nunique()), "cases": len(dh_f), "eligible": len(elig), "healthy_candidates": len(healthy),
                  "rate": rate, "healthy_sampled": len(samp), "physical_damage_left_out": len(phys & elig), "label_last_day": str(last.date())}
    f = pd.DataFrame(out, columns=["host", "ref_date", "label_hw", "label_any", "week", "sample_weight", "incident_number", "ticket_opened",
                                   "part", "label_end"])
    return f, st


def v6_rows(o):
    from orion_ew.features import v5_dataset as V5
    pop = population(o["pop_extra"], o["v6_pop_base"])
    t, links = tickets_o(o)
    t = t[t["pc_key"].isin(pop) & t["link"].isin(links) & (t["opened_at"] >= o["v6_from"])]
    tk = pd.DataFrame({"host": t["pc_key"].to_numpy(), "opened_at": t["opened_at"].to_numpy(), "is_hardware": t["dh_v5"].to_numpy(),
                       "issue_type": t["issue_v5"].to_numpy(), "resolution": t["resolution"].to_numpy(), "number": t["number"].to_numpy()})
    if o["phys_excl"]:
        tk["physical_damage"] = t["physical_damage"].to_numpy()
    old = V5.V5["clean_pc_test_share"]
    V5.V5["clean_pc_test_share"] = o["v6_share"]
    try:
        rows, st = V5.assign(tk, pop, set(), False)
    finally:
        V5.V5["clean_pc_test_share"] = old
    rows, st["sampling"] = V5.sample_healthy(rows, o["per_case"])
    rows = rows[rows["week"].isin(V6_WEEKS)].reset_index(drop=True)
    f = pd.DataFrame({"host": rows["host"], "ref_date": pd.to_datetime(rows["ref_date"]), "label_hw": rows["label_hw"], "label_any": rows["label_any"],
                      "week": rows["week"], "sample_weight": rows["sample_weight"], "incident_number": rows["incident_number"].astype(str),
                      "ticket_opened": pd.NaT, "part": "v6", "label_end": pd.to_datetime(rows["ref_date"])})
    f["ticket_opened"] = f["incident_number"].map(t.set_index("number")["opened_at"])
    return f, st


def build(o=None, name="R1", span=42, mincov=7):
    """(frame, inputs, stats) of a variant: rows of both parts with the 135 inputs at `span`; rows with fewer than
    `mincov` days of data in the window dropped (counted)."""
    o = {**R1, **(o or {})}
    p = CACHE / f"rows_{name}.parquet"
    if p.exists():
        f = pd.read_parquet(p)
        st = json.loads((CACHE / f"rows_{name}.json").read_text())
    else:
        a, sa = (pd.DataFrame(), {}) if o["no_sat"] else sat_rows(o)
        b, sb = (pd.DataFrame(), {}) if o["all_sat"] else v6_rows(o)
        f = pd.concat([x for x in (a, b) if len(x)], ignore_index=True)
        f["ref_date"] = pd.to_datetime(f["ref_date"])
        f["label_end"] = pd.to_datetime(f["label_end"])
        f["label_hw"] = f["label_hw"].astype(int)
        f["sample_weight"] = f["sample_weight"].astype(float)
        f["end_day"] = [to_day(r) - o["gap"] for r in f["ref_date"]]
        f["known"] = known_flag(f, o["gap"])
        if o["purge"]:
            for v in o["val_weeks"]:
                mon = pd.Timestamp(date.fromisocalendar(2026, int(v[-2:]), 1))
                f[f"purge_{v}"] = (f["part"] == "sat").to_numpy() & (f["label_end"] >= mon).to_numpy() & (f["week"] < v).to_numpy()
        st = {"sat": sa, "v6": {k: v for k, v in sb.items() if k != "sampling"}, "v6_sampling": sb.get("sampling"),
              "options": {k: str(v) for k, v in o.items()}}
        f.to_parquet(p, index=False)
        (CACHE / f"rows_{name}.json").write_text(json.dumps(st, indent=1, default=str))
    x, cov = features(f, span)
    keep = cov >= mincov
    st = dict(st)
    st["dropped_low_coverage"] = {wk: int(((~keep) & (f["week"] == wk).to_numpy()).sum()) for wk in sorted(f["week"].unique())}
    f = f[keep].reset_index(drop=True)
    f["coverage"] = cov[keep]
    return f, x[keep], st


def build_at(o=None, name="R1", lookback=45, mincov=7):
    """A variant's rows as built at 45 days / >= 7 days (the same rows for every window), with the 135 inputs at
    `lookback` days; rows with fewer than `mincov` days of data in that window get NaN inputs (step 3's rule)."""
    f, _, st = build(o, name)
    x, cov = features(f, lookback - 3)
    x = x.copy()
    x[cov < mincov] = np.nan
    return f, x, st


def known_flag(f, gap):
    t = tickets()
    lk = t[t["link"].isin(LINKS)][["pc_key", "day"]]
    q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].to_numpy(), "asof": (f["ref_date"] - pd.Timedelta(days=gap)).to_numpy()})
    m = q.merge(lk, left_on="host", right_on="pc_key")
    hit = m[(m["day"] > m["asof"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)) & (m["day"] <= m["asof"])]["i"].unique()
    out = np.zeros(len(f), bool)
    out[hit] = True
    return out


def features(f, span):
    """The 135 inputs at `span` for every (host, end_day), cached per span."""
    p = CACHE / f"features_span{span}.parquet"
    have = pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=["host", "end_day", "cov"] + C.FEATURE_COLS)
    key = pd.DataFrame({"host": f["host"].astype(str), "end_day": f["end_day"].astype(int)})
    need = key.drop_duplicates().merge(have[["host", "end_day"]], how="left", indicator=True)
    need = need[need["_merge"] == "left_only"][["host", "end_day"]]
    if len(need):
        G.log(f"features span {span}: {len(need):,} new (host, day) pairs for {need['host'].nunique():,} PCs")
        st = store_for(set(need["host"]))
        x, cov = F.feature_matrix(st, need["host"].tolist(), need["end_day"].tolist(), span)
        new = pd.concat([need.reset_index(drop=True), pd.DataFrame({"cov": cov}), pd.DataFrame(x.astype("float32"), columns=C.FEATURE_COLS)], axis=1)
        have = pd.concat([have, new], ignore_index=True) if len(have) else new
        have.to_parquet(p, index=False)
    m = key.merge(have, on=["host", "end_day"], how="left")
    return m[C.FEATURE_COLS].to_numpy(float), m["cov"].fillna(0).to_numpy(int)


def store_for(hosts):
    con = duck()
    con.register("H", pd.DataFrame({"pc_key": sorted(hosts)}))
    fl = sorted(str(x) for x in (FLEET / "telemetry").glob("*.parquet") if x.stem <= "2026-W39")
    tel = con.execute(f"""SELECT t.pc_key AS host, t.date, {', '.join('t.' + m for m in C.METRICS)}
                          FROM read_parquet({fl}) t JOIN H USING (pc_key) WHERE t.date < TIMESTAMP '2026-09-28' ORDER BY 1, 2""").df()
    con.close()
    old = C.EXCLUDE_VIRTUAL
    C.EXCLUDE_VIRTUAL = False
    try:
        return F.TelemetryStore(tel)
    finally:
        C.EXCLUDE_VIRTUAL = old


# ── training and scoring ────────────────────────────────────────────────────────────────────────────────────────
def _prec_top(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:k]
    return float(y[o].mean())


def _prec_fleet(y, s, w, share=0.005):
    o = np.argsort(-s, kind="mergesort")
    cw = np.cumsum(w[o]) / w.sum()
    top = o[: max(1, int(np.searchsorted(cw, share)) + 1)]
    return float((y[top] * w[top]).sum() / w[top].sum())


def metrics(y, s, w):
    return {"auc": float(roc_auc_score(y, s)), "ap": float(average_precision_score(y, s)), "p_at_50": _prec_top(y, s, 50),
            "p_at_100": _prec_top(y, s, 100), "fleet_p_top_0.5pct": _prec_fleet(y, s, w)}


def model(cfg, seed):
    c = json.loads(json.dumps(cfg))
    alg = c["algorithm"]
    if "random_state" in E.PREDICTOR_FAMILIES[alg][0].get_params():   # Gaussian NB, KNN: no seed (deterministic)
        c["params"]["clf__random_state"] = seed
    return E.build_predictor(c)


def run(name, f, x, ref=None, study="11g", cfg=None, seed=None, train_filter=None, extra_x=None, val_weeks=None, groups=None, save_pred=True):
    """Fit each fold on the variant's training weeks; score its own validation rows and the reference rows (ref = (f0, x0)).
    extra_x: extra inputs aligned with f (and ref_extra in ref tuple position 2). Returns per-fold metrics (cached)."""
    seed = SEED if seed is None else seed
    cfg = cfg or RF
    vw = val_weeks or VAL_WEEKS
    p = RUN / "variants" / study.replace(" ", "_") / f"{name}__s{seed}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        return json.loads(p.read_text())
    y = f["label_hw"].to_numpy(int)
    wk = f["week"].to_numpy()
    X = x if extra_x is None else np.column_stack([x, extra_x])
    res = {"name": name, "seed": seed, "cfg": cfg, "rows": int(len(f)), "device_health": int(y.sum()), "folds": []}
    preds = []
    for v in vw:
        t0 = time.time()
        tr = wk < v
        if f"purge_{v}" in f:
            tr &= ~f[f"purge_{v}"].fillna(False).to_numpy(bool)
        if train_filter is not None:
            tr &= train_filter(f, v)
        m = model(cfg, seed).fit(X[tr], y[tr])
        fo = {"fold": v, "train_rows": int(tr.sum()), "train_dh": int(y[tr].sum()), "train_weeks": int(len(set(wk[tr])))}
        va = wk == v
        s_own = m.predict_proba(X[va])[:, 1]
        fo["own"] = {**metrics(y[va], s_own, f.loc[va, "sample_weight"].to_numpy(float)), "rows": int(va.sum()), "dh": int(y[va].sum())}
        preds.append(pd.DataFrame({"pc_key": f.loc[va, "host"].to_numpy(), "ref_date": f.loc[va, "ref_date"].to_numpy(), "week": v,
                                   "label": y[va], "score": s_own, "eval": "own"}))
        if ref is not None:
            f0, x0 = ref[0], ref[1]
            X0 = x0 if len(ref) < 3 or ref[2] is None else np.column_stack([x0, ref[2]])
            va0 = (f0["week"] == v).to_numpy()
            y0 = f0["label_hw"].to_numpy(int)[va0]
            s0 = m.predict_proba(X0[va0])[:, 1]
            fo["ref"] = {**metrics(y0, s0, f0.loc[va0, "sample_weight"].to_numpy(float)), "rows": int(va0.sum()), "dh": int(y0.sum())}
            preds.append(pd.DataFrame({"pc_key": f0.loc[va0, "host"].to_numpy(), "ref_date": f0.loc[va0, "ref_date"].to_numpy(), "week": v,
                                       "label": y0, "score": s0, "eval": "ref"}))
        for g, hs in (groups or {}).items():
            gm = va & f["host"].isin(hs).to_numpy()
            yy = y[gm]
            ss = s_own[np.flatnonzero(gm[va])]
            fo[f"group {g}"] = {"rows": int(gm.sum()), "dh": int(yy.sum()), "auc": float(roc_auc_score(yy, ss)) if 0 < yy.sum() < len(yy) else None}
        fo["seconds"] = round(time.time() - t0, 1)
        res["folds"].append(fo)
        G.log(f"{study} | {name} s{seed} {v}: train {fo['train_rows']:,} ({fo['train_dh']}) own {fo['own']['auc']:.4f}"
              + (f" ref {fo['ref']['auc']:.4f}" if "ref" in fo else "") + f" {fo['seconds']:.0f}s")
    if save_pred:
        d = PRED / study.replace(" ", "_")
        d.mkdir(parents=True, exist_ok=True)
        pd.concat(preds).to_parquet(d / f"{name}__s{seed}.parquet", index=False)
        res["predictions"] = str((d / f"{name}__s{seed}.parquet").relative_to(ROOT))
    p.write_text(json.dumps(res, indent=1, default=str))
    return res


def paired_ci(study, a, b, ev="ref", B=500, seed=0, seeds=(0,), study_b=None):
    """Bootstrap 95% interval of the mean gain (over the folds) in ROC-AUC of a over b on the same rows; with several
    seeds the scores of each are averaged first (seed-averaged prediction). study_b: b's study, when it differs."""
    from scipy.stats import rankdata

    def load(n, st):
        d = PRED / st.replace(" ", "_")
        ps = [pd.read_parquet(d / f"{n}__s{s}.parquet") for s in seeds]
        x = ps[0][ps[0]["eval"] == ev].reset_index(drop=True)
        x["score"] = np.mean([p[p["eval"] == ev]["score"].to_numpy() for p in ps], axis=0)
        return x
    A_, B_ = load(a, study), load(b, study_b or study)
    rng = np.random.default_rng(seed)
    weeks = sorted(A_["week"].unique())
    gains = np.zeros(B)
    point = []
    for v in weeks:
        aa, bb = A_[A_["week"] == v].reset_index(drop=True), B_[B_["week"] == v].reset_index(drop=True)
        y = aa["label"].to_numpy(int)
        sa, sb = aa["score"].to_numpy(), bb["score"].to_numpy()
        point.append(roc_auc_score(y, sa) - roc_auc_score(y, sb))
        pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
        for i in range(B):
            idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
            yy = y[idx]
            ra, rb = rankdata(sa[idx]), rankdata(sb[idx])
            n1, n0 = yy.sum(), len(yy) - yy.sum()
            gains[i] += ((ra[yy == 1].sum() - n1 * (n1 + 1) / 2) - (rb[yy == 1].sum() - n1 * (n1 + 1) / 2)) / (n1 * n0) / len(weeks)
    return {"mean_gain": float(np.mean(point)), "fold_gains": [float(g) for g in point],
            "ci95": [float(np.quantile(gains, 0.025)), float(np.quantile(gains, 0.975))], "resamples": B, "seeds": list(seeds)}


def log_variant(res, study, what, setting, ev="ref", pop="uniform fleet, frame R1 (Prompt 11g)"):
    src = f"runs/2026-10-25_11g/variants/{study.replace(' ', '_')}/{res['name']}__s{res['seed']}.json"
    tag = "|".join(str(v) for v in (res["name"], res["seed"], what, setting, ev))
    mark = RUN / "variants" / study.replace(" ", "_") / f".logged_{hashlib.sha1(tag.encode()).hexdigest()[:16]}"
    if mark.exists():                                   # a resumed study: its rows are already in all_results
        return
    rows = []
    for fo in res["folds"]:
        for e in ("ref", "own"):
            if e in fo:
                for k in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct"):
                    rows.append(G.row(study, what, f"{setting} [{'R1 validation rows' if e == 'ref' else 'own validation rows'}]", fo["fold"], k,
                                      fo[e][k], "", src, pop=pop, seed=res["seed"]))
        for k, v in fo.items():
            if k.startswith("group ") and v.get("auc") is not None:
                rows.append(G.row(study, what, f"{setting} [AUC inside {k[6:]}]", fo["fold"], "auc", v["auc"], "", src, pop=pop, seed=res["seed"]))
    G.add_rows(rows)
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text("")


def mean_auc(res, ev="ref"):
    return float(np.mean([fo[ev]["auc"] for fo in res["folds"]]))
