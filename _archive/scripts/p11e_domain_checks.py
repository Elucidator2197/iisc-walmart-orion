#!/usr/bin/env python3
"""Prompt 11e: what passes without the AD domain (fleet folds only).

The untested column device_daily_detail.domain alone gives +0.0206 (kept checks): its values split the fleet into
business units whose device-health rate (0.04%-5.5% of examples) and linked-ticket rate (1%-28%) differ widely, so
its gain is largely a base-rate prior on how tickets are filed and linked, not a device reading. Contests:
  * step 7C's selection (top 25 / 50 / 100 / 200 / all by training-week importance) on the pool without the domain
    inputs;
  * step 7D's untested group without the domain inputs;
  * the domain inputs' device-health and linked-ticket rates per domain value (training weeks).
Writes runs/2026-10-24_11e/11e_domain_checks.json.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
import p11e_kept_checks as K  # noqa: E402
from orion_ew.common import config as C  # noqa: E402


def main():
    t = P.Timer("11e domain checks")
    f = P.base_frame()
    P.baseline(f)
    X, names, per_fold, G, U = K.pool(f)
    keep = [i for i, n in enumerate(names) if "domain" not in n]
    Xn = X[:, keep]
    res = {"pool_inputs_without_domain": len(keep), "domain_inputs_removed": [n for n in names if "domain" in n]}
    x0 = f[C.FEATURE_COLS].to_numpy(float)
    y = f["label_hw"].to_numpy(int)
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    cache = {}

    def make(k):
        def fn(tr):
            pf, _ = per_fold(tr)
            Xf = np.column_stack([Xn, pf])
            key = int(tr.sum())
            if key not in cache:
                xx = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([x0, Xf])[tr])
                rf = RandomForestClassifier(n_estimators=400, max_features="sqrt", min_samples_leaf=5, class_weight="balanced",
                                            n_jobs=-1, random_state=P.SEED).fit(xx, y[tr])
                cache[key] = np.argsort(-rf.feature_importances_[x0.shape[1]:])
            o = cache[key]
            return Xf[:, o if k == "all" else o[:k]]
        return fn
    for k in (25, 50, 100, 200, "all"):
        res[f"C without domain top {k}"] = P.contest_folds(f, make(k), f"all_extras_no_domain_top{k}", "11e domain checks",
                                                           f"step 7C pool without the domain inputs, top {k} by training-week importance")
    uc = [c for c in U.columns if "domain" not in c]
    res["D without domain"] = P.contest(f, U[uc].to_numpy(float), "untested_no_domain", "11e domain checks",
                                        f"step 7D untested group without the domain inputs ({len(uc)} inputs)")
    code = [c for c in U.columns if "domain" in c and "latest_code" in c][0]
    d = f[["label_hw", "label_any", "week"]].assign(domain=U[code].to_numpy())
    d = d[d["week"] < "2026-W39"]
    g = d.groupby("domain", dropna=False).agg(examples=("label_hw", "size"), device_health_rate=("label_hw", "mean"),
                                               linked_ticket_rate=("label_any", "mean")).sort_values("examples", ascending=False)
    res["rates_by_domain_code_W35_W38"] = g.head(15).reset_index().astype({"domain": str}).to_dict("records")
    P.add_rows([P.row("11e domain checks", "device-health and linked-ticket rate per AD domain (training weeks W35-W38)",
                      f"domain code {r['domain']}", "W35-W38", m, r[m], "information", "runs/2026-10-24_11e/11e_domain_checks.json")
                for r in res["rates_by_domain_code_W35_W38"] for m in ("examples", "device_health_rate", "linked_ticket_rate")])
    P.save("11e_domain_checks", res)
    t.done()


if __name__ == "__main__":
    main()
