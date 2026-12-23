"""24-J item 1, step A: the saved alert-time ranker (LTRH; no refit) and B1/B2/B3/PRH scores for the 1,001 test-week tickets (weeks 16-18 = Saturdays 12, 19, 26 Sep), given the ticket's first issue, exactly as FINAL_V1 block 2
(v2_test, no family links after 6 Sep). Also saves the new ticket rows (P tickets opened from 7 Sep, up to 3 Oct) and the labels of the test tickets. Check: the hits of the scores equal the saved per-ticket flags of
results/final_v1/kg/v2_test_primary_tickets.parquet. Test weeks are opened here (allowed for this step).
Run: PYTHONPATH=src nice -n 10 .venv/bin/python docs/build_log/J_24J_scripts/j1a_ranker_test.py   (OMP_NUM_THREADS left to block2's default of 1)"""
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
OUT = ROOT / "reports/j_24j/_work"; MOD = ROOT / "models/j_24j"
meta, boosters = B2.load_models()
W = kgx.world(now_families=True, log=lg)
B2.reset_now_families(W, False)
tt = pd.read_parquet(ROOT / "results/final_v1/kg/v2_test_primary_tickets.parquet")
t = W.table
row_of = pd.Series(np.arange(len(t)), index=t["tk"].to_numpy())
r = row_of.reindex(tt["tk"].to_numpy()).to_numpy().astype(int)
pc = t["pc"].to_numpy()[r]
sat = pd.to_datetime(tt["s"]).astype("datetime64[ns]")
first = tt["first"].to_numpy().astype(int)
lab = B2.labels_of(W, tt["tk"].to_numpy())
kgx.add_pcs(W, list(pc))
Q = pd.DataFrame({"pc": pc, "issue": first, "day": sat})
Qg = Q.drop_duplicates().reset_index(drop=True)
qg = Q.merge(Qg.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
lg(f"{len(tt)} test tickets, {len(Qg)} distinct queries")
SG = kgx.score(W, Qg, meta, boosters, lg)
save = {}
for kind in K.KINDS:
    for m in ("B1", "B2", "B3", "PRH", "LTRH"):
        save[f"{kind}_{m}"] = SG[kind][m][qg].astype(np.float32)
    true = lab[kind]["true"]
    for m in ("B3", "LTRH"):
        h = E2.hit_arrays(SG[kind][m][qg], true)
        assert (h["h3"] == tt[f"h3_{kind}_{m}"].to_numpy()).all() and (h["h1"] == tt[f"h1_{kind}_{m}"].to_numpy()).all(), (kind, m)
    save[f"{kind}_true"] = true; save[f"{kind}_known"] = lab[kind]["known"]
    save[f"{kind}_classes"] = np.array(W.target[kind].classes, dtype=object)
lg("hits of the scores equal the saved flags (B3, LTRH, team and fix)")
np.savez_compressed(MOD / "ranker_scores_test.npz", tk=tt["tk"].to_numpy().astype(str), pc=pc.astype(str), first=first, sat=sat.to_numpy(), **{k: v for k, v in save.items() if v.dtype != object},
                    **{k: v.astype(str) for k, v in save.items() if v.dtype == object})
# new ticket rows (P tickets opened 7 Sep - 3 Oct) for the history inputs
n_old = 105240
new = t.iloc[n_old:].copy()
new = new[(new["opened"] >= "2026-09-07") & (new["opened"] < "2026-10-04")]
keep = ["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(8)] + ["assignment_group_raw"]
new[[c for c in keep if c in new.columns]].to_parquet(OUT / "new_rows.parquet", index=False)
lg(f"new rows saved: {len(new):,} P tickets opened 7 Sep - 3 Oct ({int(new['any_target'].sum()):,} of the 8 issues)")
pd.DataFrame({"tk": tt["tk"].to_numpy(), "team_true": lab["team"]["true"], "team_known": lab["team"]["known"], "fix_true": lab["fixtype"]["true"], "fix_known": lab["fixtype"]["known"],
              "fix_label_is_note_only": pd.Series(lab["fixtype"]["label"]).isin(kgx.NOTE_ONLY).to_numpy()}).to_parquet(OUT / "test_labels.parquet", index=False)
lg("done")
