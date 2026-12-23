"""allpc_compare_v1: comparison tables, decisions and the report. Reads the score stores (results/allpc_compare_v1/scores/*.jsonl) and vectors; writes reports/allpc_compare_v1/{all_settings_<choice>.csv,
comparison_<choice>.csv,decisions.csv}, configs/final_candidates.yaml (stage-1 entries) and docs/build_log/ALLPC_COMPARE_V1.md.
Decision rule (owner): keep the current choice unless another beats it BEYOND THE SEED SPREAD (range of the pooled top-3 tickets over the 5 seeds of the current choice) with the pooled paired 95% interval of
the difference (top-3 tickets, 3 folds pooled, 1,000 resamples of PCs) above zero."""
import json, sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd, yaml
import common2 as K, kit as KT, runner as R

CHOICES = {
    "C1": ("C01_inputs", "input set", "A4 (all six groups)"),
    "C2": ("C02_window", "input window", "43 days"),
    "C3": ("C03_gap", "gap before the alert day", "1 day"),
    "C4": ("C04_label", "label window", "7 days"),
    "C5": ("C05_healthy", "healthy rows per case", "20"),
    "C6": ("C06_weights", "training weights", "class balance by scale_pos_weight (healthy rows / case rows)"),
    "C7": ("C07_final", "classifier", "XGBoost step-16 setting (lr 0.03, depth 3, 200 trees)"),
    "C8": ("C08_seeds", "seed averaging", "1 seed"),
    "C9": ("C09_structure", "multi-issue structure", "one binary model per issue"),
    "C10": ("C10_sequence", "sequence nets stacked", "none"),
    "C11": ("C11_calibration", "calibration", "isotonic, last 4 training weeks"),
    "C12": ("C12_cadence", "scoring cadence", "weekly Saturday"),
    "C13": ("C13_lists", "alert list", "fleet list"),
    "C14": ("C14_mixed", "mixed vs direct", "direct"),
}
REF_STORE = "C00_ref"


def ref_params():
    st = KT.load_scores(REF_STORE)
    for r in st.values():
        if r["cand"] == "A4_current" and json.loads(r["params"]).get("seed") == 0:
            return r["params"]


def seeds_table():
    st = KT.load_scores(REF_STORE)
    by = {}
    for r in st.values():
        if r["cand"] != "A4_current":
            continue
        p = json.loads(r["params"])
        by.setdefault(p["seed"], {})[r["fold"]] = r
    rows = []
    for s, d in sorted(by.items()):
        if len(d) == 3:
            rows.append({"seed": s, **{f"{f}_{m}": d[f][m] for f in ("fold1", "fold2", "fold3") for m in ("h3", "c1")}, "pooled_h3": sum(d[f]["h3"] for f in d), "pooled_c1": sum(d[f]["c1"] for f in d), "pooled_h1": sum(d[f]["h1"] for f in d)})
    return pd.DataFrame(rows)


def seed_range():
    t = seeds_table()
    if len(t) < 2:
        return float("nan"), t
    return float(t["pooled_h3"].max() - t["pooled_h3"].min()), t


def candidates_in(store):
    st = KT.load_scores(store)
    c = {}
    for r in st.values():
        c.setdefault((r["cand"], r["params"]), {})[r["fold"]] = r
    return {k: v for k, v in c.items() if len(v) == 3}


def compare_store(store, extra=None, ref=None):
    """Pooled comparison of every complete candidate of a store against the reference (store C00_ref, seed 0)."""
    P = R.pair()
    refv = R.vectors_for(REF_STORE, "A4_current", ref or ref_params())
    rows = []
    items = [(store, k) for k in candidates_in(store)] + ([("C00_ref", ("A4_current", ref or ref_params()))] if store != REF_STORE else [])
    for st, (cand, pj) in items + (extra or []):
        v = R.vectors_for(st, cand, pj)
        if len(v) < 3:
            continue
        r = {"candidate": cand, "parameters": pj}
        for m in ("h3", "h1", "c1", "c5"):
            for f in ("fold1", "fold2", "fold3"):
                r[f"{f}_{m}"] = float(v[f][m].sum())
            s, lo, hi = P.pooled(v, m)
            r[f"pooled_{m}"], r[f"pooled_{m}_lo"], r[f"pooled_{m}_hi"] = s, lo, hi
            d, dl, dh = P.diff(v, refv, m)
            r[f"diff_{m}"], r[f"diff_{m}_lo"], r[f"diff_{m}_hi"] = d, dl, dh
        r["mean_h3_over_folds"] = np.mean([r[f"fold{i}_h3"] for i in (1, 2, 3)])
        rows.append(r)
    return pd.DataFrame(rows)


def decide(df, spread):
    """The best candidate by pooled top-3 tickets (then 1% catches) against the reference; 'change' only beyond the seed spread with the interval above zero."""
    d = df[df["parameters"] != ref_params()].copy() if len(df) else df
    if not len(d):
        return None
    d = d.sort_values(["pooled_h3", "pooled_c1"], ascending=False)
    b = d.iloc[0]
    change = bool(b["diff_h3_lo"] > 0 and b["diff_h3"] > (spread if spread == spread else 0))
    return {"best": b["candidate"], "best_parameters": b["parameters"], "diff_h3": float(b["diff_h3"]), "diff_lo": float(b["diff_h3_lo"]), "diff_hi": float(b["diff_h3_hi"]), "seed_spread": spread, "change": change}
