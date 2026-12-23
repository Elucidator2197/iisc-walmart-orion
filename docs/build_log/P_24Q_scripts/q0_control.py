"""24-Q control: the kept one-fleet list on the saved weekly scores must reproduce 71/145/341/561 (validation) and 22/77/181/309 (test weeks 16-18); the 90-day rule 59/96/210/298 and 28/45/113/153.
Saved scores only; nothing fitted. Run: PYTHONPATH=src EW_MIXED_CONTEST=mixed_v2 nice -n 19 .venv/bin/python docs/build_log/P_24Q_scripts/q0_control.py"""
import os, sys, time, json, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.final_v1 import evaluate as EV, settings as S
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
OUT = ROOT / "reports/p_24q"
want = {"validation": {"direct": [71, 145, 341, 561], "rule_a": [59, 96, 210, 298]}, "test": {"direct": [22, 77, 181, 309], "rule_a": [28, 45, 113, 153]}}
Pv = EV.Period("q_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=lg)
Pt = EV.Period("q_test", "test_v2", S.TEST[:3], S.TEST[2] + pd.Timedelta(days=8), log=lg)
rows = []; ok = True
for nm, P in (("validation", Pv), ("test", Pt)):
    for w in ("direct", "rule_a"):
        got = [int(P.predicted(s, w).sum()) for s in EV.SHARES]
        passed = got == want[nm][w]; ok &= passed
        rows.append(dict(frame=nm, list=w, scorable=int(P.sc.sum()), hours_total=float(P.hrs[P.sc].sum()), got_0p1=got[0], got_0p25=got[1], got_1=got[2], got_5=got[3], want="/".join(map(str, want[nm][w])), passed=passed))
        lg(f"{nm} {w}: {got} want {want[nm][w]} -> {passed}")
pd.DataFrame(rows).to_csv(OUT / "control_lists.csv", index=False)
print(pd.DataFrame(rows).to_string()); print("ALL CONTROLS PASSED" if ok else "CONTROL FAILED")
