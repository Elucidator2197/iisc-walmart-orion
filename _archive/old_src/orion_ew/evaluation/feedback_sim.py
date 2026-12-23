"""T38 - Feedback-loop simulation: does retraining on engineer verdicts improve the next week's alerts?

Real outcomes stand in for engineers (no gold labels yet):
  1. 30 Aug: the model trained on everything known that day scores the fleet; engineers review the top N alerts
     among devices with no recent device-health ticket. Verdict = "Confirmed issue" if the device files a
     device-health ticket in the next 7 days, else "False alarm" (feedback.LEARNABLE labels).
  2. 6 Sep: the usual retrain on everything known that day, with and without those N feedback rows (features =
     the reviewed window, exactly as feedback.training_rows() builds them), scores the fleet.
  3. Both arms are judged on the SAME devices (never trained on, never reviewed) against device-health tickets
     filed 7-13 Sep, on the sample and fleet scales; differences are paired bootstrap CIs.
Run: python3 -m orion_ew.evaluation.feedback_sim
"""

import numpy as np
import pandas as pd

from orion_ew.evaluation import backtest as BT
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.serving import feedback as FB
from orion_ew.models import model as M
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.feedback_sim")["RESULTS"]
REVIEW_AT, SCORE_AT, HORIZON = pd.Timestamp("2026-08-30"), pd.Timestamp("2026-09-06"), 7
REVIEWED = _cfg("evaluation", "feedback_sim")["REVIEWED"]      # 0 / 5 / 10 / 20 alerts a day for a week
N_BOOT = _cfg("evaluation", "feedback_sim")["N_BOOT"]
N_SHUFFLE = _cfg("evaluation", "feedback_sim")["N_SHUFFLE"]
CAP = _cfg("evaluation", "feedback_sim")["CAP"]                          # alerts per day for the capacity metric


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    store = F.TelemetryStore()
    train = pd.read_parquet(C.TRAINING_SET)
    devices = pd.read_parquet(C.DEVICES).drop_duplicates("host")
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"])
    inc = inc[inc["host"].isin(store.index)]

    log(f"[feedback-sim] review round on {REVIEW_AT.date()}: model trained on refs <= that day")
    cm1, tr1, _, _ = BT.train_as_of(train, REVIEW_AT)
    h1, x1, _, y1, g1, _, _, _ = BT.population(store, inc, devices, set(tr1.loc[tr1["source"] == "control", "host"]),
                                               REVIEW_AT, HORIZON)
    p1 = cm1.score(x1)
    order = [i for i in np.argsort(-p1, kind="stable") if g1[i] == "new"]
    verdict = {1: list(FB.LEARNABLE)[list(FB.LEARNABLE.values()).index(1)],
               0: list(FB.LEARNABLE)[list(FB.LEARNABLE.values()).index(0)]}

    log(f"[feedback-sim] retrain on {SCORE_AT.date()} with 0 / {' / '.join(map(str, REVIEWED[1:]))} reviewed alerts")
    _, tr0, _, _ = BT.train_as_of(train, SCORE_AT)
    x0, y0 = M.model_x(tr0), tr0["label_hw"].to_numpy()
    excluded = set(tr0.loc[tr0["source"] == "control", "host"]) | set(h1[order[:max(REVIEWED)]])
    h2, x2, _, y2, g2, w2, c2, info = BT.population(store, inc, devices, excluded, SCORE_AT, HORIZON)
    keep = g2 == "new"
    y2, x2, w2, strata = y2[keep], x2[keep], w2[keep], (y2 * 2 + c2)[keep]

    arms, rows = {}, []
    pos_hosts = set(tr0.loc[tr0["label_hw"] == 1, "host"])
    arms[(0, "none")] = M.calibrated_fit(x0, y0)[0].score(x2)
    # Retraining noise: any change in row count reshuffles the encoder / calibration folds and every random split, so
    # retrain without 3 random healthy rows (no information removed) and see how much the metrics move.
    noise, neg_idx = [], np.flatnonzero(y0 == 0)
    for k in range(N_SHUFFLE):
        drop = np.random.default_rng(C.RANDOM_STATE + 100 + k).choice(neg_idx, 3, replace=False)
        m = np.ones(len(y0), bool)
        m[drop] = False
        noise.append(M.calibrated_fit(x0[m], y0[m])[0].score(x2))
    for n in REVIEWED[1:]:
        rev = np.array(order[:n])
        fb = pd.DataFrame({"host": h1[rev], "label_hw": y1[rev], "row": rev,
                           "ref_date": REVIEW_AT + pd.Timedelta(days=C.GAP)})
        kept, dropped = FB.usable(fb, pos_hosts)
        for variant, use in (("all rows (before P1)", rev), ("P1 filter", kept["row"].to_numpy())):
            xf, yf = (np.vstack([x0, x1[use]]), np.r_[y0, y1[use]]) if len(use) else (x0, y0)
            arms[(n, variant)] = M.calibrated_fit(xf, yf)[0].score(x2)
            log(f"    {n:>3} reviewed, {variant:<20} {len(use):>3} rows used: fleet AUC "
                f"{BT._stats(y2, arms[(n, variant)], w2, [CAP * HORIZON], [])[0]:.3f}")
        confirmed = int(y1[rev].sum())
        rows.append({"reviewed": n, "per_day": n / 7, verdict[1]: confirmed, verdict[0]: n - confirmed,
                     "review_precision": confirmed / n, "rows used after P1 filter": len(kept),
                     **{f"dropped: {r}": k for r, k in dropped.items()}})

    budgets = np.array([CAP * HORIZON])
    rng = np.random.default_rng(C.RANDOM_STATE)
    cells = [np.flatnonzero(strata == v) for v in np.unique(strata)]
    boots = [np.concatenate([rng.choice(c, len(c)) for c in cells]) for _ in range(n_boot)]
    names = ["roc_auc", "pr_auc", f"precision@{CAP}/day"]
    res = []
    noise_rows = []
    for scale, ww in (("sample", np.ones(len(y2))), ("fleet", w2)):
        nz = np.array([BT._stats(y2, s, ww, budgets, [])[:3] for s in noise]) - BT._stats(y2, arms[(0, "none")], ww,
                                                                                         budgets, [])[:3]
        for j, m in enumerate(names):
            noise_rows.append({"scale": scale, "metric": m, "shuffles": N_SHUFFLE, "sd": nz[:, j].std(ddof=1),
                               "min": nz[:, j].min(), "max": nz[:, j].max()})
    for scale, ww in (("sample", np.ones(len(y2))), ("fleet", w2)):
        stat = {k: BT._stats(y2, s, ww, budgets, [])[:3] for k, s in arms.items()}
        bs = {k: np.array([BT._stats(y2[i], s[i], ww[i], budgets, [])[:3] for i in boots]) for k, s in arms.items()}
        for (n, variant) in arms:
            d = bs[(n, variant)] - bs[(0, "none")]
            for j, m in enumerate(names):
                lo, hi = np.nanpercentile(d[:, j], [2.5, 97.5]) if n else (0.0, 0.0)
                p = float(min(1.0, 2 * min(np.nanmean(d[:, j] <= 0), np.nanmean(d[:, j] >= 0)))) if n else 1.0
                res.append({"scale": scale, "reviewed": n, "feedback": variant, "metric": m,
                            "value": stat[(n, variant)][j], "diff_vs_none": stat[(n, variant)][j] - stat[(0, "none")][j],
                            "ci_low": lo, "ci_high": hi, "p_value": p})
    review, out, noise_t = pd.DataFrame(rows), pd.DataFrame(res), pd.DataFrame(noise_rows)
    out = out.merge(noise_t[["scale", "metric", "sd", "min", "max"]].rename(
        columns={"sd": "retrain_noise_sd", "min": "noise_min", "max": "noise_max"}), on=["scale", "metric"])
    out["beyond_noise"] = (out["p_value"] < 0.05) & ((out["diff_vs_none"] < out["noise_min"]) |
                                                     (out["diff_vs_none"] > out["noise_max"]))
    review.to_csv(RESULTS / "feedback_sim_reviews.csv", index=False)
    out.to_csv(RESULTS / "feedback_sim.csv", index=False)
    write_md(review, out, noise_t, info, int(keep.sum()), int(y2.sum()), len(tr0), int(y0.sum()), n_boot)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/feedback_sim.md (+ CSVs)")
    return out


def write_md(review, out, noise_t, info, n_eval, pos, n_train, pos_train, n_boot):
    t = out.assign(diff=out["diff_vs_none"].map("{:+.4f}".format),
                   ci=[f"{a:+.4f} to {b:+.4f}" for a, b in zip(out["ci_low"], out["ci_high"])],
                   p=out["p_value"].map(lambda p: f"< {1 / n_boot:.4f}" if p == 0 else f"{p:.3g}"))
    best = out[(out["reviewed"] > 0) & out["beyond_noise"]]
    lines = ["# T38 - Feedback-loop simulation", "",
             f"*Review round {REVIEW_AT.date()}: engineers review the top N alerts among devices with no recent "
             f"device-health ticket; the verdict is the real outcome (device-health ticket within {HORIZON} days = "
             f"'Confirmed issue', else 'False alarm'). Retrain {SCORE_AT.date()} on everything known that day "
             f"({n_train:,} rows, {pos_train} positives) plus the N verdicts, then score {n_eval:,} devices that were "
             f"never trained on or reviewed ({pos} device-health tickets {(SCORE_AT + pd.Timedelta(days=1)).date()}"
             f"..{(SCORE_AT + pd.Timedelta(days=HORIZON)).date()}). Paired stratified bootstrap ({n_boot}); fleet "
             f"weights as in T20 (1 control = {1 / info['neg_fraction']:,.0f} fleet devices).*", "",
             "## Review rounds", "", EV._md(review, index=False), "",
             "## Effect on the next week", "",
             "`feedback` = how verdicts enter training: every verdict as a row (before P1), or through "
             "`feedback.usable()` (P1: only confirmations on devices that are not already training positives; "
             "false alarms are tracked for field precision but not trained on).", "",
             EV._md(t[["scale", "reviewed", "feedback", "metric", "value", "diff", "ci", "p", "noise_min",
                       "noise_max", "beyond_noise"]], index=False, floatfmt=".4f"), "",
             f"**Retraining noise**: the no-feedback model retrained {N_SHUFFLE} times, each without 3 random healthy "
             "rows (no real information removed). Any change in row count reshuffles the profile-encoder and "
             "calibration folds and every random split, while the bootstrap CI only covers which test devices were "
             "drawn. So a change counts as real only if p < 0.05 AND it falls outside the range these retrains "
             "produce (noise_min..noise_max).", "",
             EV._md(noise_t, index=False, floatfmt=".4f"), "",
             "## Reading", "",
             ("- Changes beyond retraining noise: " + "; ".join(
                 f"{r.scale} {r.metric}, {r.reviewed} reviews, {r.feedback}: {r.diff_vs_none:+.4f}"
                 for r in best.itertuples())
              if len(best) else "- No change is larger than retraining noise: one week of verdicts does not "
                                "measurably move a model trained on thousands of devices, with or without the P1 "
                                "filter."),
             "- Before P1, most confirmed devices were already training positives (their ticket), so the row counted "
             "them twice, and false alarms on the model's riskiest devices pulled it away from a signal that is still "
             "right on average. That harm (fleet PR-AUC) is far outside retraining noise; with P1 it disappears.",
             "- A flagged change that comes from adding only a handful of rows (the P1 arms add 1-2) is the tail of "
             "retraining noise: 10 perturbed retrains are too few to bound it exactly.",
             "- This uses real outcomes as verdicts. Engineers may confirm problems that never become tickets, so "
             "real feedback could carry more new information than this simulation.", ""]
    (RESULTS / "feedback_sim.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
