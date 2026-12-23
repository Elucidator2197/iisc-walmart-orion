"""allpc_compare_v1 driver H: C4 with the last training week purged. With a 14-day label the training rows of the last training week carry labels from tickets opened in the first check week; this run trains on one week less (labels end before the check weeks) and calibrates on the last 4 of the remaining weeks."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import kit as KT, runner as R, common2 as K
F = KT.frame("h14")
R.evaluate("C04_label", "label window 14 days, last training week purged", {}, KT.input_set(F, "A4"), frame_name="h14", extra={"purge": 1}, purge=1)
K.log("driver H done")
