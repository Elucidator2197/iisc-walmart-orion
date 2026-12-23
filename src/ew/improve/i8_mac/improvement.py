"""I8 as a plug-in of the improve_v2 pipeline (configs/improvements.yaml, entry I8; off unless enabled or switched on: `python -m ew.run --experiment improve_v2_base --improve I8=on`). Two modes:

mode all_pcs (step 22d, allpc_v1): ONE model per issue and ONE weekly list for all PCs (variant P1 = Windows + Macs, P2 = + virtual machines). `score` gives the Windows rows the chances of the pooled model, `calibrate`
calibrates on all the arm's PCs together (isotonic, W28-W31) and keeps the Windows rows, `build_lists` takes the ticket vectors of the all-PC list (per-issue budgets as a share of all eligible PCs); the Windows pipeline then measures
the Windows tickets inside that list, and the all-PC totals and the breakdown by PC type go to `st.notes['I8']` and `st.tables`. The pooled fits are cached in results/allpc_v1 (`python -m ew.improve.i8_mac allpc all`).
mode mac_combined (step 22c, mac_v1): the combined list with a Mac model (arm: auto = chosen on the training weeks).
With I8 off this module is not imported, so every Windows output is BASE's (`python -m ew.improve.i8_mac check`)."""

from __future__ import annotations

import json
from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.improve.base import ImprovementBase, State
from ew.improve.i8_mac import settings as S


class Improvement(ImprovementBase):
    id = "I8"

    # ---------------------------------------------------------------- mode all_pcs
    def _arm(self) -> str:
        return self.settings.get("variant", "P1")

    def _all(self):
        from ew.improve.i8_mac import allpc_run as AR
        return AR

    def score(self, st: State) -> None:
        if self.settings.get("mode") != "all_pcs":
            return
        AR = self._all()
        W = AR.world(self._arm())
        raw, oof = AR.get_scores(self._arm(), 0)
        st.raw, st.oof = raw[:len(st.va)], oof[:len(st.tr)]
        st._i8 = {"raw_all": raw, "oof_all": oof, "world": W}

    def calibrate(self, st: State) -> None:
        if self.settings.get("mode") != "all_pcs":
            return
        from ew.compare_v1 import maint as MT
        i = st._i8
        W = i["world"]
        cal = MT.apply_cal(MT.calibrate(i["oof_all"], W.rows_t, S.CAL_WEEKS), i["raw_all"])
        st.cal = cal[:len(st.va)]
        st.cal_note = {"calibration": "isotonic on W28-W31 of all the arm's PCs together"}

    def build_lists(self, st: State) -> None:
        if self.settings.get("mode") == "all_pcs":
            arm = self._arm()
            d = self._all().A.sub("runs", f"{arm}_s0")
            z = np.load(d / "vectors.npz")
            st.lists = {k[5:]: z[k] for k in z.files if k.startswith("main_")}
            st.fleet = {k[6:]: z[k] for k in z.files if k.startswith("fleet_")}
            res = json.loads((d / "result.json").read_text())
            m = res["all_main"]
            st.notes["I8"] = {"mode": "all_pcs", "variant": arm, "all_pc_scorable_tickets": m["scorable_tickets"], **{f"all_pc_{k}_tickets": m[f"{k}_tickets"] for k in ("h3", "h1", "c025", "c1", "c5")}}
            rows = []
            for lab in ("main", "eq"):
                for p in ("all", "windows", "mac", "vm"):
                    x = res.get(f"{p}_{lab}")
                    if x:
                        rows.append({"list": lab, "pc_type": p, **{k: x[k] for k in x if k.endswith(("_tickets", "_hours")) and not k.endswith(("_lo", "_hi"))}})
            st.tables["i8_all_pc_list"] = pd.DataFrame(rows)
            return
        from ew.improve.i8_mac import combined as CB
        res = CB.run()
        label = f"chosen_{res['chosen_arm']}" if self.settings.get("arm", "auto") == "auto" else self.settings["arm"]
        if self.settings.get("pooled"):
            label = "pooled"
        z = np.load(S.sub("combined") / f"vectors_{label}.npz")
        win = {k[4:]: z[k] for k in z.files if k.startswith("win_")}
        st.lists = {**st.lists, **{k: win[k] for k in ("c025", "c1", "c5")}}
        r = res[label]
        st.notes["I8"] = {"mode": "mac_combined", "mac_method": r["mac_method"], "combined_label": label,
                          **{f"{k}_whole_fleet_tickets": r[f"{k}_tickets"]["whole_fleet"] for k in ("c025", "c1", "c5")},
                          **{f"{k}_windows_only_tickets": r[f"{k}_tickets"]["windows_only_base"] for k in ("c025", "c1", "c5")}}
