"""Two checks of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits): gap 1 against gap 3 for the best setting of each arm, and the reproduction of the round-1 best setting inside the round-2 code on the round-1 frame."""

from __future__ import annotations

import json
from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.issue_b import frame as R1F
from ew.issue_b import measures as ME
from ew.frame_v3b import measures as MS
from ew.frame_v3b import models as MD
from ew.frame_v3b import run as RN
from ew.frame_v3b import settings as ST


def gap_compare(best: pd.DataFrame, log=ST.log) -> pd.DataFrame:
    """For the best setting of each arm: tickets named in the top 3 and top 1 and their hours at gap 1 and at gap 3 (calibrated scores), on all scorable tickets of each gap and on the tickets
    that are scorable at both."""
    w1, w3 = RN.World(1), RN.World(3)
    arm_best = best[best["is_best"]].sort_values(["arm", "cal_top3_named", "cal_top1_named"], ascending=[True, False, False]).drop_duplicates("arm")
    out = []
    for r in arm_best.itertuples():
        one = best[(best["arm"] == r.arm) & (best["algo"] == r.algo) & best["is_best"]].copy()
        c1 = RN.calibrated(w1, one, 1)[(r.arm, r.algo)]
        c3 = RN.calibrated(w3, one, 3)[(r.arm, r.algo)]
        h = {}
        for g, w, c in ((1, w1, c1), (3, w3, c3)):
            h[g] = MS.hits(w.ctx, MS.rank_rows(c["cal"], w.open_v))
        both = w1.ctx.has_row & w3.ctx.has_row
        Hh = np.where(np.isnan(w1.ctx.H), 0.0, w1.ctx.H)
        for lab, m1, m3 in (("scorable at the gap", w1.ctx.has_row, w3.ctx.has_row), ("scorable at both gaps", both, both)):
            row: Dict[str, Any] = {"arm": r.arm, "algo": RN.ALGO_TITLE[r.algo], "setting": r.setting, "scaling": r.scaling, "tickets_compared": lab}
            for g, m in ((1, m1), (3, m3)):
                row.update({f"gap{g}_scorable": int(m.sum()), f"gap{g}_top3_named": int((m & h[g][0]).sum()), f"gap{g}_top3_hours": float(Hh[m & h[g][0]].sum()),
                            f"gap{g}_top1_named": int((m & h[g][1]).sum()), f"gap{g}_top1_hours": float(Hh[m & h[g][1]].sum()), f"gap{g}_scorable_hours": float(Hh[m].sum())})
            out.append(row)
        log(f"gap compare {r.arm}: done")
    return pd.DataFrame(out)


def reproduce_round1(log=ST.log) -> pd.DataFrame:
    """Round 1's best random forest (max_depth 8, leaf 5, 500 trees, core_events, week-standardised) refitted with the round-2 model code on the round-1 frame (3-day gap, 14-day label, its
    purge): per issue the ROC-AUC against the stored job, the largest difference of the scores from the stored predictions, and the validation top-3 and top-1 tickets named correctly against
    the saved figures of round 1 (1,131 and 679 of 1,345)."""
    from ew.core import config, paths
    from ew.contest.store import read_rows
    seed = int(config.load_project_config()["seeds"][0])
    setting = {"n_estimators": 500, "max_depth": 8, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": "balanced"}
    train = R1F.load_block("train", "core_events", "week")
    train = train[~train["purged"]].reset_index(drop=True)
    valid = R1F.load_block("validation", "core_events", "week")
    cols = [c for c in MD.input_columns(train) if c not in ("purged", "reaches_next_block")]          # the round-1 frame's two bookkeeping flags are not inputs (264 inputs, as in the stored jobs)
    tg = ST.targets()
    S = np.full((len(valid), len(tg)), np.nan)
    rows = []
    stored = read_rows("issue_b")
    stored = stored[(stored["status"] == "ok") & (stored["candidate"] == "random_forest")]
    body = stored["params_json"].map(json.loads)
    keep = body.map(lambda b: {k: v for k, v in b["setting"].items() if k != "issue"} == setting) & stored["variant_json"].map(lambda v: json.loads(v) == {"input_set": "core_events", "scaling": "week"})
    stored = stored[keep.to_numpy()]
    for i, issue in enumerate(tg):
        model, (sc,) = MD.fit_predict(train, cols, f"t{i}", "random_forest", {**setting, "issue": issue}, seed, [valid])
        S[:, i] = sc
        job = stored[stored["params_json"].map(lambda x, issue=issue: json.loads(x)["setting"]["issue"] == issue)].iloc[0]
        pr = pd.read_parquet(paths.get_prediction_path("issue_b", job["key"]))
        old = pd.Series(pr["score"].to_numpy(), index=pd.MultiIndex.from_arrays([pr["pc_key"], pr["ref_day"].astype(str)]))
        new = pd.Series(sc, index=pd.MultiIndex.from_arrays([valid["pc_key"], pd.to_datetime(valid["ref_day"]).astype(str)]))
        d = (new.reindex(old.index) - old).abs()
        rows.append({"issue": issue, "roc_auc_now": float(np.nan), "roc_auc_stored": float(json.loads(job["metrics_json"])["roc_auc"]), "max_abs_score_difference": float(d.max()), "rows_compared": int(len(old))})
        log(f"repro {issue}: max score difference {float(d.max()):.2e}")
    from sklearn.metrics import roc_auc_score
    for i, r in enumerate(rows):
        r["roc_auc_now"] = float(roc_auc_score(valid[f"t{i}"], S[:, i]))
    po = pd.read_parquet(paths.get_root() / "results" / "issue_b" / "population" / "P.parquet")
    t, _ = ME.validation_tickets(po, valid[["pc_key", "ref_day", "weight", "label"] + [f"t{i}" for i in range(len(tg))]])
    rank = ME.rank_from_scores(S, t["row"].to_numpy())
    tm = ME.ticket_measures(rank, t)
    out = pd.DataFrame(rows)
    out["top3_tickets_named_now"] = int(tm["top3"].sum())
    out["top1_tickets_named_now"] = int(tm["top1"].sum())
    out["scorable_tickets"] = int(len(t))
    return out
