"""What step 19 reads from mixed_v1 (results/mixed_v1/for_step19/): the validation scores of F1, F2, F3 (frame rows: raw and calibrated, labels, weights), their out-of-fold scores and isotonic functions, the two
most unusual families ("why") of every validation row, and (written by report_fleet) the alerts of the Saturday list and the triggers with their "why". The whole-fleet Saturday scores are
results/mixed_v1/saturday/scores_<experiment>.parquet; the family scores of every PC-day are results/mixed_v1/scores/family_scores.npy."""

from __future__ import annotations

import shutil

import numpy as np
import pandas as pd

from ew.direct import registry as RG
from ew.frame_v3b import rows as RW
from ew.mixed import features as FT
from ew.mixed import settings as S
from ew.mixed import triggers as TG
from ew.mixed.report import MIXED, latest_run


def run(log=S.log) -> None:
    d = S.sub("for_step19")
    store = FT.Store()
    for k, e in MIXED.items():
        r = latest_run(e)
        src = RG.runs_root() / r["run_id"]
        shutil.copy2(src / "scores_validation.parquet", d / f"validation_scores_{k}.parquet")
        shutil.copy2(src / "scores_oof.parquet", d / f"oof_scores_{k}.parquet")
        shutil.copy2(src / "isotonic.json", d / f"isotonic_{k}.json")
    rows = RW.load_rows(1, "validation").reset_index(drop=True)
    X = store.lookup(rows["pc_key"], rows["ref_day"]).astype(np.float64)
    Ftr = store.day_slice(0, S.VAL_AD0 - 1)
    q = TG.percentile_table(Ftr)
    pct = np.full(X.shape, -1.0)
    for f in range(X.shape[1]):
        ok = ~np.isnan(X[:, f])
        pct[ok, f] = np.searchsorted(q[f], X[ok, f]) / q.shape[1]
    top = np.argsort(-pct, axis=1, kind="stable")[:, :2]
    fam = np.array(store.families)
    out = pd.DataFrame({"pc_key": rows["pc_key"], "ref_day": rows["ref_day"], "why_1": fam[top[:, 0]], "why_2": fam[top[:, 1]], **{f"pct_{k}": pct[:, i].astype(np.float32) for i, k in enumerate(store.families)}})
    out.to_parquet(d / "why_validation_rows.parquet", index=False, compression="zstd")
    np.save(d / "family_percentile_table.npy", q)
    (d / "README.txt").write_text(__doc__ + "\n", encoding="utf-8")
    log(f"step 19 files written to {d}")


if __name__ == "__main__":
    run()
