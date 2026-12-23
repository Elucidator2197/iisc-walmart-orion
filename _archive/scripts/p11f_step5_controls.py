#!/usr/bin/env python3
"""Prompt 11f step 5 (controls): is fold 1's drop under the purge the leak, or only one training week fewer?

C_purge leaves the W34 Saturday rows (label window 22 Aug - 4 Sep, reaching into W36) out of fold 1's training and
fold 1 falls from 0.7789 to 0.7129. Control: leave out W33 instead (label window 15-28 Aug, ends before W36) - the
same amount of data, no leak. Also W32, and W33 + W34 together. Same R0 frame, model and validation rows.
Seeds: the leak (C_purge vs R0) and the corrected frame (R1 vs R0) are rerun with Random Forest seeds 1 and 2.
Writes runs/2026-10-24_11f/variants/*.json, step5_controls.json, results rows.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402
import p11f_step5_tests as T  # noqa: E402

STUDY = "11f step 5"


def main():
    tm = P.Timer("11f step 5 controls")
    f0, x0, _ = P.build({}, "R0")
    ref = (f0, x0)
    base = P.run_variant("R0", f0, x0, ref=ref, study=STUDY)
    res = {}
    for name, drop in (("K_drop_W33_fold1", ["2026-W33"]), ("K_drop_W32_fold1", ["2026-W32"]),
                       ("K_drop_W33_W34_fold1", ["2026-W33", "2026-W34"])):
        r = P.run_variant(name, f0, x0, ref=ref, study=STUDY,
                          train_filter=lambda f, v, drop=drop: ~((v == "2026-W36") & f["week"].isin(drop).to_numpy()))
        r["what"] = f"control: {' + '.join(drop)} rows left out of fold 1's training (R0)"
        res[name] = P.compare(r, base, name, STUDY, r["what"], name)
    f1, x1, _ = P.build(T.frames()["R1"][0], "R1")
    fp, xp, _ = P.build({"sat_purge": True}, "C_purge")
    for sd in (1, 2):
        P.SEED = sd
        b = P.run_variant(f"R0_seed{sd}", f0, x0, ref=ref, study=STUDY)
        for name, (f, x) in (("C_purge", (fp, xp)), ("R1", (f1, x1))):
            r = P.run_variant(f"{name}_seed{sd}", f, x, ref=ref, study=STUDY)
            r["what"] = f"{name} with Random Forest seed {sd}"
            res[f"{name} seed {sd}"] = P.compare(r, b, f"{name}_seed{sd}", STUDY, r["what"], f"{name} seed {sd}")
    P.SEED = 42
    P.save("step5_controls", res)
    tm.done()


if __name__ == "__main__":
    main()
