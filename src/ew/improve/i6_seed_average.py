"""I6 seed averaging (switch I6). The 8 per-issue XGBoost models are fitted with 5 seeds (0-4) and their raw chances (validation and out-of-fold) are averaged before calibration. Seeds 1 and 2 are the improve_v1 noise
refits (same rows, inputs and setting; stored as float32): they are put in the fit cache once instead of being fitted again. The single-seed results and the average are written by `extra`."""

from __future__ import annotations

import json

import numpy as np

from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import settings as S
from ew.improve.base import ImprovementBase, State
from ew.improve_v1 import core as C
from ew.improve_v1 import settings as S1


def seed_fit(train, valid, cols, seed: int):
    return PI.fit_scores(train, valid, cols, seed)


def install_v1_seeds(b):
    """Put the improve_v1 BASE_refit_seed1/2 fits in this contest's fit cache (only for the full BASE training set)."""
    for seed in (1, 2):
        key = PI.fit_key(b.tr, b.cols, seed, f"xgboost|{json.dumps(dict(PI.algos.resolve_params('classifier', 'xgboost', 'default')), sort_keys=True, default=str)}|")
        d = S.sub("fits", key)
        if (d / "fit.json").exists():
            continue
        src = S1.sub("variants", f"BASE_refit_seed{seed}")
        np.save(d / "raw.npy", np.load(src / "valid_raw.npy").astype(float))
        np.save(d / "oof.npy", np.load(src / "oof.npy").astype(float))
        fit_s = json.loads((src / "fit.json").read_text())["fit_seconds"]
        (d / "fit.json").write_text(json.dumps({"fit_seconds": fit_s, "rows": len(b.tr), "inputs": len(b.cols), "seed": seed, "algo": "xgboost", "source": f"improve_v1 BASE_refit_seed{seed} (float32)"}))


class Improvement(ImprovementBase):
    id = "I6"

    def wrap_classifier(self, st: State, fn):
        seeds = list(self.settings.get("seeds", [0, 1, 2, 3, 4]))
        b = st.base
        if len(st.tr) == len(b.tr):
            install_v1_seeds(b)

        def avg(train, valid, cols, seed):
            raws, oofs = [], []
            for s in seeds:
                raw, oof, fs = PI.fit_scores(train, valid, cols, s)
                st.fit_seconds += fs
                raws.append(raw)
                oofs.append(oof)
            st.notes["I6_seeds"] = seeds
            st.notes["I6_single"] = {"raw": raws, "oof": oofs}
            return np.mean(raws, axis=0), np.mean(oofs, axis=0)
        return avg

    def extra(self, st: State):
        import pandas as pd
        single = st.notes.pop("I6_single", None)
        if single is None:
            return
        rows = []
        for s, raw, oof in zip(st.notes["I6_seeds"], single["raw"], single["oof"]):
            cal = PI.MT.apply_cal(PI.MT.calibrate(oof, st.tr, S.CAL_WEEKS), raw)
            cal_tr = LS.cv_calibrated(st.tr, oof)
            shares = LS.allocate_shares(st.tr, cal_tr, PI.train_world_open(st.tr))
            wd = LS.base_world()
            main, fleet = wd.per_issue_vectors(cal, shares), wd.fleet_vectors(cal)
            ref = PI.base_ref()
            for lst, vec, rv in (("main (per-issue)", main, ref["lists"]), ("fleet", fleet, ref["fleet"])):
                sm, pd_ = LS.summary(vec), LS.paired(vec, rv)
                rows.append({"list": lst, "run": f"seed {s}", **{f"{k}_tickets": sm[f"{k}_tickets"] for k in LS.VEC}, **{f"{k}_vs_seed0": pd_[f"{k}_tickets_diff"] for k in LS.VEC}})
        sm = LS.summary(st.lists)
        rows.append({"list": "main (per-issue)", "run": "average of 5", **{f"{k}_tickets": sm[f"{k}_tickets"] for k in LS.VEC}})
        smf = LS.summary(st.fleet)
        rows.append({"list": "fleet", "run": "average of 5", **{f"{k}_tickets": smf[f"{k}_tickets"] for k in LS.VEC}})
        st.tables["i6_single_seeds_and_average"] = pd.DataFrame(rows)
