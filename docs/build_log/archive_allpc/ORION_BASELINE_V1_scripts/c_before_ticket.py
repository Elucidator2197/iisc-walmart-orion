"""ORION_BASELINE_V1, step C: the week before a ticket against healthy PC-weeks, for each of the 11 issues. Read only; works on the scratch tables of steps A and B (no raw data is opened).

PC-week = one PC and one Saturday S of W22-W37; its value for a reading = mean of the daily values over the 7 days S-7 .. S-1 (needs 3 days with a value). Eligible = 7+ telemetry days in the 43 days before S.
Case (issue I) = eligible PC-week of a PC (any of the 384k PCs) with a ticket fitting I opened in [S, S+7). Healthy = eligible PC-week of one of the 50,000 sampled PCs with NO ticket fitting any of the
15 device issues (11 predicted + 4 left out) in [S, S+7). Healthy medians and means are weighted to the Saturdays and the PC-type mix of the cases (separately for each reading, over the PC-weeks that have a value). 'Related' is the AUC inside each PC type, combined by the number of cases. 'Related' = one-input AUC of the PC-week value (cases vs healthy, direction free);
the 10 shown are the strongest, skipping a reading whose rank correlation with an already chosen one is above 0.9 (copies of each other). Readings used: the ones marked main in catalog.py.
Writes reports/orion_baseline_v1/part3_*.csv (aggregates only).

Run: .venv/bin/python -I docs/build_log/ORION_BASELINE_V1_scripts/c_before_ticket.py <scratch_dir>
"""
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import duckdb
import numpy as np
import pandas as pd

import catalog as C

SC = Path(sys.argv[1])
OUT = ROOT / "reports" / "orion_baseline_v1"
REG = ROOT / "data" / "store" / "fleet" / "pcs.parquet"
MIN_COVER = 0.30            # a reading is a candidate for an issue if at least 30% of its case PC-weeks have a value


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def wmedian(x, w):
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = np.cumsum(w)
    return float(x[np.searchsorted(c, 0.5 * c[-1])])


def auc(case, ctrl):
    """P(case value > control value) + half ties, by ranks."""
    v = np.concatenate([case, ctrl])
    r = pd.Series(v).rank(method="average").to_numpy()
    n1, n0 = len(case), len(ctrl)
    return (r[:n1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def main():
    con = duckdb.connect()
    con.execute(f"""CREATE TEMP TABLE reg AS SELECT pc_key, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM' END AS ptype
                    FROM read_parquet('{REG}') WHERE exclusion IN ('in', 'Mac', 'virtual machine')""")
    samp = con.execute(f"SELECT pc_key FROM reg ORDER BY hash(pc_key) LIMIT 50000").df()["pc_key"]
    sample = set(samp)
    ptype = con.execute("SELECT pc_key, ptype FROM reg").df().set_index("pc_key")["ptype"]
    # ---- wide table of PC-week values
    main_cols = {}
    for t in C.ORDER:
        spec = C.T[t]
        for c in spec["cols"]:
            if c[6]:
                main_cols[c[0]] = (t, c)
        for d in spec.get("derived", []):
            if d[6]:
                main_cols[d[0]] = (t, d)
    wide = None
    for t in C.ORDER:
        want = [c for c, (tt, _) in main_cols.items() if tt == t]
        if not want:
            continue
        x = pd.read_parquet(SC / f"pw_{t}.parquet", columns=["pc_key", "sat"] + want)
        x["sat"] = pd.to_datetime(x["sat"]).dt.date
        wide = x if wide is None else wide.merge(x, on=["pc_key", "sat"], how="outer")
        log(f"{t}: {len(want)} readings, {len(x):,} PC-weeks")
    el = pd.read_parquet(SC / "elig.parquet")
    el["sat"] = pd.to_datetime(el["sat"]).dt.date
    wide = wide.merge(el, on=["pc_key", "sat"], how="left")
    wide = wide[wide["n_days"].fillna(0) >= 7].copy()
    wide["ptype"] = wide["pc_key"].map(ptype)
    wide["in_sample"] = wide["pc_key"].isin(sample)
    # ---- tickets
    tk = pd.read_parquet(SC / "case_tickets.parquet")
    tk["sat"] = pd.to_datetime(tk["sat"]).dt.date
    dev_pairs = set(zip(tk.loc[tk["any_device"], "pc"], tk.loc[tk["any_device"], "sat"]))
    wide["has_device_ticket"] = [(a, b) in dev_pairs for a, b in zip(wide["pc_key"], wide["sat"])]
    healthy = wide[wide["in_sample"] & ~wide["has_device_ticket"]]
    log(f"eligible PC-weeks {len(wide):,}; healthy {len(healthy):,}")
    cols = list(main_cols)
    key = lambda df: df["sat"].astype(str) + "|" + df["ptype"].astype(str)
    strata = {k: i for i, k in enumerate(sorted(set(key(wide))))}
    wide["_st"] = key(wide).map(strata)
    healthy = wide[wide["in_sample"] & ~wide["has_device_ticket"]]
    rows_auc, rows_top, rows_n = [], [], []
    hv = {c: healthy[c].to_numpy(dtype=float) for c in cols}
    for issue in C.ISSUES11:
        pairs = tk.loc[tk[issue], ["pc", "sat"]].drop_duplicates().rename(columns={"pc": "pc_key"})
        cs = wide.merge(pairs, on=["pc_key", "sat"], how="inner")
        n_cases = len(cs)
        n_strata = len(strata)
        hcode = healthy["_st"].to_numpy()
        ccode = cs["_st"].to_numpy()
        hty = healthy["ptype"].to_numpy()
        cty = cs["ptype"].to_numpy()
        rows_n.append({"issue": issue, "case_pc_weeks": n_cases, "case_pcs": cs["pc_key"].nunique(), "healthy_pc_weeks": len(healthy),
                       "cases_windows": int((cty == "Windows").sum()), "cases_mac": int((cty == "Mac").sum()), "cases_vm": int((cty == "VM").sum())})
        res = []
        for c in cols:
            a_all = cs[c].to_numpy(dtype=float)
            ma = ~np.isnan(a_all)
            a = a_all[ma]
            h = hv[c]
            mh = ~np.isnan(h)
            cover = len(a) / n_cases if n_cases else 0
            if len(a) < 20 or mh.sum() < 1000:
                continue
            # weights: healthy rows get (share of the case rows with a value in their stratum) / (share of the healthy rows with a value in it); stratum = Saturday x PC type
            cc = np.bincount(ccode[ma], minlength=n_strata) / ma.sum()
            hc = np.bincount(hcode[mh], minlength=n_strata) / mh.sum()
            wt = np.where(hc > 0, cc / np.where(hc > 0, hc, 1), 0.0)
            w = wt[hcode[mh]]
            if w.sum() == 0:
                continue
            # AUC inside each PC type (cases vs healthy of the same type), combined by the number of cases of the type
            us, ns = [], []
            for ty in ("Windows", "Mac", "VM"):
                ca = a_all[ma & (cty == ty)]
                he = h[mh & (hty == ty)]
                if len(ca) >= 10 and len(he) >= 500:
                    us.append(auc(ca, he))
                    ns.append(len(ca))
            if not us:
                continue
            u = float(np.average(us, weights=ns))
            t_, meta = main_cols[c]
            res.append({"issue": issue, "col": c, "name": meta[1], "unit": meta[3], "kind": meta[4], "area": meta[5], "case_with_value": len(a), "case_cover": cover,
                        "case_median": float(np.median(a)), "case_mean": float(a.mean()), "case_share_any": float((a > 0).mean()),
                        "healthy_median": wmedian(h[mh], w), "healthy_mean": float(np.average(h[mh], weights=w)), "healthy_share_any": float(np.average(h[mh] > 0, weights=w)),
                        "auc": u, "strength": abs(u - 0.5), "worse_when": "higher" if u >= 0.5 else "lower"})
        R = pd.DataFrame(res)
        rows_auc.append(R)
        cand = R[R["case_cover"] >= MIN_COVER].sort_values("strength", ascending=False).head(40)
        sub = pd.concat([cs[cand["col"]], healthy[cand["col"]].sample(min(60000, len(healthy)), random_state=1)])
        corr = sub.corr(method="spearman", min_periods=500).abs()
        chosen = []
        for c in cand["col"]:
            if all(not (corr.loc[c, d] > 0.9) for d in chosen):
                chosen.append(c)
            if len(chosen) == 10:
                break
        for i, c in enumerate(chosen, 1):
            r = R[R["col"] == c].iloc[0].to_dict()
            r["rank"] = i
            rows_top.append(r)
        log(f"{issue}: {n_cases} case PC-weeks, top: {chosen[:3]}")
    pd.DataFrame(rows_n).to_csv(OUT / "part3_case_counts.csv", index=False)
    A = pd.concat(rows_auc, ignore_index=True)
    A.to_csv(OUT / "part3_all_readings_by_issue.csv", index=False)
    pd.DataFrame(rows_top).to_csv(OUT / "part3_top10_by_issue.csv", index=False)
    log("done")


if __name__ == "__main__":
    main()
