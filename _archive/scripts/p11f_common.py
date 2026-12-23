#!/usr/bin/env python3
"""Shared harness for Prompt 11f (audit of every exclusion and untested assumption; fleet folds only, W40-W43 never
read: tickets are read from the W23-W39 week files and cut at the 27 Sep label cut-off, telemetry from the W16-W39
week files before 28 Sep).

Example builder with every data rule as a switch, so each judgement call can be trained with and without on the
same folds. The reference recipe R0 is Prompt 11c's training frame, rebuilt on the current data:
  * W23-W34, Prompt 11c's design (scripts/p11c_step1_examples.py): reference day = the week's Saturday, positive =
    a device-health ticket opened in the 14 days from that Saturday, healthy = every other PC with >= 7 days of data
    in the 46 days ending 3 days before the Saturday, sampled at 50 per case per week by the salted hash
    'v6-sample' of the PC key; labels = the v4 flag of data/tickets (`is_device_health`), name links only
    (full name, short name, text name); no physical-damage exclusion;
  * W35-W39, Prompt 11's v6 design (src/orion_ew/features/v5_dataset.py assign + sample_healthy, exactly the code
    that built data/examples_v6): one example per PC (first device-health ticket by the cut-off, else first ticket,
    else a clean PC on a drawn day; half the clean PCs held out for the test pool), v5 labels, links full name /
    short name / serial / text name, physical-damage PCs left out; tickets from 23 Aug 23:00 (what the ticket store
    held when data/examples_v6 was built);
  * population = data/fleet/pcs.parquet in_population (Windows desktops and laptops + retired PCs).
The 135 inputs are computed for every row at the served v6 window (45 days back = 42-day span, >= 7 days of data;
rows below are dropped and counted), as in Prompt 11e. Model: the v6 Random Forest (balanced, no depth limit, sqrt,
leaf 5, 400 trees, missing as missing), seed 42. Folds: Prompt 11c's forward folds (train on every week before the
validation week, validate W36 / W37 / W38 / W39).

Each variant is scored (a) on R0's validation rows (the same rows and labels for every variant: the change is
judged on one fixed truth) and (b) on its own validation rows where they differ (e.g. with virtual machines added).
"""

import csv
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
os.environ.setdefault("ORION_VARIANT", "v6")
from orion_ew.common import config as C  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

PROMPT = "11f"
RUN = ROOT / "runs" / "2026-10-24_11f"
PRED = RUN / "predictions"
CACHE = RUN / "cache"
RESULTS = ROOT / "outputs" / "results" / "all_results.csv"
HEADER = ["date", "prompt", "study", "what_was_tried", "setting_and_value", "population", "fold_or_week", "metric",
          "score", "decision", "source_file", "seed"]
POP = "uniform fleet, Prompt 11c frame (W23-W34 Saturday design + W35-W39 v6 design), 45/7 inputs"
SEED = C.RANDOM_STATE
CFG = {"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": None,
                                                "clf__max_features": "sqrt", "clf__min_samples_leaf": 5,
                                                "clf__n_estimators": 400}, "missing": "donor"}
SPAN, MINCOV, GAP = 42, 7, C.GAP                  # served v6 window: 45 days back (span 42), >= 7 days of data
CUTOFF = pd.Timestamp("2026-09-28")               # first day after the 27 Sep label cut-off
SAT_WEEKS = list(range(23, 35))
V6_WEEKS = ["2026-W35", "2026-W36", "2026-W37", "2026-W38", "2026-W39"]
VAL_WEEKS = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
NAME_LINKS = ("full name", "short name", "text name")
V6_LINKS = ("full name", "short name", "serial", "text name")
V6_TICKETS_FROM = pd.Timestamp("2026-08-23 23:00")   # the ticket store when data/examples_v6 was built (22-23 Oct)
SWITCH = 0.008                                    # Prompt 11d switching threshold (2-3x the paired SE)
for d in (RUN, PRED, CACHE):
    d.mkdir(parents=True, exist_ok=True)
EPOCH = np.datetime64("1970-01-01", "D")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def add_rows(rows):
    """Append result rows to outputs/results/all_results.csv (never rewrites existing rows)."""
    new = not RESULTS.exists()
    with open(RESULTS, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADER})


def row(study, what, setting, fold, metric, score, decision, src, pop=POP, seed=SEED):
    return {"date": str(date.today()), "prompt": PROMPT, "study": study, "what_was_tried": what,
            "setting_and_value": setting, "population": pop, "fold_or_week": fold, "metric": metric,
            "score": score, "decision": decision, "source_file": src, "seed": seed}


class Timer:
    def __init__(self, name):
        self.name, self.t0 = name, time.time()

    def done(self, extra=None):
        sec = round(time.time() - self.t0, 1)
        p = RUN / "timings.json"
        t = json.loads(p.read_text()) if p.exists() else {}
        t[self.name] = {"seconds": sec, "finished": time.strftime("%Y-%m-%d %H:%M:%S"), **(extra or {})}
        p.write_text(json.dumps(t, indent=1))
        add_rows([row(self.name, "time taken", "", "", "seconds", sec, "", "runs/2026-10-24_11f/timings.json")])
        log(f"[{self.name}] took {sec / 60:.1f} min")
        return sec


def save(name, obj):
    (RUN / f"{name}.json").write_text(json.dumps(obj, indent=1, default=str))


def to_day(ts):
    return int((np.datetime64(pd.Timestamp(ts).date(), "D") - EPOCH).astype(int))


def _u(key, salt):
    return int(hashlib.sha256(f"{key}|{salt}".encode()).hexdigest()[:15], 16) / 16 ** 15


def iso_week(ts):
    iso = pd.to_datetime(pd.Series(ts)).dt.isocalendar()
    return (iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)).to_numpy()


def duck():
    import duckdb
    con = duckdb.connect(config={"threads": 8, "memory_limit": "6GB", "max_temp_directory_size": "2GB"})
    con.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    con.execute("SET preserve_insertion_order=false")
    return con


# ── data ────────────────────────────────────────────────────────────────────────────────────────────────────────
_M = {}


def registry():
    if "reg" not in _M:
        _M["reg"] = pd.read_parquet(ROOT / "data/fleet/pcs.parquet")
    return _M["reg"]


def group_pcs(*groups):
    r = registry()
    return set(r.loc[r["exclusion"].isin(groups), "pc_key"])


def population(extra=(), base="in_population"):
    """base (in_population = in + retired; or 'in' = the v6 population of 23 Oct) plus the registry groups in `extra`."""
    r = registry()
    b = r["in_population"] if base == "in_population" else r["exclusion"].eq(base)
    return set(r.loc[b | r["exclusion"].isin(extra), "pc_key"])


def tickets():
    """Tickets opened 1 Jun - 27 Sep (week files W23-W39 only), v4 and v5 labels, fleet link (all kinds)."""
    p = CACHE / "tickets.parquet"
    if p.exists() and "tk" not in _M:
        _M["tk"] = pd.read_parquet(p)
    if "tk" in _M:
        return _M["tk"]
    cols = ["number", "opened_at_ts", "is_device_health", "issue_type", "resolution", "cmdb_ci", "u_serial_number",
            "u_ci_class_name", "source_week"]
    t = pd.concat([pd.read_parquet(ROOT / f"data/tickets/2026-W{w:02d}.parquet", columns=cols) for w in range(23, 40)],
                  ignore_index=True)
    t["number"] = t["number"].astype(str)
    t["opened_at"] = pd.to_datetime(t.pop("opened_at_ts"))
    t = t[t["opened_at"] < CUTOFF].drop_duplicates("number").reset_index(drop=True)
    lab = pd.concat([pd.read_parquet(ROOT / f"data/tickets/labels/2026-W{w:02d}.parquet") for w in range(23, 40)],
                    ignore_index=True)
    v5 = lab[lab["label_version"] == "v5"].drop_duplicates("number").set_index("number")
    t["dh_v4"] = t.pop("is_device_health").astype(bool)
    t["issue_v4"] = t.pop("issue_type").astype(str)
    t["dh_v5"] = t["number"].map(v5["is_device_health"]).fillna(False).astype(bool)
    t["issue_v5"] = t["number"].map(v5["issue_type"]).astype(str)
    t["physical_damage"] = t["number"].map(v5["physical_damage"]).fillna(False).astype(bool)
    t["label_rule"] = t["number"].map(v5["label_rule"]).fillna("").astype(str)
    lk = pd.read_parquet(ROOT / "data/fleet/ticket_links.parquet").drop_duplicates("number", keep="last").set_index("number")
    t["pc_key"] = t["number"].map(lk["pc_key_fleet"])
    t["link"] = t["number"].map(lk["link_fleet"]).fillna("none").astype(str)
    t["day"] = t["opened_at"].dt.normalize()
    t["resolution"] = t["resolution"].astype(str)
    for c in ("cmdb_ci", "u_serial_number", "u_ci_class_name", "source_week"):
        t[c] = t[c].astype(str)
    t.to_parquet(p, index=False)
    _M["tk"] = t
    return t


def sat_coverage():
    """Prompt 11c's eligibility count: days of data in the 46 days [Sat-3-45, Sat-3] of each W23-W34 Saturday,
    every PC in the fleet telemetry (all registry groups)."""
    p = CACHE / "sat_coverage.parquet"
    if p.exists():
        return pd.read_parquet(p)
    con = duck()
    parts = []
    for w in SAT_WEEKS:
        sat = date.fromisocalendar(2026, w, 6)
        end = sat - timedelta(days=GAP)
        start = end - timedelta(days=45)
        files = sorted({f"2026-W{(start + timedelta(days=i)).isocalendar()[1]:02d}" for i in range(0, 47)})
        fl = [str(ROOT / f"data/fleet/telemetry/{x}.parquet") for x in files
              if (ROOT / f"data/fleet/telemetry/{x}.parquet").exists()]
        d = con.execute(f"""SELECT pc_key, count(DISTINCT date) AS days FROM read_parquet({fl})
                            WHERE date >= DATE '{start}' AND date <= DATE '{end}' GROUP BY 1""").df()
        d["week"] = f"2026-W{w:02d}"
        parts.append(d)
    out = pd.concat(parts, ignore_index=True)
    out.to_parquet(p, index=False)
    return out


# ── example builders ────────────────────────────────────────────────────────────────────────────────────────────
R0 = {"pop_extra": (), "sat_label": "v4", "sat_links": NAME_LINKS, "sat_phys_excl": False, "sat_salt_by_week": False,
      "sat_purge": False, "v6_label": "v5", "v6_links": V6_LINKS, "v6_phys_excl": True, "v6_share": 0.5,
      "v6_from": V6_TICKETS_FROM, "per_case": 50, "v6_all_dh": False, "pop_v6_extra": None,
      "v6_pop_base": "in", "sat_pop_base": "in_population", "drop_w34_tickets": False, "no_sat": False}


def sat_rows(o, log_=lambda *a: None):
    """Prompt 11c's W23-W34 rows (scripts/p11c_step1_examples.py build_week), with switches."""
    pop = population(o["pop_extra"], o["sat_pop_base"])
    t = tickets()
    lab = "dh_" + o["sat_label"]
    t = t[t["pc_key"].isin(pop) & t["link"].isin(o["sat_links"])]
    if o["drop_w34_tickets"]:              # the ticket store as Prompt 11c read it (W34 = 17-23 Aug missing)
        t = t[~((t["opened_at"] >= "2026-08-17") & (t["opened_at"] < "2026-08-24"))]
    cov = sat_coverage()
    out, st = [], {}
    for w in SAT_WEEKS:
        wk = f"2026-W{w:02d}"
        sat = pd.Timestamp(date.fromisocalendar(2026, w, 6))
        last = sat + pd.Timedelta(days=13)
        win = t[(t["day"] >= sat) & (t["day"] <= last)]
        dh = win[win[lab]].sort_values("opened_at").drop_duplicates("pc_key")
        any_pcs = set(win["pc_key"])
        c = cov[(cov["week"] == wk) & (cov["days"] >= MINCOV)]
        elig = set(c["pc_key"]) & pop
        phys = set(win.loc[win["physical_damage"], "pc_key"]) if o["sat_phys_excl"] else set()
        dh_f = sorted((set(dh["pc_key"]) & elig) - phys)
        healthy = sorted(elig - set(dh["pc_key"]) - phys)
        rate = min(1.0, o["per_case"] * len(dh_f) / len(healthy)) if dh_f and healthy else 1.0
        salt = f"v6-sample|{wk}" if o["sat_salt_by_week"] else "v6-sample"
        samp = [h for h in healthy if _u(h, salt) < rate]
        dmap = dh.set_index("pc_key")
        for h in dh_f:
            out.append((h, sat, 1, 1, wk, 1.0, dmap.at[h, "number"], dmap.at[h, "opened_at"], "sat"))
        for h in samp:
            out.append((h, sat, 0, int(h in any_pcs), wk, 1.0 / rate, "", pd.NaT, "sat"))
        st[wk] = {"dh_in_window": int(dh["pc_key"].nunique()), "dh_with_7_days": len(dh_f), "eligible": len(elig),
                  "healthy_candidates": len(healthy), "rate": rate, "healthy_sampled": len(samp),
                  "physical_damage_left_out": len(phys & elig)}
    f = pd.DataFrame(out, columns=["host", "ref_date", "label_hw", "label_any", "week", "sample_weight",
                                   "incident_number", "ticket_opened", "part"])
    return f, st


def v6_rows(o):
    """Prompt 11's v6 rows (v5_dataset.assign + sample_healthy), weeks W35-W39, with switches."""
    from orion_ew.features import v5_dataset as V5
    extra = o["pop_extra"] if o.get("pop_v6_extra") is None else o["pop_v6_extra"]
    pop = population(extra, o["v6_pop_base"])
    t = tickets()
    t = t[t["pc_key"].isin(pop) & t["link"].isin(o["v6_links"]) & (t["opened_at"] >= o["v6_from"])]
    tk = pd.DataFrame({"host": t["pc_key"].to_numpy(), "opened_at": t["opened_at"].to_numpy(),
                       "is_hardware": t["dh_" + o["v6_label"]].to_numpy(), "issue_type": t["issue_" + o["v6_label"]].to_numpy(),
                       "resolution": t["resolution"].to_numpy(), "number": t["number"].to_numpy()})
    if o["v6_phys_excl"]:
        tk["physical_damage"] = t["physical_damage"].to_numpy()
    old = V5.V5["clean_pc_test_share"]
    V5.V5["clean_pc_test_share"] = o["v6_share"]
    try:
        rows, st = V5.assign(tk, pop, set(), False)
    finally:
        V5.V5["clean_pc_test_share"] = old
    if o["v6_all_dh"]:                     # every device-health ticket a positive (one per PC per week), not only the first
        pos = tk[tk["is_hardware"].astype(bool)].copy()
        pos["week"] = iso_week(pos["opened_at"])
        pos = pos.sort_values("opened_at").drop_duplicates(["host", "week"])
        first = set(zip(rows.loc[rows["label_hw"] == 1, "host"], rows.loc[rows["label_hw"] == 1, "week"]))
        add = pos[[(h, w) not in first for h, w in zip(pos["host"], pos["week"])]]
        if o["v6_phys_excl"]:
            dmg = set(tk.loc[tk["physical_damage"].astype(bool), "host"])
            add = add[~add["host"].isin(dmg)]
        extra_rows = pd.DataFrame({"host": add["host"], "ref_date": add["opened_at"].dt.normalize(), "label_any": 1,
                                   "label_hw": 1, "issue_type": add["issue_type"], "resolution": add["resolution"],
                                   "incident_number": add["number"], "source": "incident", "role": "train",
                                   "pull": "fleet_uniform", "week": add["week"]})
        st["added_later_device_health_tickets"] = int(len(extra_rows))
        rows = pd.concat([rows, extra_rows], ignore_index=True)
    rows, st["sampling"] = V5.sample_healthy(rows, o["per_case"])
    rows = rows[rows["week"].isin(V6_WEEKS)].reset_index(drop=True)
    f = pd.DataFrame({"host": rows["host"], "ref_date": pd.to_datetime(rows["ref_date"]), "label_hw": rows["label_hw"],
                      "label_any": rows["label_any"], "week": rows["week"], "sample_weight": rows["sample_weight"],
                      "incident_number": rows["incident_number"].astype(str), "ticket_opened": pd.NaT, "part": "v6"})
    num2open = t.set_index("number")["opened_at"]
    f["ticket_opened"] = f["incident_number"].map(num2open)
    return f, st


def build(o=None, name="R0", span=SPAN):
    """Rows of a variant (both parts), with the 135 inputs; rows with < 7 days in the span dropped (counted).
    known = the PC had a ticket (v6 link kinds) in the 14 days up to its window end (the list's known-problem rule)."""
    o = {**R0, **(o or {})}
    p = CACHE / f"rows_{name}.parquet"
    if p.exists():
        f = pd.read_parquet(p)
        st = json.loads((CACHE / f"rows_{name}.json").read_text())
    else:
        if o["no_sat"]:
            a, sa = pd.DataFrame(columns=["host", "ref_date", "label_hw", "label_any", "week", "sample_weight",
                                          "incident_number", "ticket_opened", "part"]), {}
        else:
            a, sa = sat_rows(o)
        b, sb = v6_rows(o)
        f = pd.concat([a, b], ignore_index=True)
        f["ref_date"] = pd.to_datetime(f["ref_date"])
        f["label_hw"] = f["label_hw"].astype(int)
        f["sample_weight"] = f["sample_weight"].astype(float)
        f["end_day"] = [to_day(r) - GAP for r in f["ref_date"]]
        f["known"] = known_flag(f)
        if o["sat_purge"]:
            f = purge(f)
        st = {"sat": sa, "v6": sb, "options": {k: str(v) for k, v in o.items()}}
        f.to_parquet(p, index=False)
        (CACHE / f"rows_{name}.json").write_text(json.dumps(st, indent=1, default=str))
    x, cov = features(f, span)
    keep = cov >= MINCOV
    st["dropped_low_coverage"] = {wk: int(((~keep) & (f["week"] == wk).to_numpy()).sum()) for wk in sorted(f["week"].unique())}
    st["dropped_low_coverage_42d"] = st["dropped_low_coverage"]
    f = f[keep].reset_index(drop=True)
    f["coverage"] = cov[keep]
    return f, x[keep], st


def known_flag(f):
    t = tickets()
    lk = t[t["link"].isin(V6_LINKS)][["pc_key", "day"]]
    q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].to_numpy(),
                      "asof": (f["ref_date"] - pd.Timedelta(days=GAP)).to_numpy()})
    m = q.merge(lk, left_on="host", right_on="pc_key")
    hit = m[(m["day"] > m["asof"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)) & (m["day"] <= m["asof"])]["i"].unique()
    out = np.zeros(len(f), bool)
    out[hit] = True
    return out


def purge(f):
    """Fold-safe Saturday labels: marks, for each validation week V, the Saturday rows whose 14-day label window reaches
    V's Monday (their label used tickets of V or later); fit() drops them from that fold's training."""
    mon = {v: pd.Timestamp(date.fromisocalendar(2026, int(v[-2:]), 1)) for v in VAL_WEEKS}
    for v, m in mon.items():
        f[f"purge_{v}"] = (f["part"] == "sat").to_numpy() & ((f["ref_date"] + pd.Timedelta(days=13)) >= m).to_numpy()
    return f


# ── inputs ──────────────────────────────────────────────────────────────────────────────────────────────────────
def features(f, span=SPAN):
    """The 135 inputs at the given span (42 = the served 45-day window) for every (host, end_day), cached."""
    p = CACHE / ("features.parquet" if span == SPAN else f"features_span{span}.parquet")
    have = pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=["host", "end_day", "cov"] + C.FEATURE_COLS)
    key = pd.DataFrame({"host": f["host"].astype(str), "end_day": f["end_day"].astype(int)})
    need = key.drop_duplicates().merge(have[["host", "end_day"]], how="left", indicator=True)
    need = need[need["_merge"] == "left_only"][["host", "end_day"]]
    if len(need):
        log(f"features: computing {len(need):,} new (host, day) pairs for {need['host'].nunique():,} PCs")
        st = store_for(set(need["host"]))
        x, cov = F.feature_matrix(st, need["host"].tolist(), need["end_day"].tolist(), span)
        new = pd.concat([need.reset_index(drop=True), pd.DataFrame({"cov": cov}),
                         pd.DataFrame(x.astype("float32"), columns=C.FEATURE_COLS)], axis=1)
        have = pd.concat([have, new], ignore_index=True) if len(have) else new
        have.to_parquet(p, index=False)
    m = key.merge(have, on=["host", "end_day"], how="left")
    return m[C.FEATURE_COLS].to_numpy(float), m["cov"].fillna(0).to_numpy(int)


def store_for(hosts):
    """Telemetry store (all registry groups; virtual machines kept) for `hosts`, days before 28 Sep, W16-W39 files."""
    con = duck()
    con.register("H", pd.DataFrame({"pc_key": sorted(hosts)}))
    fl = [str(ROOT / f"data/fleet/telemetry/2026-W{w:02d}.parquet") for w in range(10, 40)]
    tel = con.execute(f"""SELECT t.pc_key AS host, t.date, {', '.join('t.' + m for m in C.METRICS)}
                          FROM read_parquet({fl}) t JOIN H USING (pc_key) WHERE t.date < DATE '2026-09-28'
                          ORDER BY 1, 2""").df()
    con.close()
    old = C.EXCLUDE_VIRTUAL
    C.EXCLUDE_VIRTUAL = False
    try:
        return F.TelemetryStore(tel)
    finally:
        C.EXCLUDE_VIRTUAL = old


# ── training and scoring ────────────────────────────────────────────────────────────────────────────────────────
def fit_predict(xtr, ytr, xva, cfg=None, seed=None):
    c = json.loads(json.dumps(cfg or CFG))
    c["params"]["clf__random_state"] = SEED if seed is None else seed
    m = E.build_predictor(c).fit(xtr, ytr)
    return m.predict_proba(xva)[:, 1]


def _prec_top(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:k]
    return float(y[o].mean())


def _prec_fleet(y, s, w, share=0.005):
    o = np.argsort(-s, kind="mergesort")
    cw = np.cumsum(w[o]) / w.sum()
    top = o[: max(1, int(np.searchsorted(cw, share)) + 1)]
    return float((y[top] * w[top]).sum() / w[top].sum())


def metrics(y, s, w):
    return {"auc": float(roc_auc_score(y, s)), "ap": float(average_precision_score(y, s)),
            "p_at_50": _prec_top(y, s, 50), "p_at_100": _prec_top(y, s, 100), "fleet_p_top_0.5pct": _prec_fleet(y, s, w)}


def run_variant(name, f, x, ref=None, study="11f step 5", cfg=None, groups=None, train_filter=None, extra_eval=None):
    """Fit each fold on the variant's training weeks; score R0's validation rows (ref = (f0, x0)) and the variant's
    own validation rows. groups: {label: set of pc_keys} -> also AUC inside each group's own validation rows.
    Saves per-PC predictions and returns per-fold metrics."""
    p = RUN / "variants" / f"{name}.json"
    p.parent.mkdir(exist_ok=True)
    if p.exists():
        return json.loads(p.read_text())
    y = f["label_hw"].to_numpy(int)
    wk = f["week"].to_numpy()
    res = {"name": name, "rows": int(len(f)), "device_health": int(y.sum()),
           "rows_per_week": f.groupby("week").agg(rows=("host", "size"), dh=("label_hw", "sum")).reset_index().to_dict("records"),
           "folds": []}
    preds = []
    for v in VAL_WEEKS:
        t0 = time.time()
        tr = wk < v
        if f"purge_{v}" in f:
            tr &= ~f[f"purge_{v}"].fillna(False).to_numpy(bool)
        if train_filter is not None:
            tr &= train_filter(f, v)
        c = json.loads(json.dumps(cfg or CFG))
        c["params"]["clf__random_state"] = SEED
        m = E.build_predictor(c).fit(x[tr], y[tr])
        fold = {"fold": v, "train_rows": int(tr.sum()), "train_dh": int(y[tr].sum())}
        va = wk == v
        s_own = m.predict_proba(x[va])[:, 1]
        fold["own"] = metrics(y[va], s_own, f.loc[va, "sample_weight"].to_numpy(float))
        fold["own"]["rows"], fold["own"]["dh"] = int(va.sum()), int(y[va].sum())
        preds.append(pd.DataFrame({"pc_key": f.loc[va, "host"].to_numpy(), "ref_date": f.loc[va, "ref_date"].to_numpy(),
                                   "week": v, "label": y[va], "score": s_own, "eval": "own"}))
        if ref is not None:
            f0, x0 = ref
            va0 = (f0["week"] == v).to_numpy()
            y0 = f0["label_hw"].to_numpy(int)[va0]
            s0 = m.predict_proba(x0[va0])[:, 1]
            fold["ref"] = metrics(y0, s0, f0.loc[va0, "sample_weight"].to_numpy(float))
            fold["ref"]["rows"], fold["ref"]["dh"] = int(va0.sum()), int(y0.sum())
            preds.append(pd.DataFrame({"pc_key": f0.loc[va0, "host"].to_numpy(), "ref_date": f0.loc[va0, "ref_date"].to_numpy(),
                                       "week": v, "label": y0, "score": s0, "eval": "ref"}))
        for g, hs in (groups or {}).items():
            gm = va & f["host"].isin(hs).to_numpy()
            yy = y[gm]
            if gm.sum() and 0 < yy.sum() < len(yy):
                ss = s_own[np.flatnonzero(gm[va])]
                fold[f"group {g}"] = {"rows": int(gm.sum()), "dh": int(yy.sum()), "auc": float(roc_auc_score(yy, ss))}
            else:
                fold[f"group {g}"] = {"rows": int(gm.sum()), "dh": int(yy.sum()), "auc": None}
        for lab_, (fe, xe) in (extra_eval or {}).items():
            ve = (fe["week"] == v).to_numpy()
            ye = fe["label_hw"].to_numpy(int)[ve]
            se = m.predict_proba(xe[ve])[:, 1] if ve.sum() else np.array([])
            fold[f"extra {lab_}"] = {"rows": int(ve.sum()), "dh": int(ye.sum()),
                                     "auc": float(roc_auc_score(ye, se)) if 0 < ye.sum() < len(ye) else None}
            preds.append(pd.DataFrame({"pc_key": fe.loc[ve, "host"].to_numpy(), "ref_date": fe.loc[ve, "ref_date"].to_numpy(),
                                       "week": v, "label": ye, "score": se, "eval": f"extra {lab_}"}))
        fold["seconds"] = round(time.time() - t0, 1)
        res["folds"].append(fold)
        log(f"{name} {v}: train {fold['train_rows']:,} ({fold['train_dh']} dh)  own AUC {fold['own']['auc']:.4f}"
            + (f"  ref AUC {fold['ref']['auc']:.4f}" if "ref" in fold else "") + f"  {fold['seconds']:.0f}s")
    d = PRED / study.replace(" ", "_")
    d.mkdir(parents=True, exist_ok=True)
    pd.concat(preds).to_parquet(d / f"{name}.parquet", index=False)
    res["predictions"] = str((d / f"{name}.parquet").relative_to(ROOT))
    p.write_text(json.dumps(res, indent=1, default=str))
    return res


def fast_auc(y, s):
    o = np.argsort(s, kind="mergesort")
    r = np.empty(len(s))
    r[o] = np.arange(1, len(s) + 1)
    # ties: average ranks
    ss = s[o]
    i = 0
    while i < len(ss):
        j = i
        while j + 1 < len(ss) and ss[j + 1] == ss[i]:
            j += 1
        if j > i:
            r[o[i:j + 1]] = (i + j + 2) / 2
        i = j + 1
    n1 = y.sum()
    n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def paired_ci(name_a, name_b, study="11f step 5", B=500, seed=0):
    """Bootstrap 95% interval of the mean (over the 4 folds) gain in ROC-AUC of variant a over b on R0's validation
    rows (same rows, stratified resampling inside each fold)."""
    from scipy.stats import rankdata
    d = PRED / study.replace(" ", "_")
    a = pd.read_parquet(d / f"{name_a}.parquet")
    b = pd.read_parquet(d / f"{name_b}.parquet")
    a, b = a[a["eval"] == "ref"], b[b["eval"] == "ref"]
    rng = np.random.default_rng(seed)
    gains = np.zeros(B)
    point = []
    for v in VAL_WEEKS:
        aa, bb = a[a["week"] == v].reset_index(drop=True), b[b["week"] == v].reset_index(drop=True)
        assert (aa["pc_key"].to_numpy() == bb["pc_key"].to_numpy()).all()
        y = aa["label"].to_numpy(int)
        sa, sb = aa["score"].to_numpy(), bb["score"].to_numpy()
        point.append(roc_auc_score(y, sa) - roc_auc_score(y, sb))
        pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
        for i in range(B):
            idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
            yy = y[idx]
            ra, rb = rankdata(sa[idx]), rankdata(sb[idx])
            n1, n0 = yy.sum(), len(yy) - yy.sum()
            ga = (ra[yy == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
            gb = (rb[yy == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
            gains[i] += (ga - gb) / len(VAL_WEEKS)
    return {"mean_gain": float(np.mean(point)), "fold_gains": [float(g) for g in point],
            "ci95": [float(np.quantile(gains, 0.025)), float(np.quantile(gains, 0.975))], "resamples": B}


def compare(res, base, name, study, what, setting, decision_rule="switch"):
    """Gains of a variant over the base on R0's validation rows; decision by the switching rule (mean gain >= 0.008 and
    better on >= 3 of 4 folds) or reported only; one row per fold and metric to all_results.csv."""
    g = [a["ref"]["auc"] - b["ref"]["auc"] for a, b in zip(res["folds"], base["folds"])]
    mean, nb = float(np.mean(g)), int(sum(x > 0 for x in g))
    out = {"gains_ref": g, "mean_gain_ref": mean, "better_folds_ref": nb}
    try:
        out["paired_bootstrap"] = paired_ci(res["name"], base["name"], study)
    except Exception as e:                                  # noqa: BLE001
        out["paired_bootstrap"] = f"not computed: {e}"
    src = f"runs/2026-10-24_11f/variants/{res['name']}.json"
    rows = []
    for fo in res["folds"]:
        for ev in ("ref", "own"):
            if ev in fo:
                for k in ("auc", "ap", "p_at_50", "p_at_100", "fleet_p_top_0.5pct"):
                    rows.append(row(study, what, f"{setting} [scored on {'R0 validation rows' if ev == 'ref' else 'own validation rows'}]",
                                    fo["fold"], k, fo[ev][k], "", src))
        for k, v in fo.items():
            if k.startswith("group ") and v.get("auc") is not None:
                rows.append(row(study, what, f"{setting} [AUC inside {k[6:]}, own validation rows]", fo["fold"], "auc",
                                v["auc"], "", src))
    ci = out["paired_bootstrap"]
    rows.append(row(study, what, f"{setting} vs {base['name']}", "mean of 4 folds", "auc_gain_on_R0_rows", mean, "", src))
    rows.append(row(study, what, f"{setting} vs {base['name']}", "folds better", "count", nb, "", src))
    if isinstance(ci, dict):
        rows.append(row(study, what, f"{setting} vs {base['name']}", "bootstrap 95% low", "auc_gain_on_R0_rows", ci["ci95"][0], "", src))
        rows.append(row(study, what, f"{setting} vs {base['name']}", "bootstrap 95% high", "auc_gain_on_R0_rows", ci["ci95"][1], "", src))
    add_rows(rows)
    log(f"{name}: gains on R0 rows {[round(x, 4) for x in g]} mean {mean:+.4f} better {nb}/4 CI "
        f"{[round(c, 4) for c in ci['ci95']] if isinstance(ci, dict) else ci}")
    return out
