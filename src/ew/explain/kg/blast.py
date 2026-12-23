"""Blast radius (RQ3 test, PLAN 9.8): do PCs that share a factor get Orion-related tickets together?

Unit = one row per PC: the PC's last label-1 row for a case PC, its last row otherwise (training weeks), and the same for the validation week. Factors
(model, OS, driver, app versions; log templates are not built) are tested if they are on at least `min_factor_pcs` PCs of the training weeks:
1. ticket rate of PCs with the factor against PCs without it, Fisher exact test (odds ratio, lift = rate with / overall rate);
2. Benjamini-Hochberg at `bh_alpha`;
3. Mantel-Haenszel within hardware model (not applicable to model factors): the factor must still hold with the same direction;
4. replication: lift above 1 on the validation week's units;
5. a validation PC is scored by the highest training lift among the flagged factors it has (0 if none); ROC-AUC against the R1 label for the factor sets
   model only, + OS, + drivers, + apps, all, and all within the same hardware model (AUC inside each model, weighted by its case-healthy pairs).
Everything is saved: factor_tests.csv (every tested factor), the AUC table and the counts. Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.stats import fisher_exact
from sklearn.metrics import roc_auc_score

SETS = {"model_only": ("model",), "plus_os": ("model", "os"), "plus_drivers": ("model", "os", "drv"), "plus_apps": ("model", "os", "drv", "app"),
        "all": ("model", "os", "drv", "app", "sym")}


def unit_rows(rows: pd.DataFrame) -> pd.DataFrame:
    """One row per PC: the last label-1 row if the PC has one, else the last row."""
    r = rows.sort_values(["pc_key", "label", "ref_day"])
    return r.drop_duplicates("pc_key", keep="last").reset_index(drop=True)


def incidence(factor_sets: Sequence[frozenset], vocab: Dict[str, int]) -> csr_matrix:
    rows, cols = [], []
    for i, s in enumerate(factor_sets):
        for f in s:
            j = vocab.get(f)
            if j is not None:
                rows.append(i)
                cols.append(j)
    return csr_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)), shape=(len(factor_sets), len(vocab)))


def test_factors(y: np.ndarray, x: csr_matrix, names: List[str], strata: np.ndarray, min_pcs: int, alpha: float) -> pd.DataFrame:
    """Fisher exact test, BH correction and Mantel-Haenszel within strata (hardware model) for the factors on at least min_pcs PCs."""
    from statsmodels.stats.multitest import multipletests
    from statsmodels.stats.contingency_tables import StratifiedTable
    y = y.astype(bool)
    n, n_case = len(y), int(y.sum())
    xc = x.tocsc()
    n_f = np.asarray(x.sum(axis=0)).ravel()
    case_f = np.asarray(x[np.flatnonzero(y)].sum(axis=0)).ravel()
    rows = []
    for j in np.flatnonzero(n_f >= min_pcs):
        a, b = int(case_f[j]), int(n_f[j] - case_f[j])
        c, d = n_case - a, (n - n_case) - b
        odds, p = fisher_exact([[a, b], [c, d]])
        rows.append({"factor": names[j], "type": names[j].split(":", 1)[0], "pcs": int(n_f[j]), "cases": a, "rate_with": a / n_f[j],
                     "rate_without": c / max(1, n - n_f[j]), "lift": (a / n_f[j]) / (n_case / n), "odds_ratio": float(odds), "fisher_p": float(p), "_j": j})
    t = pd.DataFrame(rows)
    if t.empty:
        return pd.DataFrame(columns=["factor", "type", "pcs", "cases", "rate_with", "rate_without", "lift", "odds_ratio", "fisher_p", "bh_q", "significant",
                                     "mh_applicable", "mh_p", "mh_odds_ratio", "holds_within_model"])
    t["bh_q"] = multipletests(t["fisher_p"].to_numpy(), alpha=alpha, method="fdr_bh")[1]
    t["significant"] = (t["bh_q"] < alpha) & (t["odds_ratio"] > 1)
    t["mh_applicable"] = t["type"] != "model"
    t["mh_p"], t["mh_odds_ratio"] = np.nan, np.nan
    t["holds_within_model"] = False
    labels, inv = np.unique(strata.astype(str), return_inverse=True)
    for i in np.flatnonzero((t["significant"] & t["mh_applicable"]).to_numpy()):
        col = xc[:, int(t.at[i, "_j"])].toarray().ravel().astype(bool)
        tables = []
        for s in range(len(labels)):
            m = inv == s
            a, b = int((col & y & m).sum()), int((col & ~y & m).sum())
            c, d = int((~col & y & m).sum()), int((~col & ~y & m).sum())
            if (a + b) and (c + d) and (a + c) and (b + d):
                tables.append(np.array([[a, b], [c, d]]))
        if len(tables) >= 1:
            st = StratifiedTable(tables)
            try:
                t.at[i, "mh_p"], t.at[i, "mh_odds_ratio"] = float(st.test_null_odds().pvalue), float(st.oddsratio_pooled)
                t.at[i, "holds_within_model"] = bool(t.at[i, "mh_p"] < alpha and t.at[i, "mh_odds_ratio"] > 1)
            except Exception:
                pass
    return t.drop(columns="_j")


def within_group_auc(y: np.ndarray, s: np.ndarray, groups: np.ndarray) -> Tuple[float, int]:
    """ROC-AUC computed inside each group that has both labels, averaged with the group's case x healthy pairs as weights. Returns (auc, pairs)."""
    num, den = 0.0, 0
    for g in np.unique(groups):
        m = groups == g
        yy = y[m]
        if 0 < yy.sum() < len(yy):
            w = int(yy.sum()) * int(len(yy) - yy.sum())
            num += roc_auc_score(yy, s[m]) * w
            den += w
    return (num / den if den else float("nan")), den


def run(train_units: pd.DataFrame, valid_units: pd.DataFrame, factors_train: List[frozenset], factors_valid: List[frozenset],
        sym_train: List[frozenset], sym_valid: List[frozenset], cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The whole test. Units need pc_key, label; factor lists are per unit (symptom factors are passed apart and prefixed `sym:`)."""
    f_tr = [f | {f"sym:{s}" for s in sy} for f, sy in zip(factors_train, sym_train)]
    f_va = [f | {f"sym:{s}" for s in sy} for f, sy in zip(factors_valid, sym_valid)]
    names = sorted({x for s in f_tr for x in s})
    vocab = {n: i for i, n in enumerate(names)}
    x_tr, x_va = incidence(f_tr, vocab), incidence(f_va, vocab)
    y_tr, y_va = (train_units["label"].to_numpy() == 1), (valid_units["label"].to_numpy() == 1)
    model_tr = np.array([next((x for x in s if x.startswith("model:")), "model:?") for s in f_tr])
    model_va = np.array([next((x for x in s if x.startswith("model:")), "model:?") for s in f_va])
    t = test_factors(y_tr.astype(int), x_tr, names, model_tr, int(cfg["min_factor_pcs"]), float(cfg["bh_alpha"]))
    overall_va = y_va.mean() if len(y_va) else float("nan")
    cnt_va = np.asarray(x_va.sum(axis=0)).ravel() if len(y_va) else np.zeros(len(names))
    case_va = np.asarray(x_va[np.flatnonzero(y_va)].sum(axis=0)).ravel() if y_va.any() else np.zeros(len(names))
    j = t["factor"].map(vocab).to_numpy(dtype=int) if len(t) else np.array([], dtype=int)
    t["valid_pcs"] = cnt_va[j] if len(t) else []
    t["valid_cases"] = case_va[j] if len(t) else []
    t["valid_lift"] = np.where(t["valid_pcs"] > 0, (t["valid_cases"] / np.maximum(t["valid_pcs"], 1)) / overall_va, np.nan) if len(t) else []
    t["replicates"] = (t["valid_lift"] > 1) if len(t) else []
    t["flagged"] = (t["significant"] & t["replicates"]) if len(t) else []
    t["flagged_within_model"] = (t["flagged"] & t["holds_within_model"]) if len(t) else []
    rows = []
    for name, types in SETS.items():
        fl = t[t["flagged"] & t["type"].isin(types)]
        rows.append(_score(name, fl, vocab, x_va, y_va, model_va, within=False))
    rows.append(_score("all_within_same_model", t[t["flagged_within_model"]], vocab, x_va, y_va, model_va, within=True))
    aucs = pd.DataFrame(rows)
    counts = {"train_pcs": int(len(y_tr)), "train_cases": int(y_tr.sum()), "valid_pcs": int(len(y_va)), "valid_cases": int(y_va.sum()), "factors_total": len(names),
              "factors_tested": int(len(t)), "significant_after_bh": int(t["significant"].sum()) if len(t) else 0,
              "hold_within_model": int(t["holds_within_model"].sum()) if len(t) else 0, "flagged_replicated": int(t["flagged"].sum()) if len(t) else 0,
              "flagged_within_model": int(t["flagged_within_model"].sum()) if len(t) else 0}
    return {"factor_tests": t, "aucs": aucs, "counts": counts}


def _score(name: str, flagged: pd.DataFrame, vocab: Dict[str, int], x_va: csr_matrix, y: np.ndarray, model: np.ndarray, within: bool) -> Dict[str, Any]:
    s = np.zeros(len(y))
    if len(flagged):
        cols = flagged["factor"].map(vocab).to_numpy(dtype=int)
        lifts = flagged["lift"].to_numpy(dtype=float)
        sub = x_va[:, cols].toarray().astype(float) * lifts[None, :]
        s = sub.max(axis=1)
    ok = 0 < y.sum() < len(y)
    if within:
        auc, pairs = within_group_auc(y.astype(int), s, model) if len(y) else (float("nan"), 0)
    else:
        auc, pairs = (float(roc_auc_score(y, s)) if ok else float("nan")), int(y.sum()) * int(len(y) - y.sum())
    return {"factor_set": name, "flagged_factors": int(len(flagged)), "valid_pcs": int(len(y)), "valid_cases": int(y.sum()), "pairs": pairs, "roc_auc": auc}
