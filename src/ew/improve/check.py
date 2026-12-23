"""The switches-off check: with every improvement off the pipeline must give BASE's validation scores, lists and ranker output with a maximum difference of 0.

Reference (independent of the new code): the registered step-16 scores (raw, out-of-fold), the isotonic calibration of improve_v1 (W28-W31), the improve_v1 fleet list (measures.flagged_fraction) and per-issue list (the L3 code of
improve_v1.cheap on the validation context), and the saved step-21 learned-ranker scores. Compared: a full refit through the new pipeline with all switches off (cached fits are reused only if they came from that refit), the
calibration, both lists (every ticket-level vector at 0.25%, 1%, 5%), the top-3 / top-1 naming and the ranker refitted from its saved inputs.
"""

from __future__ import annotations

import json
import time
from typing import Dict

import numpy as np
import pandas as pd

from ew.compare_v1 import kg as K
from ew.frame_v3b import measures as MS
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import ranker as RK
from ew.improve import settings as S
from ew.improve_v1 import cheap as CH
from ew.improve_v1 import core as C


def reference_per_issue(b) -> Dict[str, np.ndarray]:
    """improve_v1's L3 code, as it ran: per-issue budgets from the training yield, caught ticket vectors at 0.25%, 1%, 5%."""
    ctx = b.ctx
    tw, sel = b.train_world(b.tr)
    sub = b.tr.iloc[sel].reset_index(drop=True)
    cal_tr = CH.cv_calibrated(sub, b.base_oof[sel])
    Y = CH.training_yield(sub, cal_tr, tw.open_m, np.arange(0, 5.0 + 1e-9, 0.025))
    grid = np.arange(0, 5.0 + 1e-9, 0.025)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    out = {}
    for total, name in ((0.25, "c025"), (1.0, "c1"), (5.0, "c5")):
        shares = CH.allocate(Y, grid, total)
        f_i = []
        for i in range(S.K):
            if shares[i] <= 0:
                f_i.append(np.zeros(len(ctx.rows)))
                continue
            key = np.where(ctx.open_m[:, i] | np.isnan(b.base_cal[:, i]), -np.inf, b.base_cal[:, i])
            f_i.append(MS.flagged_fraction(ctx, key, shares[i]))
        F = np.column_stack(f_i)
        caught = np.zeros(len(ctx.t))
        for i in range(S.K):
            caught = np.maximum(caught, np.where(ctx.has_row, ctx.flags[:, i] * F[r, i], 0.0))
        out[name] = caught
    return out


def run(log=S.log) -> Dict:
    od = S.report_dir()
    p = od / "check_switches_off.json"
    if p.exists():
        return json.loads(p.read_text())
    t0 = time.time()
    b = C.base()
    log("switches-off check: a full refit through the new pipeline with every improvement off (about 5 min, 0.1 GB of disk) and the ranker refit for 2 targets")
    st = PI.run_state([], log)
    rows = []

    def put(name, a, ref):
        a, ref = np.asarray(a, float), np.asarray(ref, float)
        m = float(np.nanmax(np.abs(a - ref))) if a.size else 0.0
        same_nan = bool(np.array_equal(np.isnan(a), np.isnan(ref)))
        rows.append({"output": name, "max_abs_difference": m, "same_missing_pattern": same_nan, "values": int(a.size)})

    put("validation raw chances (8 issues)", st.raw, b.base_raw)
    put("out-of-fold training chances", st.oof, b.base_oof)
    put("validation calibrated chances", st.cal, b.base_cal)
    vec_fleet = C.vectors(b.base_cal)
    for k in LS.VEC:
        put(f"fleet list, ticket vector {k}", st.fleet[k], vec_fleet[k])
    ref_pi = reference_per_issue(b)
    for k in ("c025", "c1", "c5"):
        put(f"per-issue list, ticket vector {k}", st.lists[k], ref_pi[k])
    put("per-issue list, h3 and h1 (same as the fleet naming)", np.concatenate([st.lists["h3"], st.lists["h1"]]), np.concatenate([vec_fleet["h3"], vec_fleet["h1"]]))
    P = K.Prep(lambda m: None)
    for kind in K.KINDS:
        a, ref = RK.refit(P, kind), RK.stored(P, kind)
        put(f"ranker scores {kind} (learned ranker with PageRank, validation queries)", a, ref)
    df = pd.DataFrame(rows)
    df.to_csv(od / "check_switches_off.csv", index=False)
    ok = bool((df["max_abs_difference"] == 0).all() and df["same_missing_pattern"].all())
    # headline numbers of BASE's two lists
    ms = LS.summary(st.lists)
    res = {"all_zero": ok, "max_difference": float(df["max_abs_difference"].max()), "rows": rows, "main_list_tickets": {k: ms[f"{k}_tickets"] for k in LS.VEC}, "seconds": time.time() - t0}
    p.write_text(json.dumps(res, indent=1, default=float))
    log(f"switches-off check: {'PASSED' if ok else 'FAILED'}; maximum difference {res['max_difference']:.3g} over {len(rows)} outputs; {res['seconds']:.0f} s")
    return res
