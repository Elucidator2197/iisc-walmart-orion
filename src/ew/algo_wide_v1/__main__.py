"""python -m ew.algo_wide_v1 <command> [...]    (one heavy process at a time; every command is resumable)

  p1 [family ...]      part 1: direct classifiers (successive halving, N = 60 per family)
  p2 [family ...]      part 2: fusion classifiers (mixed F3)
  smoke                a 3-setting dry run of XGBoost (part name 'smoke', deleted afterwards)
No command reads a test week (W37-W41) or a live week (W42-W43).
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    from ew.algo_wide_v1 import settings as S
    if cmd == "smoke":
        import os
        os.environ["AW_SMOKE"] = "1"
        S.SMOKE = True
        from ew.algo_wide_v1 import engine
        engine.halving("smoke", "direct", "XGB")
    elif cmd in ("p1finish", "p2finish"):
        from ew.algo_wide_v1 import seeds, measure
        part, arch = ("p1", "direct") if cmd == "p1finish" else ("p2", "mixed")
        ref = measure.base_vectors() if arch == "direct" else seeds.mixed_ref()
        seeds.finish_part(part, arch, ref)
        df = seeds.decision(part, arch, ref)
        if part == "p2":
            from ew.algo_wide_v1 import p2
            p2.run_sets()
        S.log(f"{part}: decision written")
    elif cmd == "bench":
        import time
        from ew.algo_wide_v1 import engine, grids
        E = engine.engine("direct")
        res = {}
        for w in (4, 8, 11):
            S.WORKERS = w
            engine.S.WORKERS = w
            t0 = time.time()
            E.run_tasks("bench", "XGB", [("cur", grids.CURRENT_XGB)], ["f0", "f1", "f2"], seed=100 + w)
            res[w] = time.time() - t0
            S.log(f"bench: {w} workers, 24 fits in {res[w]:.0f} s")
        best = min(res, key=res.get)
        (S.root() / "workers.txt").write_text(str(best))
        S.log(f"bench: use {best} workers")
    elif cmd == "p4":
        from ew.algo_wide_v1 import p4
        p4.run()
    elif cmd == "p8":
        from ew.algo_wide_v1 import p8
        p8.run()
    elif cmd == "p7":
        from ew.algo_wide_v1 import p7
        p7.run()
    elif cmd == "p56":
        from ew.algo_wide_v1 import p56
        p56.run_p5()
        p56.run_p6()
    elif cmd == "p3":
        from ew.algo_wide_v1 import p3
        p3.run()
    elif cmd in ("p1", "p2"):
        from ew.algo_wide_v1 import engine, grids
        arch = "direct" if cmd == "p1" else "mixed"
        fams = argv[1:] or (["XGB", "LGBM", "RF", "MLP"] if cmd == "p2" else grids.ORDER)
        for fam in fams:
            if cmd == "p2":                                   # 21-W-REDUCE: 8 random settings (seed 42) plus the current one, XGBoost / LightGBM / random forest / MLP
                engine.halving(cmd, arch, fam, n=8, seed=42)
            else:
                engine.halving(cmd, arch, fam)
        if not argv[1:]:
            from ew.algo_wide_v1 import seeds, measure
            ref = measure.base_vectors() if arch == "direct" else seeds.mixed_ref()
            seeds.finish_part(cmd, arch, ref)
            df = seeds.decision(cmd, arch, ref)
            if cmd == "p2":
                from ew.algo_wide_v1 import p2
                p2.run_sets()
            S.log(f"{cmd}: decision table written; replaces current: {df[df.get('replaces_current', False) == True]['name'].tolist() if 'replaces_current' in df else []}")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
