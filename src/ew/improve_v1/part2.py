"""Part 2 of step 22: does more training data help? Learning curve (variants.curve), input windows of 14, 28 and 43 days on the SAME weeks, more training weeks with a shorter window, and the simulated final refit.

  coverage      the first reading day of every reading table and the first Saturday with a full window of 43, 28 and 14 days (so how many more training weeks a shorter window allows)
  windows       BASE with the reading summaries over 28 and 14 days (same rows, same weeks; PROFILE, HISTORY and the presence flags unchanged; change counts over the same window)
  extra_weeks   BASE with the best shorter window (chosen by cv top-3 on the training weeks) fitted on the extra training weeks that window allows (validation rows as in `windows`)
  refit         train W22-W33 against train W22-W31, both scored on W34-W36 only (calibration on the last four training weeks of each)
"""

from __future__ import annotations

import json
import time
from typing import Dict, List

import duckdb
import numpy as np
import pandas as pd

from ew import algos
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.direct_daily import features as DF
from ew.frame_v3b import features as FE
from ew.frame_v3b import settings as FS
from ew.improve_v1 import core as C
from ew.improve_v1 import frames as FR
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S

ID = ["pc_key", "ref_day", "wk", "week", "block", "days", "label"] + [f"t{i}" for i in range(S.K)] + ["any_excluded", "weight", "part", "label_end"]


def coverage(log=S.log) -> pd.DataFrame:
    od = S.report_dir()
    p = od / "part2_window_coverage.csv"
    if p.exists():
        return pd.read_csv(p)
    # the weekly rule of the frame: every source column has a value in every week W16-W36, so the first full window starts on the Monday of W16
    w16 = FS.ref_day(16) - pd.Timedelta(days=5)
    out = []
    for span in (43, 28, 14):
        first = w16 + pd.Timedelta(days=span)
        sat = first + pd.Timedelta(days=(5 - first.weekday()) % 7)
        wk = int(sat.isocalendar().week)
        out.append({"input_window_days": span, "first_reading_day_all_tables": str(w16.date()), "first_saturday_with_a_full_window": str(sat.date()), "week": f"W{wk}", "training_weeks_before_W22": 22 - wk,
                    "training_weeks_W22_W31": 10, "training_weeks_with_this_window": 31 - wk + 1})
    d = pd.DataFrame(out)
    d.to_csv(p, index=False)
    return d


def rows_ids() -> pd.DataFrame:
    b = C.base()
    return pd.concat([b.tr[ID], b.va[ID]], ignore_index=True)


def window_frame(span: int, log=S.log):
    b = C.base()
    ids = rows_ids()
    X = FR.build_inputs(f"same_rows_span{span}", ids, span, log)
    full = pd.concat([ids.reset_index(drop=True), X.reset_index(drop=True)], axis=1)
    return full[full["wk"] <= 31].reset_index(drop=True), full[full["wk"] >= 32].reset_index(drop=True)


def windows(log=S.log) -> None:
    b = C.base()
    for span in (28, 14):
        if (C.vdir(f"window{span}_same_weeks") / "result.json").exists():
            continue
        tr, va = window_frame(span, log)
        C.fit_variant(f"window{span}_same_weeks", train=tr, valid=va, cols=b.cols, description=f"reading summaries over {span} days instead of 43, same rows and weeks", variant={"input_window_days": span}, log=log)


def best_window() -> int:
    r = {s: json.loads((C.vdir(f"window{s}_same_weeks") / "result.json").read_text())["cv_top3_tickets"] for s in (28, 14)}
    r[43] = C.base_result()["cv_top3_tickets"]
    S.log(f"cv top-3 on the training weeks by window: {r}")
    # the shorter window that allows more weeks and has the best cv top-3 of the two shorter ones
    return 28 if r[28] >= r[14] else 14


def extra_weeks(log=S.log) -> None:
    b = C.base()
    cov = coverage()
    for span in (28, 14):
        name = f"window{span}_extra_weeks"
        if (C.vdir(name) / "result.json").exists():
            continue
        fw = int(cov.loc[cov["input_window_days"] == span, "week"].iloc[0][1:])
        rows = FR.build_rows(f"rows_span{span}_w{fw}", span, fw, 31, 20, 7, log)
        X = FR.build_inputs(f"inputs_span{span}_w{fw}", rows, span, log)
        tr = pd.concat([rows[ID].reset_index(drop=True), X.reset_index(drop=True)], axis=1)
        _, va = window_frame(span, log)
        C.fit_variant(name, train=tr, valid=va, cols=b.cols, folds=b.folds, description=f"reading summaries over {span} days, trained on W{fw}-W31 ({int(tr['wk'].nunique())} weeks)",
                      variant={"input_window_days": span, "first_training_week": fw}, log=log)


def refit(log=S.log) -> None:
    """Final-refit simulation: W22-W33 against W22-W31, scored on W34-W36 only."""
    b = C.base()
    name = "refit_W22_W33"
    d = C.vdir(name)
    if (d / "result.json").exists():
        return
    mask = (b.ctx.t["wk"].to_numpy(int) >= 34)
    tr2 = pd.concat([b.tr, b.va[b.va["wk"].isin([32, 33])]], ignore_index=True)
    folds = {f"f{k}": [22 + 2 * k, 23 + 2 * k] for k in range(6)}
    params = algos.resolve_params("classifier", "xgboost", "default")
    t0 = time.time()
    sc = PL.run_classifier(tr2, b.va, b.cols, "xgboost", params, S.SEED, folds, False, lambda m: None)
    cal = C.apply_calibration("isotonic", sc.oof, tr2, sc.raw, [30, 31, 32, 33])
    np.save(d / "valid_cal.npy", cal.astype(np.float32))
    np.save(d / "valid_raw.npy", sc.raw.astype(np.float32))
    vec = C.vectors(cal)
    bv = C.base_vectors()
    res = {"name": name, "description": "train W22-W33, calibration on W30-W33, scored on W34-W36", "fit_seconds": time.time() - t0, **C.summary(vec, mask), **{f"vs_base_{k}": v for k, v in C.paired(vec, bv, mask).items()}}
    base_m = C.summary(bv, mask)
    res.update({f"base_{k}": v for k, v in base_m.items()})
    (d / "result.json").write_text(json.dumps(res, indent=1, default=float))
    reg.register(f"improve_v1_{name}", {"parts": {"classifier": "xgboost"}, "variant": {"training_weeks": "W22-W33", "scored": "W34-W36"}},
                 {"scorable_tickets": res["scorable_tickets"], "top3_tickets": res["h3_tickets"], "top3_hours": res["h3_hours"], "top1_tickets": res["h1_tickets"], "top1_hours": res["h1_hours"], "alerts_1pct_tickets": res["c1_tickets"],
                  "alerts_5pct_tickets": res["c5_tickets"], "fit_seconds": res["fit_seconds"], "n_inputs": len(b.cols), "n_train_rows": len(tr2)}, {"params": params})
    log(f"refit simulation: W34-W36 top-3 {res['h3_tickets']:.0f} (BASE {base_m['h3_tickets']:.0f}), 1% {res['c1_tickets']:.0f} ({base_m['c1_tickets']:.0f}), 5% {res['c5_tickets']:.0f} ({base_m['c5_tickets']:.0f})")


def run(names: List[str], log=S.log) -> None:
    for n in names:
        S.check_disk(n)
        t0 = time.time()
        {"coverage": coverage, "windows": windows, "extra_weeks": extra_weeks, "refit": refit}[n](log)
        log(f"part 2 {n} done in {(time.time() - t0) / 60:.1f} min; free disk {S.free_gb():.1f} GB")
