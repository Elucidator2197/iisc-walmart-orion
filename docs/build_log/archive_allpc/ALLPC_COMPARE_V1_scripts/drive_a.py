"""allpc_compare_v1 driver A: the reference (current choice, 5 seeds = the seed spread, C8 part 1), C1 inputs, C2 window, C3 gap, C4 label window, C5 healthy rows per case, C6 training weights.
Resumable: every setting x fold is saved when finished."""
import sys, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import kit as KT, runner as R, common2 as K

what = sys.argv[1:] or ["ref", "seeds", "c1", "c2", "c3", "c4", "c5", "c6"]
F = KT.frame("base")
A4 = KT.input_set(F, "A4")
if "ref" in what:
    R.evaluate("C00_ref", "A4_current", {}, A4, keep=True)
if "seeds" in what:
    for s in range(1, 5):
        R.evaluate("C00_ref", "A4_current", {}, A4, seed=s)
if "c1" in what:
    cands = [("A1", "A1", None), ("A2", "A2", None), ("A3", "A3", None), ("A3r", "A3r", None), ("A4_noPRES", "A4_noPRES", None), ("A4_noNEW", "A4_noNEW", None)] + [(f"A4 minus {s}", "A4", s) for s in KT.STAT_SUFFIX]
    for name, st, drop in cands:
        R.evaluate("C01_inputs", name, {}, KT.input_set(F, st, drop))
if "c3" in what:
    R.evaluate("C03_gap", "gap 3", {}, KT.input_set(KT.frame("gap3"), "A4"), frame_name="gap3")
    F = KT.frame("base")
if "c5" in what:
    F = KT.frame("base")
    for r in (5, 10, 40, 50):
        R.evaluate("C05_healthy", f"{r} per case", {}, KT.input_set(F, "A4"), ratio=r)
if "c6" in what:
    F = KT.frame("base")
    for name, p, w in (("frame weights", {}, "frame"), ("class-balanced weights", {}, "balanced"), ("positive weight x2", {"spw_mult": 2}, None), ("positive weight x5", {"spw_mult": 5}, None),
                       ("recency half-life 4 weeks", {}, "recency_4"), ("recency half-life 8 weeks", {}, "recency_8")):
        R.evaluate("C06_weights", name, p, KT.input_set(F, "A4"), wmode=w)
if "c2" in what:
    for fr, ext in (("span28", False), ("span14", False), ("span28x", True), ("span14x", True)):
        Fx = KT.frame(fr)
        R.evaluate("C02_window", f"{fr}", {}, KT.input_set(Fx, "A4"), frame_name=fr, extend=ext)
if "c4" in what:
    Fh = KT.frame("h14")
    R.evaluate("C04_label", "label window 14 days", {}, KT.input_set(Fh, "A4"), frame_name="h14")
K.log("driver A done: " + " ".join(what))
