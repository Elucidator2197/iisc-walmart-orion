"""After the validation run: the recommendation, the registry rows (ONE append to results/runs/index.csv), the recommended setup's validation scores, and the removal of the regenerated score store and temp files."""

from __future__ import annotations

import json
import shutil
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.direct import registry as RG
from ew.direct_daily import eligible as EL
from ew.direct_mix import settings as S
from ew.direct_mix import sources as SRC

MIX_NAME = {"m1": "M1", "m2": "M2", "m3": "M3"}


def decide() -> Dict[str, Any]:
    """Keep weekly unless a mix gains tickets against weekly A4 with an interval above zero at 1% or 5%; then the mix with the largest lower end of the interval (ties: more tickets caught)."""
    t = pd.read_csv(S.report_dir() / "table1_tickets_caught.csv")
    t = t[(t["issue"] == "TOTAL") & t["kind"].isin(["m1", "m2", "m3"])].copy()
    t["budget"] = t["budget"].astype(str)
    ok = t[t["vs_weekly_d_tickets_lo"] > 0].sort_values(["vs_weekly_d_tickets_lo", "tickets_caught"], ascending=False)
    rec = {"rule": "keep weekly unless a mix gains tickets against weekly A4 with the 95% interval above zero at 1% or 5%", "gains_above_zero": ok[["setup_id", "tickets_caught", "vs_weekly_d_tickets", "vs_weekly_d_tickets_lo", "vs_weekly_d_tickets_hi"]].to_dict("records")}
    rec["recommended"] = ok.iloc[0]["setup_id"] if len(ok) else "weekly"
    return rec


def registry_rows(ctx: Dict[str, Any], rec: Dict[str, Any]) -> List[Dict[str, Any]]:
    t1 = pd.read_csv(S.report_dir() / "table1_tickets_caught.csv")
    t2 = pd.read_csv(S.report_dir() / "table2_days_of_warning.csv")
    t1["budget"] = t1["budget"].astype(str)
    t2["budget"] = t2["budget"].astype(str)
    ch = ctx["choices"]
    rows = []
    stamp = time.strftime("%Y%m%d_%H%M%S")
    for kind in ("m1", "m2", "m3"):
        r: Dict[str, Any] = {}
        for b, tag in (("1", "1pct"), ("5", "5pct")):
            x = t1[(t1["kind"] == kind) & (t1["budget"] == b) & (t1["issue"] == "TOTAL")].iloc[0]
            r[f"alerts_{tag}_tickets"], r[f"alerts_{tag}_hours"] = x["tickets_caught"], x["hours_caught"]
        w = t2[(t2["kind"] == kind) & (t2["budget"] == "1") & (t2["issue"] == "TOTAL")].iloc[0]
        r["median_days_warning_1pct"] = w["median_days_of_warning"]
        name = f"direct_mix_v1_{MIX_NAME[kind]}"
        setup = {"cadence": "mix", "mix": MIX_NAME[kind], "window_days": 43, "gap_days": 1, "horizon_days": 7, "open_days": 7, "budget_pct": [1.0, 5.0], "ranking": "probability",
                 "choices_on_W28_W31": {b: ch[f"{kind}_{b}"] for b in S.BUDGETS}}
        rows.append({"run_id": f"{name}_{stamp}", "date": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "experiment", "experiment": name, "architecture": "direct", "input_set": "A4",
                     "algorithm_json": json.dumps({"classifier": "xgboost"}), "params_json": json.dumps({"classifier": {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 200, "subsample": 0.8, "min_child_weight": 1}}),
                     "alert_setup_json": json.dumps(setup), "scaling": "raw", "seed": 0, "status": "ok", **r, "n_inputs": 924, "frame": "frame_v3b", "frame_hash": "daily", "code_version": ""})
    return rows


def append_registry(rows: List[Dict[str, Any]], log=S.log) -> None:
    """ONE append of the rows to results/runs/index.csv (never a rewrite). The parquet copy of the index is not touched."""
    p = RG.index_paths()[1]
    cols = pd.read_csv(p, nrows=0).columns.tolist()
    df = pd.DataFrame([{c: r.get(c) for c in cols} for r in rows])[cols]
    with open(p, "rb") as f:
        f.seek(-1, 2)
        ends_nl = f.read(1) == b"\n"
    text = df.to_csv(header=False, index=False, lineterminator="\n")
    with open(p, "a", encoding="utf-8", newline="") as f:
        f.write(("" if ends_nl else "\n") + text)
    for r in rows:
        d = RG.run_dir(r["run_id"])
        RG.write_json(d / "run.json", {"run_id": r["run_id"], "experiment": r["experiment"], "date": r["date"], "architecture": "direct", "input_set": "A4", "alert": json.loads(r["alert_setup_json"]),
                                       "reports": "reports/direct_mix_v1/", "note": "no model fitted for this run: daily 7-day and weekly Saturday A4 models of direct_daily_v1; choices fitted on the out-of-fold scores of W28-W31"})
    log(f"registry: {len(rows)} rows appended to results/runs/index.csv in one append (parquet copy not touched)")


def save_recommended_scores(setup_id: str, log=S.log) -> None:
    """Calibrated validation scores the recommended setup uses: the weekly Saturday scores (p7d_*) and, for a mix, the daily 7-day scores of every scorable PC-day (daily_p7d_*)."""
    S.redirect()
    src = SRC.ValSource()
    u = EL.universe()
    dest = S.sub("recommended")
    frames = []
    for j, d in enumerate(src.dates):
        pcs, C7, W = src.day(j)
        cols: Dict[str, Any] = {}
        if setup_id != "weekly":
            cols.update({f"daily_p7d_issue{i}": C7[:, i] for i in range(S.K)})
        if W is not None:
            cols.update({f"p7d_issue{i}": W[:, i] for i in range(S.K)})
        elif setup_id == "weekly":
            continue
        frames.append(pd.DataFrame({"pc_key": u[pcs].to_numpy(), "day": d, **cols}))
    out = pd.concat(frames, ignore_index=True)
    out.to_parquet(dest / "validation_scores.parquet", index=False, compression="zstd")
    (dest / "setup.json").write_text(json.dumps({"setup": setup_id, "calibration": "last4", "issues": S.ISSUES, "rows": len(out), "columns": [c for c in out.columns if c.startswith(("p7d", "daily"))]}, indent=1))
    log(f"recommended setup {setup_id}: {len(out):,} calibrated PC-days saved to results/direct_mix_v1/recommended/ ({(dest / 'validation_scores.parquet').stat().st_size / 1e6:.0f} MB)")


def clean(log=S.log) -> float:
    free0 = S.free_gb()
    for name in ("scores", "_tmp"):
        shutil.rmtree(S.root() / name, ignore_errors=True)
    for c in (S.root() / "choice").glob("chunk*"):
        shutil.rmtree(c, ignore_errors=True)
    (S.root() / "validation_alerts.pkl").unlink(missing_ok=True)
    freed = S.free_gb() - free0
    log(f"score store, choice-week scores and temp files removed (the small fold models are kept); freed {freed:.2f} GB; free disk {S.free_gb():.1f} GB")
    return freed


def run(log=S.log) -> None:
    ctx = json.loads((S.report_dir() / "context.json").read_text())
    rec = decide()
    (S.report_dir() / "recommendation.json").write_text(json.dumps(rec, indent=1, default=str))
    log(f"recommendation: {rec['recommended']}; mixes with an interval above zero against weekly: {len(rec['gains_above_zero'])}")
    save_recommended_scores(rec["recommended"] if rec["recommended"] == "weekly" else rec["recommended"].split("|")[0], log)
    append_registry(registry_rows(ctx, rec), log)
