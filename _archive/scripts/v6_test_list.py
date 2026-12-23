#!/usr/bin/env python3
"""The chosen alert-list design on the locked test and the live check (Prompt 12 step 6; ORION_VARIANT=v6), once.

Design (configs/serving.yaml): a weekly list of 50 new PCs on Mondays (High = top 10, Elevated = next 40), read against
linked device-health tickets in the next LIST_HORIZON_DAYS (14) days. Lists on Mon 28 Sep and Mon 5 Oct (locked test
W40-W41) and Mon 12 Oct and Mon 19 Oct (live check W42-W43); tickets to 21 Oct (W43's horizon is 2 days). The frozen
v6 model (calibrated) and, for comparison, the PC-model baseline (device-health rate of the PC model in the training
examples) rank every population PC with enough data; known problems (any ticket in the 14 days up to the Monday) use
no budget. Also reported on PCs never in a store pull. Writes reports/v6/test_list_design.json.

  python3 scripts/v6_test_list.py [--run DIR]
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

DAYS = {"locked test W40-W41": ["2026-09-28", "2026-10-05"], "live check W42-W43": ["2026-10-12", "2026-10-19"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v6_test_list"))
    run = Path(ap.parse_args().run)
    run.mkdir(parents=True, exist_ok=True)
    O = SP.outputs()
    cur = json.loads((O["models"] / "CURRENT.json").read_text())["folder"]
    b = joblib.load(O["models"] / cur / "model.joblib")
    w, cols = b["settings"]["window"], b["feature_cols"]
    rate_tab, p0 = b["model_rate_table"].set_index("profile_model"), b["model_rate_prior"]
    rate = (rate_tab["sum"] + 20 * p0) / (rate_tab["count"] + 20)
    store = F.TelemetryStore(ST.telemetry_v5(None))
    hosts = sorted(set(store.index) & ST.usable_pcs_v5(("main",)))
    reg = ST.pcs_v5().set_index("pc_key")
    import zlib
    model_code = pd.Series(hosts).map(reg["model"]).fillna("unknown").astype(str).str.strip().str.lower() \
        .map(lambda v: float(zlib.crc32(v.encode()))).to_numpy()
    tk = ST.tickets_v5()
    tk = tk[tk["host"] != ""]
    store_keys = set(pd.read_parquet(C.DAILY / "pcs.parquet")["pc_key"])
    n_list, hz = dict(C.ALERT_CAPACITY)["Elevated"], int(C.LIST_HORIZON_DAYS)
    end_all = pd.Timestamp("2026-10-22")
    res = {"design": f"weekly list of {n_list} on Mondays; horizon {hz} days (tickets to 21 Oct)", "lists": []}
    for period, days in DAYS.items():
        for ds in days:
            day = pd.Timestamp(ds)
            x, cov = F.feature_matrix(store, hosts, [F.to_day(day)] * len(hosts), w["lookback"] - C.GAP)
            ok = cov >= w["min_coverage"]
            h = np.asarray(hosts)[ok]
            fx = pd.DataFrame(x[ok], columns=C.FEATURE_COLS)
            s = b["model"].predict_proba(fx[cols].to_numpy(float))[:, 1]
            sb = pd.Series(model_code[ok]).map(rate).fillna(p0).to_numpy()
            recent = set(tk.loc[(tk["opened_at"].dt.normalize() > day - pd.Timedelta(days=C.RECENT_TICKET_DAYS))
                                & (tk["opened_at"].dt.normalize() <= day), "host"])
            new = ~pd.Series(h).isin(recent).to_numpy()
            lim = min(day + pd.Timedelta(days=hz + 1), end_all)
            win = tk[(tk["opened_at"] > day + pd.Timedelta(days=1)) & (tk["opened_at"] < lim)]
            dh_first = win[win["is_hardware"].astype(bool)].groupby("host")["opened_at"].min()
            hn = h[new]
            is_dh = pd.Series(hn).isin(dh_first.index).to_numpy()
            is_any = pd.Series(hn).isin(set(win["host"])).to_numpy()
            never = ~pd.Series(hn).isin(store_keys).to_numpy()
            row = {"period": period, "day": ds, "effective_horizon_days": int((lim - day).days - 1),
                   "pcs_scored": int(new.sum()), "known_problem": int((~new).sum()),
                   "device_health_pcs_in_horizon": int(is_dh.sum()), "base_rate": float(is_dh.mean())}
            for name, sc in (("v6", s[new]), ("pc_model_baseline", sb[new])):
                top = np.argsort(-sc, kind="mergesort")[:n_list]
                hits = is_dh[top]
                warn = [(dh_first[k].normalize() - day).days for k in hn[top][hits]]
                row[name] = {"hits": int(hits.sum()), "precision": float(hits.mean()),
                             "recall": float(hits.sum() / max(1, is_dh.sum())),
                             "lift": float(hits.mean() / is_dh.mean()) if is_dh.mean() else None,
                             "precision_any_ticket": float(is_any[top].mean()),
                             "high_hits": int(hits[:dict(C.ALERT_CAPACITY)["High"]].sum()),
                             "warning_days": warn, "never_store_in_list": int(never[top].sum()),
                             "never_store_hits": int((hits & never[top]).sum())}
            res["lists"].append(row)
            print({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "warning_days"})
                   for k, v in row.items()}, flush=True)
    for period in DAYS:
        L = [r for r in res["lists"] if r["period"] == period]
        for name in ("v6", "pc_model_baseline"):
            hits = sum(r[name]["hits"] for r in L)
            res.setdefault("summary", {}).setdefault(period, {})[name] = {
                "lists": len(L), "hits": hits, "precision": hits / (n_list * len(L)),
                "recall": float(np.mean([r[name]["recall"] for r in L])),
                "lift": float((hits / (n_list * len(L))) / np.mean([r["base_rate"] for r in L])),
                "precision_any_ticket": float(np.mean([r[name]["precision_any_ticket"] for r in L])),
                "median_warning_days": float(np.median([x for r in L for x in r[name]["warning_days"]]))
                if any(r[name]["warning_days"] for r in L) else None}
    print(json.dumps(res["summary"], indent=1))
    O["reports"].mkdir(parents=True, exist_ok=True)
    for p in (O["reports"] / "test_list_design.json", run / "test_list_design.json"):
        p.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
