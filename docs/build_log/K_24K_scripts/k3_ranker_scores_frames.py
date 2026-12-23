"""24-K item 8, step A: the saved alert-time ranker (LTRH, no refit) and B1/B2/B3/PRH scores for the scorable tickets of both frames (validation 1,346; test 747), given the ticket's first issue, as FINAL_V1 block 2
(validation with the stored family scores as 21-L; test without family links). Saves the score matrices (the ranker input of the triage stack), the labels of the frame tickets, and the P tickets opened from 7 Sep (history inputs).
Check: hits of B3 and LTRH equal the saved per-ticket flags. Test weeks are opened here (allowed).
Run: PYTHONPATH=src nice -n 10 .venv/bin/python docs/build_log/K_24K_scripts/k3_ranker_scores_frames.py"""
import os, sys, time, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"; os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
from ew.compare_v1 import kg as K
from ew.final_v1 import block2 as B2, kgx
from ew.kg_v2 import evaluate as E2
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
WK = ROOT / "reports/k_24k/_work"; MOD = ROOT / "models/k_24k"
meta, boosters = B2.load_models()
W = kgx.world(now_families=True, log=lg)
labs = []
for fr, fname, fam in (("validation", "v2_validation", True), ("test", "v2_test_primary", False)):
    if not fam:
        B2.reset_now_families(W, False)
    tt = pd.read_parquet(ROOT / f"results/final_v1/kg/{fname}_tickets.parquet")
    t = W.table; row_of = pd.Series(np.arange(len(t)), index=t["tk"].to_numpy())
    kgx.add_pcs(W, list(t["pc"].to_numpy()[row_of.reindex(tt["tk"].to_numpy()).to_numpy().astype(int)]))      # the PCs of ALL tickets of the period join the world, as in block 2 (the graph depends on the PC node set)
    tt = tt[tt["scor"]].reset_index(drop=True)
    r = row_of.reindex(tt["tk"].to_numpy()).to_numpy().astype(int)
    pc = t["pc"].to_numpy()[r]; sat = pd.to_datetime(tt["s"]).astype("datetime64[ns]"); first = tt["first"].to_numpy().astype(int)
    lab = B2.labels_of(W, tt["tk"].to_numpy()); kgx.add_pcs(W, list(pc))
    Q = pd.DataFrame({"pc": pc, "issue": first, "day": sat}); Qg = Q.drop_duplicates().reset_index(drop=True)
    qg = Q.merge(Qg.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
    lg(f"{fr}: {len(tt)} scorable tickets, {len(Qg)} distinct queries")
    SG = kgx.score(W, Qg, meta, boosters, lg)
    save = {}
    for kind in K.KINDS:
        for m in ("B1", "B2", "B3", "PRH", "LTRH"):
            save[f"{kind}_{m}"] = SG[kind][m][qg].astype(np.float32)
        true = lab[kind]["true"]
        for m in ("B3", "LTRH"):
            h = E2.hit_arrays(SG[kind][m][qg], true)
            d3 = int((h["h3"] != tt[f"h3_{kind}_{m}"].to_numpy()).sum()); d1 = int((h["h1"] != tt[f"h1_{kind}_{m}"].to_numpy()).sum())
            lg(f"  {fr} {kind} {m}: tickets whose top-3 hit differs from the saved flag: {d3}, first-choice hit: {d1} (of {len(tt)})")
            if m == "B3":
                assert d3 == 0 and d1 == 0, (fr, kind, m)
        save[f"{kind}_true"] = true
    np.savez_compressed(MOD / f"ranker_scores_{fr}.npz", tk=tt["tk"].to_numpy().astype(str), pc=pc.astype(str), first=first, **save)
    labs.append(pd.DataFrame({"frame": fr, "tk": tt["tk"].to_numpy(), "team_true": lab["team"]["true"], "team_known": lab["team"]["known"], "fix_true": lab["fixtype"]["true"], "fix_known": lab["fixtype"]["known"],
                              "fix_note_only": pd.Series(lab["fixtype"]["label"]).isin(kgx.NOTE_ONLY).to_numpy()}))
    lg(f"{fr}: hits of B3 and LTRH equal the saved flags; matrices saved")
    if fr == "validation":
        classes = {k: np.array(W.target[k].classes, dtype=str) for k in K.KINDS}
        np.savez(MOD / "classes.npz", team=classes["team"], fixtype=classes["fixtype"])
pd.concat(labs).to_parquet(WK / "frame_labels.parquet", index=False)
t = W.table; new = t.iloc[105240:]; new = new[(new["opened"] >= "2026-09-07") & (new["opened"] < "2026-10-04")]
keep = ["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(8)] + ["assignment_group_raw"]
new[[c for c in keep if c in new.columns]].to_parquet(WK / "new_rows.parquet", index=False)
lg(f"new rows saved: {len(new):,}; done")
