"""The I8-off check of step 22c: with I8 present in configs/improvements.yaml but off, the Windows pipeline output must equal BASE exactly (maximum difference 0).
Same reference and same comparisons as ew.improve.check (the registered step-16 scores, the improve_v1 calibration and lists, the saved step-21 ranker scores); the run goes through ew.improve.pipeline with the switches
as they are in the file, so an I8 that was imported or that changed a stage would show here. Written to reports/mac_v1/ (the improve_v2 report is not touched)."""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from ew.compare_v1 import kg as K
from ew.improve import check as CK
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import ranker as RK
from ew.improve import switches as SW
from ew.improve.i8_mac import settings as S
from ew.improve_v1 import core as C


def run(log=S.log, name: str = "check_i8_off", od=None):
    od = od or S.report_dir()
    p = od / f"{name}.json"
    if p.exists():
        return json.loads(p.read_text())
    t0 = time.time()
    ids = SW.enabled_ids({"I1": False, "I7": False})          # I1 and I7 are stages / reports kept on in the delivered file; BASE here = everything off except I8 as the file has it
    assert "I8" not in ids, "I8 must be off in configs/improvements.yaml for this check"
    assert ids == [], ids
    b = C.base()
    log("I8-off check: configs/improvements.yaml has I8 (enabled: false); a full run of the Windows pipeline through the switches, compared with BASE's independent reference")
    st = PI.run_state(ids, log)
    rows = []

    def put(nm, a, ref):
        a, ref = np.asarray(a, float), np.asarray(ref, float)
        m = float(np.nanmax(np.abs(a - ref))) if a.size else 0.0
        rows.append({"output": nm, "max_abs_difference": m, "same_missing_pattern": bool(np.array_equal(np.isnan(a), np.isnan(ref))), "values": int(a.size)})

    put("validation raw chances (8 issues)", st.raw, b.base_raw)
    put("out-of-fold training chances", st.oof, b.base_oof)
    put("validation calibrated chances", st.cal, b.base_cal)
    vf = C.vectors(b.base_cal)
    for k in LS.VEC:
        put(f"fleet list, ticket vector {k}", st.fleet[k], vf[k])
    ref = CK.reference_per_issue(b)
    for k in ("c025", "c1", "c5"):
        put(f"per-issue list, ticket vector {k}", st.lists[k], ref[k])
    put("per-issue list, h3 and h1", np.concatenate([st.lists["h3"], st.lists["h1"]]), np.concatenate([vf["h3"], vf["h1"]]))
    P = K.Prep(lambda m: None)
    for kind in K.KINDS:
        put(f"ranker scores {kind}", RK.refit(P, kind), RK.stored(P, kind))
    df = pd.DataFrame(rows)
    df.to_csv(od / f"{name}.csv", index=False)
    ok = bool((df["max_abs_difference"] == 0).all() and df["same_missing_pattern"].all())
    ms = LS.summary(st.lists)
    res = {"all_zero": ok, "max_difference": float(df["max_abs_difference"].max()), "rows": rows, "main_list_tickets": {k: ms[f"{k}_tickets"] for k in LS.VEC}, "seconds": time.time() - t0}
    p.write_text(json.dumps(res, indent=1, default=float))
    log(f"I8-off check: {'PASSED' if ok else 'FAILED'}; maximum difference {res['max_difference']:.3g} over {len(rows)} outputs; {res['seconds']:.0f} s")
    return res
