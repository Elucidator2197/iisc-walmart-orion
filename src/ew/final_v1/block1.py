"""python -m ew.final_v1 block1 validation|test|test_w38_w41   (superseded run, old caps)
   python -m ew.final_v1 block1 v2_validation|v2_test|v2_oct3|v2_oct10   (corrected run)"""
import pandas as pd

from ew.final_v1 import evaluate as EV
from ew.final_v1 import settings as S
from ew.final_v1 import tables as TB


def run(which: str):
    if which.startswith("v2"):
        from ew.final_v1 import lift
        lift.apply(S.TEST)
    if which == "validation":
        Pd = EV.Period("validation", "validation", S.VALIDATION, pd.Timestamp("2026-09-12"))          # the RECONCILE_V1 cut (12 Sep is the first test day)
    elif which == "test":
        Pd = EV.Period("test", "test", S.TEST, S.TEST[-1] + pd.Timedelta(days=8))
    elif which == "test_w38_w41":
        Pd = EV.Period("test_w38_w41", "test", S.TEST[1:], S.TEST[-1] + pd.Timedelta(days=8))
    elif which == "v2_validation":                       # corrected run (read caps lifted): scores/validation_v2
        Pd = EV.Period("v2_validation", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"))
    elif which == "v2_test":                             # primary test of the declaration: 12, 19, 26 Sep (tickets opened before 4 Oct)
        Pd = EV.Period("v2_test_primary", "test_v2", S.TEST[:3], S.TEST[2] + pd.Timedelta(days=8))
    elif which in ("v2_cut5", "v2_cut12"):               # validation with hygiene and battery cut 5 / 12 days early (cost of the gap alone)
        Pd = EV.Period(which, "validation_" + which[3:], S.VALIDATION, pd.Timestamp("2026-09-12"))
    elif which == "v2_overlap":                          # overlap check of the declaration: 19 and 26 Sep alone (weeks 17-18)
        Pd = EV.Period("v2_test_overlap", "test_v2", S.TEST[1:3], S.TEST[2] + pd.Timedelta(days=8))
    elif which in ("v2_oct3", "v2_oct10"):               # stale-data check (hygiene and battery end 27 Sep): reported separately, never in a headline
        k = 3 if which == "v2_oct3" else 4
        Pd = EV.Period(f"v2_stale_{S.TEST[k].strftime('%d%b').lower()}", "test_v2", S.TEST[k:k + 1], S.TEST[k] + pd.Timedelta(days=8))
    else:
        raise ValueError(which)
    return TB.run(Pd)
