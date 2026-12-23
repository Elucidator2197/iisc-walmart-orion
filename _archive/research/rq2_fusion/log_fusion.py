"""S3 - RQ2: does fusing event-log features with telemetry metrics improve early warning?

Rows: training-set devices (first ticket / control reference date) that have event logs. Log features over the SAME
window the predictor uses (LOOKBACK days before the reference date, ending GAP days before it): log1p count per S1
template, distinct templates, Critical / Error / Warning / event-detail counts, total volume, active log days.
Variants (same algorithm and settings as production; profile codes included only if production uses them):
  * Metrics only        - the production features;
  * Logs only           - log features alone;
  * Early fusion        - metrics + logs in one model;
  * Late fusion         - mean of the two single-source models' rank scores.
Protocol: cross-week folds W35 -> W36, W36 -> W35 (selection; adoption rule +0.02 ROC-AUC and better on both) and
W35+W36 -> W37 (locked, reporting only); paired DeLong vs metrics only.
Interim population: the earlier pulls hold logs for ticket devices only, so the target is device-health vs
other-ticket devices (the M3 contrast). After S0 adds the controls' logs the same code runs on the production target.
Run: python3 -m research.rq2_fusion.log_fusion
"""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.stats import rankdata
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.models import model as M
from orion_ew.evaluation.ablation import selection_folds
from orion_ew.features.logs import EVENTS
from orion_ew.features.logs import log_hosts
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("research.log_fusion")["RESULTS"]
MIN_TEMPLATE_DEVICES = _cfg("research", "log_fusion")["MIN_TEMPLATE_DEVICES"]


def log_features(train, log=print):
    has_n = "n" in pq.read_schema(EVENTS).names
    ev = pd.read_parquet(EVENTS, columns=["host", "day", "level", "template_id"] + (["n"] if has_n else []))
    if not has_n:
        ev["n"] = 1
    ev["host"] = ev["host"].astype(str)
    has_logs = set(ev["host"].unique())
    rows = train.reset_index(drop=True)   # devices with no events get zero log features
    log(f"  {rows['host'].isin(has_logs).sum():,} of {len(rows):,} training devices have at least one event")
    # V4: the template filter counts devices on selection-week days only (no look at W37 or later).
    seen = ev[ev["day"] <= pd.Timestamp(C.SELECTION_END)].groupby("template_id", observed=True)["host"].nunique()
    keep_t = sorted(seen[seen >= MIN_TEMPLATE_DEVICES].index.astype(str))
    ev["template_id"] = ev["template_id"].astype(str)
    ev["level"] = ev["level"].astype(str)
    # V5: same window as the telemetry features: ref - LOOKBACK .. ref - GAP, both ends kept (C.WINDOW_DAYS).
    win = pd.DataFrame({"host": rows["host"], "start": rows["ref_date"] - pd.Timedelta(days=C.LOOKBACK),
                        "end": rows["ref_date"] - pd.Timedelta(days=C.GAP), "row": np.arange(len(rows))})
    daily = ev.groupby(["host", "day", "template_id", "level"])["n"].sum().reset_index().merge(win, on="host")
    daily = daily[(daily["day"] >= daily["start"]) & (daily["day"] <= daily["end"])]
    t = daily[daily["template_id"].isin(keep_t)]
    cnt = t.pivot_table(index="row", columns="template_id", values="n", aggfunc="sum", fill_value=0)
    cnt = cnt.reindex(index=range(len(rows)), columns=keep_t, fill_value=0)
    feats = np.log1p(cnt).add_prefix("log_")
    feats["log_distinct_templates"] = (cnt > 0).sum(1)
    feats["log_volume"] = np.log1p(daily.groupby("row")["n"].sum().reindex(range(len(rows)), fill_value=0))
    lv = daily.pivot_table(index="row", columns="level", values="n", aggfunc="sum", fill_value=0)
    for c in ("Critical", "Error", "Warning", "Event"):
        s = lv[c] if c in lv else pd.Series(dtype=float)
        feats[f"log_{c.lower()}"] = np.log1p(s.reindex(range(len(rows)), fill_value=0)).to_numpy()
    feats["log_active_days"] = daily.groupby("row")["day"].nunique().reindex(range(len(rows)), fill_value=0)
    feats = feats.reset_index(drop=True)
    log(f"  log features: {feats.shape[1]} columns for {len(rows):,} devices with logs "
        f"({len(keep_t)} templates seen on >= {MIN_TEMPLATE_DEVICES} devices)")
    return rows, feats


def variants(rows, feats):
    lg = feats.to_numpy()
    prof = C.PROFILE_COLS if C.PROFILE else []
    return {"Metrics only (production features)": (rows[C.FEATURE_COLS + prof].to_numpy(), C.PROFILE),
            "Logs only": (lg, False),
            "Early fusion (metrics + logs)": (np.hstack([rows[C.FEATURE_COLS].to_numpy(), lg,
                                                         rows[prof].to_numpy()]), C.PROFILE)}


def run(log=print, n_boot=2000):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[S3] log + metric fusion (RQ2)")
    train = pd.read_parquet(C.TRAINING_SET)
    train = train[train["host"].isin(log_hosts())]
    rows, feats = log_features(train[train["source"] != "feedback"], log)
    if int((rows["label_any"] == 0).sum()) < 100:   # interim: controls have no logs yet
        keep = (rows["label_any"] == 1).to_numpy()
        target = "device-health vs other-ticket devices (interim: controls have no logs yet)"
    elif C.OTHER_TICKETS_AS_NEGATIVES:
        keep = np.ones(len(rows), bool)
        target = "device-health vs clean controls + other-ticket devices (production target, D11)"
    else:
        keep = ((rows["label_hw"] == 1) | (rows["label_any"] == 0)).to_numpy()
        target = "device-health vs clean controls (production target)"
    rows, feats = rows[keep].reset_index(drop=True), feats[keep].reset_index(drop=True)
    y = rows["label_hw"].to_numpy()
    folds, _ = selection_folds(rows)
    locked = folds[-1][0]
    V = variants(rows, feats)
    rank = lambda s: rankdata(s) / len(s)  # noqa: E731
    preds = []
    for name, tr, te in folds:
        out = pd.DataFrame({"fold": name, "y": y[te]})
        for v, (x, prof) in V.items():
            out[v] = M.fit(x[tr], y[tr], profile=prof).predict_proba(x[te])[:, 1]
        out["Late fusion (mean rank)"] = (rank(out[list(V)[0]]) + rank(out["Logs only"])) / 2
        preds.append(out)
        log(f"    {name}: " + " | ".join(f"{c.split(' (')[0]} {roc_auc_score(out['y'], out[c]):.3f}"
                                         for c in out.columns[2:]))
    d = pd.concat(preds, ignore_index=True)
    d.to_parquet(C.EVAL / "s3_fusion_predictions.parquet", index=False)
    write_md(d, folds, locked, target, rows, feats, n_boot)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/s3_fusion.md")


def write_md(d, folds, locked, target, rows, feats, n_boot):
    methods = [c for c in d.columns if c not in ("fold", "y")]
    base = methods[0]
    lines = ["# S3 - RQ2: log + metric fusion", "",
             f"*Target: {target}. {len(rows):,} devices (devices with no events get zero log features), "
             f"{int(rows['label_hw'].sum())} device-health. "
             f"Log features over the predictor's window ({C.WINDOW_DAYS} days ending {C.GAP} days before the "
             f"reference date): {feats.shape[1]} columns (per-template counts, distinct templates, level counts, "
             "volume, active days). Same algorithm and settings as production. Paired DeLong p vs metrics only.*", ""]
    sel = {}
    for name, _, _ in folds:
        f = d[d["fold"] == name]
        y = f["y"].to_numpy()
        b = roc_auc_score(y, f[base].to_numpy())
        rows_ = []
        for m in methods:
            a = EV.auc_with_ci(y, f[m].to_numpy(), n_boot)
            r = {"method": m, "ROC-AUC": f"{a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})",
                 "PR-AUC": f"{average_precision_score(y, f[m].to_numpy()):.3f}", "vs metrics only": "-"}
            if m != base:
                r["vs metrics only"] = (f"{a['value'] - b:+.3f} "
                                        f"(p = {EV.delong_test(y, f[m].to_numpy(), f[base].to_numpy())['p_value']:.3g})")
                if name != locked:
                    sel.setdefault(m, []).append(a["value"] - b)
            rows_.append(r)
        tag = " (locked, reporting only)" if name == locked else " (selection)"
        lines += [f"## {name}{tag}", "", f"{len(f):,} devices, {int(y.sum())} device-health.", "",
                  EV._md(pd.DataFrame(rows_), index=False), ""]
    lines += ["## Adoption (selection folds only; rule: mean gain >= +0.02 ROC-AUC and better on both)", ""]
    for m, v in sel.items():
        ok = np.mean(v) >= 0.02 and min(v) > 0
        lines.append(f"- {m}: mean gain {np.mean(v):+.3f} ({', '.join(f'{x:+.3f}' for x in v)}) -> "
                     f"{'**adopt**' if ok else 'not adopted'}")
    (RESULTS / "s3_fusion.md").write_text("\n".join(lines + [""]), encoding="utf-8")


def prospective(log=print, n_boot=2000):
    """F5: the S3 variants (same configuration as s3_fusion.md), trained on every labelled week and scored on the
    M5 cohort (W38-W41)."""
    from orion_ew.features import features as F
    from orion_ew.evaluation import frozen_eval as FE
    log("[S3-prospective] fusion on W38-W41 (M5 cohort, S0 log devices only)")
    hosts = log_hosts()
    train = pd.read_parquet(C.TRAINING_SET)
    train = M.target_frame(train[(train["source"] != "feedback") & train["host"].isin(hosts)], "hw")[0]
    tr_rows, tr_feats = log_features(train, log)
    store = F.TelemetryStore()
    co, xm, _, _ = FE.cohort(store, log)
    keep = co["host"].isin(hosts).to_numpy()
    co = co[keep].reset_index(drop=True)
    if C.PROFILE:
        co[C.PROFILE_COLS] = xm[keep][:, -len(C.PROFILE_COLS):]
    te_rows, te_feats = log_features(co, log)
    Vtr, Vte = variants(tr_rows, tr_feats), variants(te_rows, te_feats)
    y_tr = tr_rows["label_hw"].to_numpy()
    out = te_rows[["group", "week", "y"]].copy()
    out["unseen"] = ~te_rows["host"].isin(FE.trained_hosts()).to_numpy()   # D3: neither model trained on it
    for v, (x, prof) in Vtr.items():
        out[v] = M.fit(x, y_tr, profile=prof).predict_proba(Vte[v][0])[:, 1]
        log(f"  {v}: scored {len(out):,} devices")
    rank = lambda s: rankdata(s) / len(s)  # noqa: E731
    out["Late fusion (mean rank)"] = (rank(out[list(Vtr)[0]]) + rank(out["Logs only"])) / 2
    out.to_parquet(C.EVAL / "s3_fusion_prospective_predictions.parquet", index=False)
    write_prospective(out, tr_rows, te_feats, n_boot)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/s3_fusion_prospective.md")
    return out


def _table(f, methods, n_boot):
    base, fused = methods[0], "Early fusion (metrics + logs)"
    y = f["y"].to_numpy()
    rows_ = []
    for m in methods:
        a = EV.auc_with_ci(y, f[m].to_numpy(), n_boot)
        ap = EV.pr_auc_with_ci(y, f[m].to_numpy(), n_boot)
        r = {"method": m, "ROC-AUC": f"{a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})",
             "PR-AUC": f"{ap['value']:.3f} ({ap['ci_low']:.3f}-{ap['ci_high']:.3f})", "vs metrics only": "-"}
        if m != base:
            dl = EV.delong_test(y, f[m].to_numpy(), f[base].to_numpy())
            r["vs metrics only"] = f"{dl['diff']:+.3f} (DeLong p = {dl['p_value']:.3g})"
        rows_.append(r)
    dl = EV.delong_test(y, f[fused].to_numpy(), f[base].to_numpy())
    return pd.DataFrame(rows_), dl


def selection_gains():
    """Early fusion minus metrics only on each S3 selection fold, from the saved S3 predictions."""
    p = C.EVAL / "s3_fusion_predictions.parquet"
    if not p.exists():
        return []
    d = pd.read_parquet(p)
    base, fused = "Metrics only (production features)", "Early fusion (metrics + logs)"
    return [roc_auc_score(f["y"], f[fused]) - roc_auc_score(f["y"], f[base])
            for name, f in d.groupby("fold", sort=False) if C.LOCKED_WEEK not in name]


def write_prospective(out, tr_rows, te_feats, n_boot):
    methods = [c for c in out.columns if c not in ("group", "week", "y", "unseen")]
    sel = {"vs everyone": out, "vs clean controls": out[out["group"] != "other"],
           "vs other-ticket devices": out[out["group"] != "control"]}
    n = out["group"].value_counts()
    m5 = C.EVAL / "m5_new_weeks_predictions.parquet"
    m5_pos = int(pd.read_parquet(m5, columns=["y"])["y"].sum()) if m5.exists() else None
    gains = selection_gains()
    lines = ["# S3 prospective - RQ2 fusion on W38-W41 (F5)", "",
             "*The S3 configuration of `s3_fusion.md` (v4: production features, window and template filter; nothing "
             "chosen on these weeks): same log features (S1 templates seen on >= "
             f"{MIN_TEMPLATE_DEVICES} devices, level counts, volume, active days; {te_feats.shape[1]} columns over the "
             f"predictor's window), same three variants, same algorithm and settings as production. Trained once on "
             f"every labelled week (W35-W37, labels <= {C.LABEL_END}; {len(tr_rows):,} S0 log devices, "
             f"{int(tr_rows['label_hw'].sum())} device-health) and scored on the M5 cohort for W38-W41 (same label "
             "definition as M5: first device-health ticket in the period with no ticket in the 14 days before; "
             "negatives = other-ticket devices + clean controls), restricted to `logs.log_hosts()` (the S0 log "
             f"devices, VMs excluded): {n.get('y', 0):,} device-health, {n.get('other', 0):,} other-ticket, "
             f"{n.get('control', 0):,} clean controls. Nothing was chosen on these weeks. Caveat (F3): the D11 "
             "target was decided after the first M5 run on these weeks was seen. 95% CIs: bootstrap "
             f"({n_boot}); p: paired DeLong.*", ""]
    pooled_dl = {}
    for name, f in sel.items():
        t, dl = _table(f, methods, n_boot)
        pooled_dl[name] = dl
        lines += [f"## Pooled W38-W41, {name}", "", f"{len(f):,} devices, {int(f['y'].sum())} device-health.", "",
                  EV._md(t, index=False), ""]
    lines += ["## Per week, vs everyone", ""]
    per_week = []
    for wk, f in out.groupby("week"):
        t, dl = _table(f, methods, max(500, n_boot // 4))
        per_week.append({"week": wk, "devices": len(f), "device-health": int(f["y"].sum()),
                         **{m: t.loc[t["method"] == m, "ROC-AUC"].iat[0] for m in methods},
                         "fused - metrics": f"{dl['diff']:+.3f} (p = {dl['p_value']:.3g})"})
    lines += [EV._md(pd.DataFrame(per_week), index=False), "",
              "W41 is partial (tickets to 10 Oct). Per-week CIs use 500 bootstrap resamples.", ""]
    un = out[out["unseen"]]
    lines += ["## Device-disjoint subset (v4 Tier 3, D3)", "",
              f"Only devices that neither the current nor the frozen model trained on: {int(un['y'].sum())} of "
              f"{int(out['y'].sum())} device-health, {int((un['group'] == 'other').sum()):,} of {n.get('other', 0):,} "
              f"other-ticket, {int((un['group'] == 'control').sum()):,} of {n.get('control', 0):,} clean controls. "
              "The fresh controls of D1 have no event logs (core tables only), so they are not in this test.", ""]
    for name, f in (("vs everyone", un), ("vs other-ticket devices", un[un["group"] != "control"])):
        if 0 < f["y"].sum() < len(f):
            t, _ = _table(f, methods, n_boot)
            lines += [f"### {name}", "", f"{len(f):,} devices, {int(f['y'].sum())} device-health.", "",
                      EV._md(t, index=False), ""]
    g = pooled_dl["vs everyone"]
    pb = EV.paired_bootstrap(roc_auc_score, out["y"], out["Early fusion (metrics + logs)"],
                             out[methods[0]], n_boot=n_boot)
    lines += ["## Coverage", "",
              "Only devices with S0 logs are scored: the Orion top-up of 10 Oct pulled core telemetry (not logs) for "
              "the 6,897 ticket devices first seen in the W38-W41 tickets, so most of the M5 cohort's device-health "
              f"devices are not here ({int(out['y'].sum())} of {m5_pos if m5_pos is not None else 'n/a'}). "
              "Per-week positive counts are in the table above.", ""]
    lines += ["## Two separate answers", "",
              f"**(a) Science: does fusion improve early warning?** Pooled over W38-W41 (vs everyone), early fusion "
              f"minus metrics only = {g['diff']:+.4f} ROC-AUC (paired bootstrap 95% CI {pb['ci_low']:+.4f} to "
              f"{pb['ci_high']:+.4f}; DeLong p = {g['p_value']:.3g}). "
              + ("On genuinely later weeks fusion gives a small, significant improvement, consistent in direction "
                 "with every earlier fold." if g["diff"] > 0 and g["p_value"] < 0.05 else
                 "The difference is not significant on these weeks." if g["p_value"] >= 0.05 else
                 "Fusion is worse on these weeks."),
              "",
              "**(b) Product: is the gain above the +0.02 adoption bar?** The bar is defined on the selection weeks "
              f"(W35 <-> W36), where the mean gain was {np.mean(gains) if gains else float('nan'):+.3f} "
              f"({', '.join(f'{x:+.3f}' for x in gains)}; `s3_fusion.md`), so the product rule "
              f"says **{'adopted' if gains and np.mean(gains) >= 0.02 and min(gains) > 0 else 'not adopted'}**, "
              "and prospective weeks cannot change that decision under the protocol. "
              f"For information: the prospective pooled gain is {g['diff']:+.4f}, "
              + ("which clears +0.02." if g["diff"] >= 0.02 else
                 "just under +0.02, and its CI spans the bar." if pb["ci_high"] >= 0.02 else
                 "below +0.02."),
              ""]
    (RESULTS / "s3_fusion_prospective.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    import sys
    prospective() if "--prospective" in sys.argv else run()
