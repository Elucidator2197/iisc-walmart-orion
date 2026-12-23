#!/usr/bin/env python3
"""Duplicate-grouping threshold for v5 (step 4 of 23 Oct): choose on W35-W39 ServiceNow parent links, report W40-W41.

  python3 scripts/v5_duplicate_threshold.py [--run DIR]

Same rule as scripts/v5_ticket_side.py (TF-IDF of title + description, cosine similarity >= threshold, same assignment
group, same CI class, opened within 3 days), but exact: every such pair is compared (ticket_side checks only the 5
nearest neighbours per ticket, so its 532 / 6,382 at 0.80 is an approximation).
Ground truth = parent-incident pairs (child -> parent, both in the period). Precision = candidate pairs that are
parent pairs / candidate pairs (a lower bound: many true duplicates carry no parent link); recall = parent pairs found
/ parent pairs. Threshold chosen by best F1 over 0.50-0.95 (step 0.05) on W35-W39; W40-W41 reported at the chosen
threshold and at 0.80 (the current setting). Writes reports/v5/ticket_side/duplicate_threshold.json only.
--exclude-templated (Prompt 8d, as v4): tickets whose normalised title appears more than TEMPLATE_N (20) times on one
day (monitoring / bulk alerts; ticketside.duplicates.templated) are left out before pairing; writes
reports/<variant>/ticket_side/duplicate_threshold_no_templates.json instead.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

GRID = [round(x, 2) for x in np.arange(0.50, 0.951, 0.05)]
K = 10                                    # neighbours checked per ticket (approximation of all pairs)


def candidate_pairs(t):
    """{(i, j): similarity} for every pair with the same assignment group and CI class, opened within 3 days of each
    other, cosine similarity >= 0.50 (exact: all such pairs, compared block by block and day by day)."""
    x = TfidfVectorizer(min_df=2, max_features=50000, sublinear_tf=True).fit_transform(L.model_text(t).values)
    key = t["assignment_group"].fillna("").astype(str) + "\x1f" + t["u_ci_class_name"].fillna("").astype(str)
    day = t["opened_at"].dt.normalize()
    out = {}
    for _, idx in t.groupby(key).indices.items():
        if len(idx) < 2:
            continue
        idx = idx[np.argsort(day.to_numpy()[idx], kind="mergesort")]
        d = day.to_numpy()[idx]
        xb = x[idx]
        for dd in np.unique(d):
            q = np.flatnonzero(d == dd)
            c = np.flatnonzero((d >= dd) & (d <= dd + np.timedelta64(3, "D")))
            sim = (xb[q] @ xb[c].T).tocoo()
            for a_, b_, v in zip(sim.row, sim.col, sim.data):
                i_, j_ = idx[q[a_]], idx[c[b_]]
                if v >= GRID[0] and i_ != j_ and not (d[c[b_]] == dd and c[b_] <= q[a_]):
                    k = (min(i_, j_), max(i_, j_))
                    out[k] = max(out.get(k, 0.0), float(v))
    return out


def score(t):
    num = t["number"].astype(str).to_numpy()
    pos = {n: i for i, n in enumerate(num)}
    parent = {(min(pos[c], pos[p]), max(pos[c], pos[p])) for c, p in zip(num, t["parent_incident"].fillna("").astype(str))
              if p in pos and p != c}
    cand = candidate_pairs(t)
    rows = []
    for th in GRID:
        found = {k for k, s in cand.items() if s >= th}
        tp = len(found & parent)
        p = tp / len(found) if found else 0.0
        r = tp / len(parent) if parent else 0.0
        rows.append({"threshold": th, "pairs": len(found), "parent_pairs_found": tp, "precision": p, "recall": r,
                     "f1": 2 * p * r / (p + r) if p + r else 0.0})
    return {"tickets": int(len(t)), "parent_pairs": len(parent), "rows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_duplicate_threshold"))
    ap.add_argument("--exclude-templated", action="store_true")
    args = ap.parse_args()
    run = Path(args.run)
    run.mkdir(parents=True, exist_ok=True)
    t = ST.tickets_v5(labels="v4")
    raw = pd.concat([pd.read_parquet(f, columns=["number", "parent_incident", "u_ci_class_name"])
                     for f in sorted(C.TICKETS_STORE.glob("*.parquet"))])
    t = t.merge(raw, on="number", how="left", suffixes=("", "_r"))
    templ = 0
    if args.exclude_templated:
        from orion_ew.ticketside.duplicates import TEMPLATE_N, templated
        tm = templated(t.assign(title=t["short_description"].fillna("").astype(str)))
        templ = int(tm.sum())
        t = t[~tm].reset_index(drop=True)
        print(f"templated tickets left out: {templ:,} (title > {TEMPLATE_N} times on one day)", flush=True)
    cut = SP.label_cutoff() + pd.Timedelta(days=1)
    t0, t1 = pd.Timestamp(SP.P["test_days"]["first"]), pd.Timestamp(SP.P["test_days"]["last"]) + pd.Timedelta(days=1)
    dev = t[t["opened_at"] < cut].reset_index(drop=True)
    te = t[(t["opened_at"] >= t0) & (t["opened_at"] < t1)].reset_index(drop=True)
    res = {"method": "TF-IDF cosine, every pair with the same assignment group and CI class opened within 3 days "
                     "(exact); truth = parent-incident pairs", "grid": GRID}
    if args.exclude_templated:
        res["templated_left_out"] = templ
        res["method"] += f"; templated tickets left out (normalised title > {TEMPLATE_N} times on one day)"
    res["W35-W39"] = score(dev)
    print("W35-W39 done", flush=True)
    best = max(res["W35-W39"]["rows"], key=lambda r: (r["f1"], r["threshold"]))
    at80 = next(r for r in res["W35-W39"]["rows"] if r["threshold"] == 0.8)
    res["chosen_threshold"] = best["threshold"]
    res["chosen_beats_0.80_on_W35-W39"] = bool(best["f1"] > at80["f1"])
    res["W40-W41"] = score(te)
    res["W40-W41_at_chosen"] = next(r for r in res["W40-W41"]["rows"] if r["threshold"] == best["threshold"])
    res["W40-W41_at_0.80"] = next(r for r in res["W40-W41"]["rows"] if r["threshold"] == 0.8)
    out = (SP.outputs()["reports"] if args.exclude_templated else ROOT / "reports" / "v5") / "ticket_side"
    out.mkdir(parents=True, exist_ok=True)
    name = "duplicate_threshold_no_templates.json" if args.exclude_templated else "duplicate_threshold.json"
    (out / name).write_text(json.dumps(res, indent=1))
    (run / name).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("chosen_threshold", "chosen_beats_0.80_on_W35-W39", "W40-W41_at_chosen",
                                          "W40-W41_at_0.80")}, indent=1))


if __name__ == "__main__":
    main()
