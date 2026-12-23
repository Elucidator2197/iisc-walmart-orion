"""T20 - Prospective backtest: run the product as it would have run on an earlier day.

For an as-of date S: train only on examples with reference dates on or before S, score every monitored device with
the telemetry window ending on S, then check who files a device-health ticket in the next H days.

Scored population = every ticket device + the clean controls (fleet weight 1/f for controls), minus EVERY device used
in training as of S (V7: positives, other-ticket negatives and controls), so no device is both trained on and scored.
Devices with any ticket in the RECENT_TICKET_DAYS up to S (V6: the product's shared rule) are reported separately as
"known problems".

Rolling: every Sunday S whose label window fits inside the telemetry adds a backtest, so new weeks (T48) add more.
Run: python3 -m orion_ew.evaluation.backtest
"""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.evaluation import baselines as BL
from orion_ew.models import calibration as CAL
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.models import model as M
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

HORIZONS = _cfg("evaluation", "backtest")["HORIZONS"]
MIN_TRAIN_POS = _cfg("evaluation", "backtest")["MIN_TRAIN_POS"]
KS = _cfg("evaluation", "backtest")["KS"]
CAPACITY = _cfg("evaluation", "backtest")["CAPACITY"]
N_BOOT = _cfg("evaluation", "backtest")["N_BOOT"]
RESULTS = _paths("evaluation.backtest")["RESULTS"]
GROUPS = {"new": f"No ticket of any kind in the {C.RECENT_TICKET_DAYS} days up to the as-of date (the early-warning case)",
          "known": f"A ticket in the {C.RECENT_TICKET_DAYS} days up to the as-of date (known problems)"}
BASELINES = _cfg("evaluation", "backtest")["BASELINES"]


def plans(train, last_day):
    """[(as_of, horizon)]: Sundays whose label window ends by the last telemetry day and with enough positives."""
    hw = train.loc[(train["source"] == "incident") & (train["label_hw"] == 1), "ref_date"]
    out = []
    for h in HORIZONS:
        for s in pd.date_range(train["ref_date"].min(), F.from_day(last_day), freq="W-SUN"):
            if F.to_day(s) + h <= last_day and (hw <= s).sum() >= MIN_TRAIN_POS:
                out.append((s, h))
    return out


def train_as_of(train, s):
    df, label = M.target_frame(train[(train["source"] != "feedback") & (train["ref_date"] <= s)], "hw")
    x, y = M.model_x(df), df[label].to_numpy()
    cm, _, learn = M.calibrated_fit(x, y)
    return cm, df, y, learn


def population(store, inc, devices, trained_hosts, s, h):
    """Scored devices with features at S, label, group and fleet weight."""
    day = F.to_day(s)
    tick_hosts = sorted(inc["host"].unique())
    clean = sorted(set(devices.loc[devices["pool"] == "control_pull", "host"]) & set(store.index) - set(tick_hosts))
    hosts = np.array(tick_hosts + clean)
    is_ctrl = np.r_[np.zeros(len(tick_hosts), bool), np.ones(len(clean), bool)]
    x, cov = F.feature_matrix(store, list(hosts), [day] * len(hosts), C.LOOKBACK - C.GAP)
    ok = cov >= C.MIN_COVERAGE
    # D10: excluded virtual controls are not in the store; they count as ineligible, as in reports.fleet_fraction.
    n_vm = len(set(devices.loc[devices["pool"] == "control_pull", "host"]) - set(tick_hosts) - set(store.index)
               & F.virtual_hosts()) if C.EXCLUDE_VIRTUAL else 0
    eligible_share = float(ok[is_ctrl].sum() / (is_ctrl.sum() + n_vm))
    keep = ok & ~np.isin(hosts, list(trained_hosts))
    n_trained_out = int((ok & np.isin(hosts, list(trained_hosts))).sum())
    hosts, is_ctrl, x = hosts[keep], is_ctrl[keep], x[keep]

    hwd = inc.loc[inc["is_hardware"].astype(bool), ["host", "opened_at"]].assign(d=lambda t: t["opened_at"].dt.normalize())
    label = set(hwd.loc[(hwd["d"] > s) & (hwd["d"] <= s + pd.Timedelta(days=h)), "host"])
    known = F.recent_ticket_hosts(inc, s)
    older = set(hwd.loc[hwd["d"] <= s, "host"]) - known
    group = np.where(np.isin(hosts, list(known)), "known", np.where(np.isin(hosts, list(older)), "older", "new"))
    n_ctrl = int(is_ctrl.sum())
    frac = n_ctrl / (C.FLEET_NO_TICKET_DEVICES * eligible_share) if C.FLEET_NO_TICKET_DEVICES else None
    w = np.where(is_ctrl, 1 / frac, 1.0) if frac else np.ones(len(hosts))
    feat = pd.DataFrame(x, columns=C.FEATURE_COLS)
    xm = np.hstack([x, F.profile_codes(hosts, devices, [day] * len(hosts))]) if C.PROFILE else x
    info = {"ticket_devices_scored": int((~is_ctrl).sum()), "controls_scored": n_ctrl,
            "controls_eligible_share": eligible_share, "neg_fraction": frac,
            "trained_devices_excluded": n_trained_out,
            "older_ticket_devices_excluded": int((group == "older").sum())}
    return hosts, xm, feat, np.isin(hosts, list(label)).astype(int), group, w, is_ctrl, info


def _stats(y, p, w, budgets, ks):
    """[ROC-AUC, PR-AUC, capacity precision..., capacity recall..., top-k precision..., top-k recall...]."""
    order = np.argsort(-p, kind="mergesort")
    cw, cp = np.cumsum(w[order]), np.cumsum((w * y)[order])
    idx = np.minimum(np.searchsorted(cw, np.r_[budgets, ks], side="left"), len(cw) - 1)
    prec, rec = cp[idx] / cw[idx], cp[idx] / cp[-1] if cp[-1] else np.full(len(idx), np.nan)
    both = 0 < y.sum() < len(y)
    roc = roc_auc_score(y, p, sample_weight=w) if both else np.nan
    pr = average_precision_score(y, p, sample_weight=w) if both else np.nan
    nb = len(budgets)
    return np.r_[roc, pr, prec[:nb], rec[:nb], prec[nb:], rec[nb:]]


def assess(y, p, w, strata, h, n_boot=N_BOOT):
    """Point estimates + stratified-bootstrap 95% CIs for every _stats() entry."""
    budgets = np.array(CAPACITY) * h
    point = _stats(y, p, w, budgets, KS)
    lo = hi = np.full(len(point), np.nan)
    if n_boot and y.sum() >= 5:
        rng = np.random.default_rng(C.RANDOM_STATE)
        cells = [np.flatnonzero(strata == v) for v in np.unique(strata)]
        boots = np.array([_stats(y[i], p[i], w[i], budgets, KS) for i in (
            np.concatenate([rng.choice(c, len(c)) for c in cells]) for _ in range(n_boot))])
        lo, hi = np.nanpercentile(boots, [2.5, 97.5], axis=0)
    return point, lo, hi


def tier_rows(y, p, w, tiers, h):
    cuts = sorted(((k, v["threshold"]) for k, v in tiers.items() if v["threshold"] is not None), key=lambda kv: -kv[1])
    rows, upper = [], np.inf
    for name, cut in cuts:
        m = (p >= cut) & (p < upper)
        n, tp = int(m.sum()), int(y[m].sum())
        lo, hi = EV.wilson_ci(tp, n) if n else (np.nan, np.nan)
        rows.append({"tier": name, "cut_off": cut, "devices": n, "true_positives": tp,
                     "precision": tp / n if n else np.nan, "ci_low": lo, "ci_high": hi,
                     "recall": tp / max(1, y.sum()), "alerts_per_day": n / h,
                     "fleet_precision": (w * y)[m].sum() / w[m].sum() if n else np.nan,
                     "fleet_alerts_per_day": w[m].sum() / h})
        upper = cut
    return rows


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    store = F.TelemetryStore()
    train = pd.read_parquet(C.TRAINING_SET)
    devices = pd.read_parquet(C.DEVICES).drop_duplicates("host")
    hw_model = devices.set_index("host")["model"]
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"])
    inc = inc[inc["host"].isin(store.index)]
    runs = plans(train, F.label_last_day(store))
    latest = {h: max(s for s, hh in runs if hh == h) for h in {hh for _, hh in runs}}

    summary, capacity, topk, tiers_out, info_out = [], [], [], [], {}
    for s, h in runs:
        tag = {7: "A", 14: "B"}.get(h, "") if latest[h] == s else ""
        name = f"{tag + ': ' if tag else ''}{s:%d %b} +{h}d"
        log(f"[backtest] {name}: train on refs <= {s.date()}, label = device-health ticket "
            f"{(s + pd.Timedelta(days=1)).date()}..{(s + pd.Timedelta(days=h)).date()}")
        cm, tr_df, y_learn, learn = train_as_of(train, s)
        trained = set(tr_df["host"])     # V7: every trained device, not only trained controls
        hosts, xm, feat, y, group, w, is_ctrl, info = population(store, inc, devices, trained, s, h)
        p = cm.score(xm)
        tiers = CAL.cutoffs(C.CALIBRATION["tiers"], y_learn, learn, p)
        base = BL.scores(tr_df, feat, y_learn, tr_df["host"].map(hw_model).to_numpy(),
                         pd.Series(hosts).map(hw_model).to_numpy())
        info.update({"as_of": str(s.date()), "horizon_days": h, "train_rows": len(tr_df),
                     "train_positives": int(y_learn.sum())})
        info_out[name] = info
        strata = y * 2 + is_ctrl
        for g in GROUPS:
            m = group == g
            if not m.any():
                continue
            for scale, ww in (("sample", np.ones(m.sum())), ("fleet", w[m])):
                if scale == "fleet" and not info["neg_fraction"]:
                    continue
                pt, lo, hi = assess(y[m], p[m], ww, strata[m], h, n_boot if g == "new" else 0)
                nb, nk = len(CAPACITY), len(KS)
                row = {"backtest": name, "as_of": str(s.date()), "horizon_days": h, "group": g, "scale": scale,
                       "devices": float(ww.sum()), "positives": int(y[m].sum()),
                       "base_rate": float((ww * y[m]).sum() / ww.sum()),
                       "roc_auc": pt[0], "roc_ci_low": lo[0], "roc_ci_high": hi[0],
                       "pr_auc": pt[1], "pr_ci_low": lo[1], "pr_ci_high": hi[1]}
                row["pr_lift"] = row["pr_auc"] / row["base_rate"] if row["base_rate"] else np.nan
                if g == "new":
                    for k, v in BASELINES.items():
                        b = base[k][m]
                        row[f"{k}_roc"] = roc_auc_score(y[m], b, sample_weight=ww) if 0 < y[m].sum() < m.sum() else np.nan
                        row[f"{k}_pr"] = average_precision_score(y[m], b, sample_weight=ww) if y[m].sum() else np.nan
                summary.append(row)
                common = {"backtest": name, "group": g, "scale": scale}
                capacity += [{**common, "alerts_per_day": a, "alerts_total": a * h, "precision": pt[2 + i],
                              "ci_low": lo[2 + i], "ci_high": hi[2 + i], "recall": pt[2 + nb + i],
                              "recall_ci_low": lo[2 + nb + i], "recall_ci_high": hi[2 + nb + i],
                              "true_alerts_per_day": pt[2 + nb + i] * (ww * y[m]).sum() / h}
                             for i, a in enumerate(CAPACITY)]
                topk += [{**common, "k": k, "precision": pt[2 + 2 * nb + i], "ci_low": lo[2 + 2 * nb + i],
                          "ci_high": hi[2 + 2 * nb + i], "recall": pt[2 + 2 * nb + nk + i]} for i, k in enumerate(KS)]
            tiers_out += [{"backtest": name, "group": g, **r} for r in tier_rows(y[m], p[m], w[m], tiers, h)]
        new = [r for r in summary if r["backtest"] == name and r["group"] == "new"]
        log("   " + " | ".join(f"{r['scale']}: AUC {r['roc_auc']:.3f} PR-AUC {r['pr_auc']:.4f} "
                                f"({r['positives']} pos)" for r in new))

    tables = {"summary": pd.DataFrame(summary), "capacity": pd.DataFrame(capacity), "topk": pd.DataFrame(topk),
              "tiers": pd.DataFrame(tiers_out)}
    for k, df in tables.items():
        df.to_csv(RESULTS / f"backtest_{k}.csv", index=False)
    (RESULTS / "backtest.json").write_text(json.dumps({"populations": info_out, "summary": summary},
                                                      indent=2, default=float))
    write_md(tables, info_out)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/backtest.md (+ CSVs, JSON)")
    return tables


def _ci(v, lo, hi, fmt="{:.3f}"):
    if np.isnan(v):
        return "n/a"
    return fmt.format(v) + ("" if np.isnan(lo) else f" ({fmt.format(lo)}-{fmt.format(hi)})")


def write_md(t, info):
    sm = t["summary"]
    pop = pd.DataFrame([{"backtest": k, "as_of": v["as_of"], "horizon": v["horizon_days"],
                         "train rows": v["train_rows"], "train positives": v["train_positives"],
                         "ticket devices scored": v["ticket_devices_scored"], "controls scored": v["controls_scored"],
                         "trained devices excluded": v.get("trained_devices_excluded", "n/a"),
                         "older-ticket devices excluded": v["older_ticket_devices_excluded"],
                         "1 control =": f"{1 / v['neg_fraction']:,.0f} fleet devices" if v["neg_fraction"] else "n/a"}
                        for k, v in info.items()])
    head = sm.assign(**{"ROC-AUC": [_ci(*r) for r in sm[["roc_auc", "roc_ci_low", "roc_ci_high"]].to_numpy()],
                        "PR-AUC": [_ci(*r, fmt="{:.4f}") for r in sm[["pr_auc", "pr_ci_low", "pr_ci_high"]].to_numpy()],
                        "devices": sm["devices"].round().astype(int), "base rate": sm["base_rate"].map("{:.5f}".format),
                        "x random": sm["pr_lift"].map("{:.1f}".format)})
    cols = ["backtest", "group", "scale", "devices", "positives", "base rate", "ROC-AUC", "PR-AUC", "x random"]
    new = sm[sm["group"] == "new"]
    base_cols = ["backtest", "scale", "roc_auc", "pr_auc"] + [c for k in BASELINES for c in (f"{k}_roc", f"{k}_pr")]
    base = new[base_cols].rename(columns={"roc_auc": "model_roc", "pr_auc": "model_pr", **{
        f"{k}_{m}": f"{v} {m}" for k, v in BASELINES.items() for m in ("roc", "pr")}})
    cap = t["capacity"][t["capacity"]["group"] == "new"].assign(
        precision=lambda d: [_ci(*r) for r in d[["precision", "ci_low", "ci_high"]].to_numpy()],
        recall=lambda d: [_ci(*r) for r in d[["recall", "recall_ci_low", "recall_ci_high"]].to_numpy()])
    tk = t["topk"][t["topk"]["group"] == "new"].assign(
        precision=lambda d: [_ci(*r) for r in d[["precision", "ci_low", "ci_high"]].to_numpy()])
    tiers = t["tiers"][t["tiers"]["group"] == "new"] if len(t["tiers"]) else None
    lines = [
        "# T20 - Prospective backtest", "",
        "The product run as it would have run on an earlier day: train only on what was known on the as-of date, "
        "score every monitored device with the telemetry window ending that day, then wait H days and check who "
        "files a device-health ticket. A = the latest 7-day backtest, B = the latest 14-day one; other rows come "
        "from the rolling schedule.", "",
        "- **Scored:** every ticket device and clean control with enough telemetry, minus every device used in "
        "training as of that day (positives, other-ticket negatives and controls; V7). No device is both trained "
        "on and scored. Ticket devices have fleet weight 1; each control stands for many fleet devices.",
        f"- **Groups:** `new` = {GROUPS['new']}; `known` = {GROUPS['known']} (the product's known-problem rule). "
        f"Devices with an earlier device-health ticket but no ticket in the last {C.RECENT_TICKET_DAYS} days are "
        "left out (counted below). Tickets start on 26 Aug, so the look-back is shorter for early as-of dates.",
        "- **Fleet scale:** weights from the Orion fleet count (T10); controls stand for the eligible no-ticket fleet "
        f"(same >= {C.MIN_COVERAGE}-day coverage filter). Fleet CIs are a stratified bootstrap (2000) over label x pool.",
        "- **Labels:** a device-health ticket in the window, by the cleaned keyword taxonomy. Only tickets that link to "
        "an Orion device count, so many real problems look healthy: fleet precision is a lower bound.", "",
        "## Populations", "", EV._md(pop, index=False), "",
        "## Ranking", "", EV._md(head[cols], index=False), "",
        "## Against baselines (`new` group, point estimates)", "", EV._md(base, index=False, floatfmt=".4f"), "",
        "## Precision at team capacity (`new` group)", "",
        "'N alerts a day' = N devices a day for the whole horizon; at fleet scale these are real fleet devices.", "",
        EV._md(cap[["backtest", "scale", "alerts_per_day", "alerts_total", "precision", "recall",
                    "true_alerts_per_day"]], index=False), "",
        "## Precision among the top-k devices (`new` group)", "",
        EV._md(tk[["backtest", "scale", "k", "precision", "recall"]], index=False), "",
        "## Risk tiers (`new` group)", "",
        "Calibrated-probability bands; cut-offs as in the product. Wilson CIs on sample precision.", "",
        EV._md(tiers.drop(columns="group"), index=False) if tiers is not None else
        "No probability tier cut-off reached its precision target on the learning data, so no device is in a "
        "probability tier. The product's tiers are alert budgets (top N a day), shown in the capacity table above.", "",
    ]
    (RESULTS / "backtest.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
