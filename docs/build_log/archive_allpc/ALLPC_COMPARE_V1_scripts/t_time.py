import sys, time
sys.path.insert(0, "docs/build_log/ALLPC_COMPARE_V1_scripts")
import kit as KT, runner as R
F = KT.frame("base")
ci = KT.input_set(F, "A4")
t = time.time()
r = R.evaluate("T00_timing", "A4_xgb_default", {}, ci, folds=("fold3",), keep=True)
print(r["fold3"], time.time() - t)
