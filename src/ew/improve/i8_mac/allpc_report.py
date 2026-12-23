"""Tables, decision and registry rows of allpc_v1. Counts, hours and issue / PC-type names only."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct import registry as RG
from ew.improve import lists as LS
from ew.improve.i8_mac import allpc_frame as AF
from ew.improve.i8_mac import allpc_run as AR
from ew.improve.i8_mac import allpc_settings as A

TYPES = [("all", "All PCs of the arm"), ("windows", "Windows"), ("mac", "Mac"), ("vm", "Virtual machine")]
SEED_MEASURES = ("h3", "c1", "c5")


def res(arm: str, seed: int = 0) -> Dict[str, Any]:
    return json.loads((A.sub("runs", f"{arm}_s{seed}") / "result.json").read_text())


def have(arm: str, seed: int) -> bool:
    return (A.sub("runs", f"{arm}_s{seed}") / "result.json").exists()


def ci(v, lo, hi, d=0):
    f = f"{{:,.{d}f}}"
    return f"{f.format(v)} [{f.format(lo)}, {f.format(hi)}]"


def populations() -> pd.DataFrame:
    rows = []
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion"]).drop_duplicates("pc_key")
    n_reg = {"windows": int(reg["exclusion"].isin(["in", "retired"]).sum()), "mac": int(reg["exclusion"].isin(["Mac", "Mac (retired)"]).sum()), "vm": int(reg["exclusion"].isin(["virtual machine", "virtual machine (retired)"]).sum())}
    for arm in ("P0", "P1", "P2"):
        W = AR.world(arm)
        for p in AR.ARMS[arm]:
            tr = W._rows(p, "train")
            va = W._rows(p, "validation")
            tm = W.ticket_platform == p
            rows.append({"arm": arm, "pc_type": AW_NAME(p), "registry_pcs": n_reg[p], "train_rows": len(tr), "train_cases": int(tr[[f"t{i}" for i in range(8)]].max(axis=1).sum()),
                         "validation_rows": len(va), "validation_cases": int(va[[f"t{i}" for i in range(8)]].max(axis=1).sum()),
                         "validation_tickets_of_the_8_issues": int(tm.sum()), "validation_tickets_with_a_row": int((tm & W.scorable).sum()), "scorable_hours": float(W.H[tm & W.scorable].sum()),
                         "tickets_without_a_row_7_days_rule": int((tm & ~W.scorable).sum())})
    df = pd.DataFrame(rows)
    df.to_csv(A.report_dir() / "table_populations.csv", index=False)
    return df


def AW_NAME(p: str) -> str:
    return {"windows": "Windows", "mac": "Mac", "vm": "Virtual machine"}[p]


def headline() -> pd.DataFrame:
    rows = []
    for arm in ("P0", "P1", "P2"):
        r = res(arm)
        for lab, tag in (("main", "share of ALL eligible PCs"), ("eq", "same alert count as P0")):
            if lab == "eq" and arm == "P0":
                continue
            m = r[f"all_{lab}"]
            rec = {"arm": AR.ARM_TITLE[arm], "list budget": tag, "scorable_tickets": m["scorable_tickets"], "scorable_hours": m["scorable_hours"]}
            for k in ("h3", "h1"):
                rec[f"{k}_tickets"], rec[f"{k}_hours"] = ci(m[f"{k}_tickets"], m[f"{k}_tickets_lo"], m[f"{k}_tickets_hi"]), ci(m[f"{k}_hours"], m[f"{k}_hours_lo"], m[f"{k}_hours_hi"])
            for k in ("c025", "c1", "c5"):
                rec[f"{k}_tickets"], rec[f"{k}_hours"] = ci(m[f"{k}_tickets"], m[f"{k}_tickets_lo"], m[f"{k}_tickets_hi"]), ci(m[f"{k}_hours"], m[f"{k}_hours_lo"], m[f"{k}_hours_hi"])
                rec[f"{k}_median_days_of_warning"] = m[f"{k}_median_days_of_warning"]
            rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_csv(A.report_dir() / "table_headline_all_pcs.csv", index=False)
    return df


def breakdown() -> pd.DataFrame:
    rows = []
    for arm in ("P0", "P1", "P2"):
        r = res(arm)
        for lab in ("main", "eq"):
            if lab == "eq" and arm == "P0":
                continue
            for p, name in TYPES:
                m = r.get(f"{p}_{lab}")
                if not m:
                    continue
                rec = {"arm": AR.ARM_TITLE[arm], "list": lab, "pc_type": name, "scorable_tickets": m["scorable_tickets"], "scorable_hours": m["scorable_hours"]}
                for k in ("h3", "h1", "c025", "c1", "c5"):
                    rec[f"{k}_tickets"] = m[f"{k}_tickets"]
                    rec[f"{k}_tickets_ci"] = ci(m[f"{k}_tickets"], m[f"{k}_tickets_lo"], m[f"{k}_tickets_hi"])
                    rec[f"{k}_hours"] = m[f"{k}_hours"]
                rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_csv(A.report_dir() / "table_breakdown_by_pc_type.csv", index=False)
    return df


def per_issue_and_auc() -> Dict[str, pd.DataFrame]:
    pi, au = [], []
    for arm in ("P0", "P1", "P2"):
        d = A.sub("runs", f"{arm}_s0")
        x = pd.read_csv(d / "per_issue.csv")
        x.insert(0, "arm", AR.ARM_TITLE[arm])
        y = pd.read_csv(d / "auc_ap.csv")
        y.insert(0, "arm", AR.ARM_TITLE[arm])
        pi.append(x)
        au.append(y)
    pi, au = pd.concat(pi, ignore_index=True), pd.concat(au, ignore_index=True)
    pi.to_csv(A.report_dir() / "table_per_issue.csv", index=False)
    au.to_csv(A.report_dir() / "table_roc_auc_average_precision.csv", index=False)
    return {"per_issue": pi, "auc": au}


def windows_paired() -> pd.DataFrame:
    rows = []
    for arm in ("P1", "P2"):
        r = res(arm)
        for lab, tag in (("main", "share of ALL eligible PCs"), ("eq", "same alert count as P0")):
            p = r[f"windows_vs_P0_{lab}"]
            a = r[f"all_vs_P0_{lab}"]
            for scope, q in (("Windows tickets (P0's tickets)", p), ("all-PC totals of the arm", a)):
                rec = {"arm": AR.ARM_TITLE[arm], "list budget": tag, "scope": scope}
                for k in ("h3", "h1", "c025", "c1", "c5"):
                    rec[f"{k}_tickets"] = ci(q[f"{k}_tickets_diff"], q[f"{k}_tickets_diff_lo"], q[f"{k}_tickets_diff_hi"])
                    rec[f"{k}_hours"] = ci(q[f"{k}_hours_diff"], q[f"{k}_hours_diff_lo"], q[f"{k}_hours_diff_hi"])
                rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_csv(A.report_dir() / "table_paired_vs_P0.csv", index=False)
    return df


def seed_spread() -> pd.DataFrame:
    rows = []
    for arm in ("P0", "P1"):
        for s in range(5):
            if not have(arm, s):
                continue
            r = res(arm, s)
            for lab in ("main", "eq"):
                if lab == "eq" and arm == "P0":
                    continue
                w, a = r[f"windows_{lab}"], r[f"all_{lab}"]
                rows.append({"arm": arm, "seed": s, "list": lab, **{f"windows_{k}": w[f"{k}_tickets"] for k in ("h3", "h1", "c025", "c1", "c5")}, **{f"all_{k}": a[f"{k}_tickets"] for k in ("h3", "c1", "c5")}})
    df = pd.DataFrame(rows)
    df.to_csv(A.report_dir() / "table_seed_spread.csv", index=False)
    return df


def decide(sp: pd.DataFrame) -> Dict[str, Any]:
    p0 = sp[(sp.arm == "P0")]
    floor = {k: float(p0[f"windows_{k}"].min()) for k in SEED_MEASURES}
    ceil_ = {k: float(p0[f"windows_{k}"].max()) for k in SEED_MEASURES}
    out: Dict[str, Any] = {"rule": "adopt the arm (P2 if it passes, else P1) when the Windows tickets inside it do not drop below the lowest of the five single seeds of P0 on top 3, caught at 1% and caught at 5% (list = per-issue budgets as a share of ALL eligible PCs); the Mac gain does not matter",
                           "p0_seed_range_windows": {k: [floor[k], ceil_[k]] for k in SEED_MEASURES}, "arms": {}}
    for arm in ("P1", "P2"):
        if not have(arm, 0):
            continue
        for lab in ("main", "eq"):
            r = res(arm)[f"windows_{lab}"]
            seeds = sp[(sp.arm == arm) & (sp["list"] == lab)]
            rec = {"seed0": {k: r[f"{k}_tickets"] for k in SEED_MEASURES}, "seed0_not_below_P0_minimum": {k: bool(r[f"{k}_tickets"] >= floor[k]) for k in SEED_MEASURES}}
            if len(seeds) > 1:
                rec["seeds"] = int(len(seeds))
                rec["mean_of_seeds"] = {k: float(seeds[f"windows_{k}"].mean()) for k in SEED_MEASURES}
                rec["range_of_seeds"] = {k: [float(seeds[f"windows_{k}"].min()), float(seeds[f"windows_{k}"].max())] for k in SEED_MEASURES}
                rec["mean_not_below_P0_minimum"] = {k: bool(seeds[f"windows_{k}"].mean() >= floor[k]) for k in SEED_MEASURES}
            ok = all(rec["seed0_not_below_P0_minimum"].values()) and (all(rec.get("mean_not_below_P0_minimum", {k: True for k in SEED_MEASURES}).values()))
            rec["passes"] = bool(ok)
            out["arms"][f"{arm}_{lab}"] = rec
    chosen = None
    for arm in ("P2", "P1"):
        if out["arms"].get(f"{arm}_main", {}).get("passes"):
            chosen = arm
            break
    out["chosen"] = chosen
    out["adopt"] = chosen is not None
    (A.report_dir() / "decision.json").write_text(json.dumps(out, indent=1, default=float))
    return out


def _md(df: pd.DataFrame, fmt: Dict[str, str] = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(("" if pd.isna(v) else fmt.get(c, "{:,.1f}").format(v)) if isinstance(v, (float, np.floating)) else str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_md() -> str:
    od = A.report_dir()
    out = []
    for f, ttl, fm in (("table_populations", "Population of each arm (validation W32-W36)", {"registry_pcs": "{:,.0f}", "scorable_hours": "{:,.0f}"}), ("table_headline_all_pcs", "Headline over all PCs of each arm (seed 0)", {}),
                       ("table_breakdown_by_pc_type", "Breakdown by PC type (tickets inside the arm's list)", {"scorable_hours": "{:,.0f}"}), ("table_paired_vs_P0", "Paired against P0 (differences, tickets and hours, 95% interval)", {}),
                       ("table_seed_spread", "Seed spread (tickets, main list unless the list column says eq)", {"seed": "{:.0f}"}), ("table_roc_auc_average_precision", "ROC-AUC and average precision per issue", {"roc_auc": "{:.3f}", "average_precision": "{:.4f}"}),
                       ("table_per_issue", "Per issue (main list, tickets by first issue)", {})):
        d = pd.read_csv(od / f"{f}.csv")
        out += [f"### {ttl}", _md(d, fm), ""]
    text = "\n".join(out)
    (od / "tables.md").write_text(text)
    return text


def register(log=A.log) -> int:
    from ew.improve.i8_mac import register as RGS
    n = 0
    for arm in ("P0", "P1", "P2"):
        for s in range(5):
            if not have(arm, s):
                continue
            r = res(arm, s)
            m = r["all_main"]
            name = f"allpc_v1_{arm}" if s == 0 else f"allpc_v1_{arm}_s{s}"
            row = {"scorable_tickets": m["scorable_tickets"], "scorable_hours": m["scorable_hours"], "top3_tickets": m["h3_tickets"], "top3_hours": m["h3_hours"], "top1_tickets": m["h1_tickets"], "top1_hours": m["h1_hours"],
                   "alerts_1pct_tickets": m["c1_tickets"], "alerts_1pct_hours": m["c1_hours"], "alerts_5pct_tickets": m["c5_tickets"], "alerts_5pct_hours": m["c5_hours"], "n_train_rows": r["n_train_rows"], "n_validation_rows": r["n_validation_rows"],
                   "n_inputs": 924 if arm == "P0" else 1061, "frame": "frame_v3b + frame_mac_v1 (unified)"}
            cfg = {"contest": "allpc_v1", "frame": "frame_v3b + frame_mac_v1 (unified)", "parts": {"classifier": "xgboost", "list": "ONE weekly list for all PCs of the arm, per-issue budgets as a share of all eligible PCs"}, "variant": {"arm": arm, "pc_types": AR.ARMS[arm], "seed": s},
                   "input_set": "A4 (Windows inputs)" if arm == "P0" else "A4 + PC type + Mac-only inputs", "improve": {"I8": "all_pcs" if arm != "P0" else "off"}, "alert": {"cadence": "weekly", "budget_pct": [0.25, 1.0, 5.0], "list": "per-issue budgets"}}
            RGS._register(name, cfg, row, {"title": AR.ARM_TITLE[arm], "seed": s})
            n += 1
    log(f"registered {n} allpc_v1 rows; index rows now {len(RG.read_index())}")
    return n


def run(log=A.log):
    populations()
    headline()
    breakdown()
    per_issue_and_auc()
    windows_paired()
    sp = seed_spread()
    d = decide(sp)
    write_md()
    log(f"allpc report written; chosen {d['chosen']}")
    return d
