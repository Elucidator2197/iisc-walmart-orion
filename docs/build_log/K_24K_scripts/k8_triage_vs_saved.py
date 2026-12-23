"""24-K item 8: the validation refit of k4 against the SAVED validation run (results/improve_v2/i1/stack_*.npz) on the validation-frame tickets that are in both (tickets opened up to 6 Sep that carry a saved score). Counts only."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "docs/build_log/J_24J_scripts"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
from jcommon import *
V = ROOT / "results/improve_v2/i1"; MOD = ROOT / "models/k_24k"
old = pd.read_parquet(V / "tickets.parquet"); FL = pd.read_parquet(ROOT / "reports/k_24k/_work/frame_labels.parquet"); fr = FL[FL.frame == "validation"].reset_index(drop=True)
rows = []
for kind in ("team", "fix"):
    ts = np.load(V / f"textscores_{kind}.npz"); sv = np.load(V / f"stack_{kind}.npz")["val"]; y = old["team_idx" if kind == "team" else "fix_idx"].to_numpy(int)
    pos_saved = pd.Series(np.arange(len(ts["val_idx"])), index=old["tk"].to_numpy()[ts["val_idx"]])
    new = np.load(MOD / f"triage_scores_validation_{kind}.npy"); true = fr["team_true"].to_numpy() if kind == "team" else fr["fix_true"].to_numpy()
    j = pos_saved.reindex(fr["tk"]).to_numpy(); m = ~np.isnan(j) & (true >= 0); jj = j[m].astype(int)
    a, b = T.hit_rates(sv[jj], true[m]), T.hit_rates(new[m], true[m])
    t3 = lambda s: np.argsort(-s, 1, kind="stable")[:, :3]
    rows.append(dict(target=kind, tickets_in_both=int(m.sum()), saved_first=int(a["h1"].sum()), refit_first=int(b["h1"].sum()), saved_top3=int(a["h3"].sum()), refit_top3=int(b["h3"].sum()), identical_top3_in_order=int((t3(sv[jj]) == t3(new[m])).all(1).sum()),
                     identical_top1=int((t3(sv[jj])[:, 0] == t3(new[m])[:, 0]).sum())))
R = pd.DataFrame(rows); R.to_csv(ROOT / "reports/k_24k/item8_validation_refit_vs_saved.csv", index=False); print(R.to_string())
