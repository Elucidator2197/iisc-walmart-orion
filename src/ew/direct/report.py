"""The direct_v1 tables from the registered runs (python -m ew.direct.report): reads the newest ok run of each experiment named in configs/experiments/direct_v1_report.yaml, measures them on the
validation Saturdays W32-W36 (intervals: 1,000 resamples of PCs) and writes CSVs and tables.md under reports/direct_v1/. Counts only: no PC, user or ticket identifier, no ticket text.
Table 1: tickets and hours named correctly in the top 3 and the top 1 (per issue and total, with and without the 15 bulk-closed Freezing tickets), the issue_b2 number beside each and the change.
Table 2: paired differences with intervals. Early warning: fleet flag, per-issue watchlists, split budget. ROC-AUC, average precision, Brier score. Top inputs. Quick check of two other algorithms.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yaml

from ew.core import paths
from ew.direct import config as CF
from ew.direct import measures as DM
from ew.direct import names as NM
from ew.direct import registry as RG
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as ST

RULES = ["rule a (training top 3)", "rule b (own last 3)", "rule c (random 3)"]
PC_TYPE_PREFIX = ("pf_model__", "pf_chassis__", "pf_mfr__", "pf_role__", "pf_os__", "pf_has_battery_reading")
QUICK_MARGIN = 0.02


def out_dir() -> Path:
    p = paths.get_reports_dir() / "direct_v1"
    p.mkdir(parents=True, exist_ok=True)
    return p


def report_config() -> Dict[str, Any]:
    return yaml.safe_load((CF.experiments_dir() / "direct_v1_report.yaml").read_text(encoding="utf-8"))


def n_(x) -> str:
    return f"{x:,.0f}" if pd.notna(x) else "n/a"


def ci(v, lo, hi) -> str:
    return f"{n_(v)} ({n_(lo)}-{n_(hi)})"


def signed(x, d: int = 0) -> str:
    return "n/a" if pd.isna(x) else f"{x:+,.{d}f}"


def md_table(df: pd.DataFrame, cols: Optional[List[str]] = None) -> str:
    cols = cols or list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(r[c]) else str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


class Suite:
    def __init__(self, log=CF.log):
        self.log = log
        self.cfg = report_config()
        self.w = DM.world(1)
        self.mult, self.codes = DM.boot_multiplicities(self.w)
        self.runs: Dict[str, Dict[str, Any]] = {}
        for exp in self.cfg["primary"] + self.cfg["quick_check"]:
            r = RG.latest(exp)
            if r is None:
                log(f"report: no ok run of {exp} in the registry (skipped)")
                continue
            d = RG.runs_root() / r["run_id"]
            sv = pd.read_parquet(d / "scores_validation.parquet")
            assert (sv["pc_key"].to_numpy() == self.w.rows_v["pc_key"].to_numpy()).all(), "scores do not line up with the validation rows"
            raw = sv[[f"raw_{i}" for i in range(8)]].to_numpy(float)
            cal = sv[[f"cal_{i}" for i in range(8)]].to_numpy(float)
            self.runs[exp] = {"row": r, "dir": d, "raw": raw, "cal": cal, "set": r["input_set"], "algo": __import__("json").loads(r["algorithm_json"])["classifier"]}
        self.hit: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
        for exp, r in self.runs.items():
            self.hit[exp] = DM.hits_of(self.w, r["cal"])
        self.rule_hit = DM.rule_hits(self.w)

    def label(self, exp: str) -> str:
        r = self.runs[exp]
        if exp in self.cfg["primary"]:
            return r["set"]
        return f"{r['set']} {r['algo'].replace('_', ' ')} (default)"

    def primary(self) -> List[str]:
        return [e for e in self.cfg["primary"] if e in self.runs]

    # ---------------------------------------------------------------- Table 1
    def table1(self) -> pd.DataFrame:
        parts = []
        for e in self.primary():
            h3, h1 = self.hit[e]
            parts.append(DM.table1(self.w, self.label(e), h3, h1, {"input_set": self.runs[e]["set"], "run_id": self.runs[e]["row"]["run_id"]}))
        for n, (h3, h1) in self.rule_hit.items():
            parts.append(DM.table1(self.w, n, h3, h1, {"input_set": "rule", "run_id": ""}))
        return pd.concat(parts, ignore_index=True)

    def table1_wide(self, t1: pd.DataFrame) -> pd.DataFrame:
        b2 = pd.read_csv(paths.get_reports_dir() / "issue_b2" / "table2_named_correctly.csv")
        rows = []
        for (m, scope, issue), g in t1.groupby(["method", "scope", "issue"], sort=False):
            d = {x.group: x for x in g.itertuples()}
            rec = {"method": m, "scope": scope, "issue": issue, "scorable_tickets": d["scorable"].tickets, "scorable_hours": d["scorable"].hours,
                   "top3_tickets": d["top3"].tickets, "top3_tickets_lo": d["top3"].tickets_lo, "top3_tickets_hi": d["top3"].tickets_hi, "top3_hours": d["top3"].hours, "top3_hours_lo": d["top3"].hours_lo,
                   "top3_hours_hi": d["top3"].hours_hi, "top1_tickets": d["top1"].tickets, "top1_tickets_lo": d["top1"].tickets_lo, "top1_tickets_hi": d["top1"].tickets_hi, "top1_hours": d["top1"].hours,
                   "top1_hours_lo": d["top1"].hours_lo, "top1_hours_hi": d["top1"].hours_hi}
            bm = f"{m} XGBoost" if m in ("A1", "A2", "A3", "A3_noNEW", "A4") else (m if m in RULES else None)
            if bm is not None:
                x = b2[(b2["method"] == bm) & (b2["scope"] == scope) & (b2["issue"] == issue)]
                for grp in ("top3", "top1"):
                    y = x[x["group"] == grp]
                    if len(y):
                        rec[f"b2_{grp}_tickets"], rec[f"b2_{grp}_hours"] = float(y["tickets"].iloc[0]), float(y["hours"].iloc[0])
                        rec[f"change_{grp}_tickets"], rec[f"change_{grp}_hours"] = rec[f"{grp}_tickets"] - rec[f"b2_{grp}_tickets"], rec[f"{grp}_hours"] - rec[f"b2_{grp}_hours"]
                y = x[x["group"] == "scorable"]
                if len(y):
                    rec["b2_scorable_tickets"], rec["b2_scorable_hours"] = float(y["tickets"].iloc[0]), float(y["hours"].iloc[0])
            rows.append(rec)
        return pd.DataFrame(rows)

    # ---------------------------------------------------------------- Table 2
    def table2(self) -> pd.DataFrame:
        by_set = {self.runs[e]["set"]: self.hit[e] for e in self.primary()}
        parts = []
        for a, b in self.cfg["contrasts"]:
            if a in by_set and b in by_set:
                parts.append(DM.table2(self.w, a, b, by_set[a], by_set[b]))
        return pd.concat(parts, ignore_index=True)

    # ---------------------------------------------------------------- early warning
    def early_warning(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        tr = ST.fv()
        from ew.frame_v3b import tickets as TK
        trn = TK.block_tickets(self.w.P, "train", self.w.order)
        train_fit = np.array([float(trn[f"t{i}"].sum()) for i in range(len(ST.targets()))])
        fl, wl, sp, spi = [], [], [], []
        for e in self.primary():
            r = self.runs[e]
            meta = {"arm": r["set"], "algo": r["algo"]}
            fl.append(DM.fleet_flag(self.w, self.label(e), r["cal"], meta))
            wl.append(DM.watchlists(self.w, self.label(e), r["cal"], meta))
            row, per = DM.split_budget(self.w, self.label(e), r["cal"], train_fit, meta)
            sp.append(pd.DataFrame([row]))
            spi.append(per)
        fl.append(DM.fleet_flag_rules(self.w))
        wl.append(DM.watchlists_rules(self.w))
        return pd.concat(fl, ignore_index=True), pd.concat(wl, ignore_index=True), pd.concat(sp, ignore_index=True), pd.concat(spi, ignore_index=True)

    # ---------------------------------------------------------------- ROC-AUC, AP, Brier
    def roc_ap_brier(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        roc, rel, bri = [], [], []
        for e in self.primary():
            r = self.runs[e]
            meta = {"arm": r["set"], "algo": r["algo"]}
            roc.append(DM.roc_ap(self.w, self.label(e), r["raw"], meta, self.mult, self.codes))
            a, b = DM.brier(self.w, self.label(e), r["cal"], meta)
            rel.append(a), bri.append(b)
            self.log(f"ROC-AUC and average precision done for {self.label(e)}")
        return pd.concat(roc, ignore_index=True), pd.concat(rel, ignore_index=True), pd.concat(bri, ignore_index=True)

    # ---------------------------------------------------------------- top inputs
    def top_inputs(self, set_name: str) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
        e = next((x for x in self.primary() if self.runs[x]["set"] == set_name), None)
        if e is None:
            return pd.DataFrame(), pd.DataFrame(), {}
        imp = pd.read_csv(self.runs[e]["dir"] / "importance.csv")
        imp["share"] = imp["gain"] / imp.groupby("issue")["gain"].transform("sum")
        agg = imp.groupby("input")["share"].agg(["mean", "max"]).reset_index().rename(columns={"mean": "mean_gain_share_over_8_issues", "max": "largest_gain_share_in_one_issue"})
        top_issue = imp.loc[imp.groupby("input")["share"].idxmax()][["input", "issue"]].rename(columns={"issue": "issue_where_largest"})
        agg = agg.merge(top_issue, on="input").sort_values("mean_gain_share_over_8_issues", ascending=False).reset_index(drop=True)
        agg["rank"] = np.arange(1, len(agg) + 1)
        agg["plain_meaning"] = agg["input"].map(NM.describe)
        agg["input_set"] = set_name
        per = (imp.sort_values(["issue", "share"], ascending=[True, False]).groupby("issue").head(3)).copy()
        per["plain_meaning"] = per["input"].map(NM.describe)
        per["rank_in_issue"] = per.groupby("issue").cumcount() + 1
        per["input_set"] = set_name
        wifi = imp[imp["issue"] == "Wi-Fi"].copy()
        pc_type = wifi["input"].str.startswith(PC_TYPE_PREFIX)
        top5 = wifi.sort_values("share", ascending=False).head(10)
        info = {"wifi_gain_share_on_pc_type_inputs": float(wifi.loc[pc_type, "share"].sum()), "wifi_top10_pc_type": int(top5["input"].str.startswith(PC_TYPE_PREFIX).sum()),
                "wifi_top_input": top5["input"].iloc[0], "wifi_top_share": float(top5["share"].iloc[0]),
                "other_issues_gain_share_on_pc_type_inputs": float(imp[(imp["issue"] != "Wi-Fi") & imp["input"].str.startswith(PC_TYPE_PREFIX)].groupby("issue")["share"].sum().mean()),
                "wifi_gain_share_by_issue": {i: float(imp[(imp["issue"] == i) & imp["input"].str.startswith(PC_TYPE_PREFIX)]["share"].sum()) for i in imp["issue"].unique()}}
        return agg, per, info

    # ---------------------------------------------------------------- quick check
    def quick_check(self) -> pd.DataFrame:
        rows = []
        for e in self.cfg["quick_check"]:
            if e not in self.runs:
                continue
            r = self.runs[e]
            base_e = next((x for x in self.primary() if self.runs[x]["set"] == r["set"]), None)
            h3, h1 = self.hit[e]
            b3, b1 = self.hit[base_e]
            Hh = np.where(np.isnan(self.w.ctx.H), 0.0, self.w.ctx.H)
            rows.append({"input_set": r["set"], "algorithm": r["algo"], "setting": "library default (class weight balanced)", "top3_tickets": int(h3.sum()), "top1_tickets": int(h1.sum()),
                         "top3_hours": float(Hh[h3].sum()), "xgboost_top3_tickets": int(b3.sum()), "xgboost_top1_tickets": int(b1.sum()), "xgboost_top3_hours": float(Hh[b3].sum()),
                         "top3_difference_tickets": int(h3.sum() - b3.sum()), "top3_difference_relative": float((h3.sum() - b3.sum()) / b3.sum()),
                         "top3_difference_points_of_scorable": float((h3.sum() - b3.sum()) / self.w.ctx.has_row.sum()), "more_than_2_percent_better": bool((h3.sum() - b3.sum()) / b3.sum() > QUICK_MARGIN),
                         "run_id": r["row"]["run_id"], "fit_seconds": float(r["row"]["fit_seconds"])})
        return pd.DataFrame(rows)


def run(log=CF.log) -> Dict[str, Any]:
    t0 = time.time()
    S = Suite(log)
    od = out_dir()
    res: Dict[str, Any] = {}
    log(f"report: {len(S.runs)} registered runs; {int(S.w.ctx.has_row.sum())} scorable validation tickets of {len(S.w.ctx.t)}")
    t1 = S.table1()
    t1.to_csv(od / "table1_named_correctly_long.csv", index=False)
    t1w = S.table1_wide(t1)
    t1w.to_csv(od / "table1_named_correctly.csv", index=False)
    t2 = S.table2()
    t2.to_csv(od / "table2_paired_differences.csv", index=False)
    fl, wl, sp, spi = S.early_warning()
    fl.to_csv(od / "early_warning_fleet_flag.csv", index=False)
    wl.to_csv(od / "early_warning_watchlists.csv", index=False)
    sp.to_csv(od / "early_warning_split_budget.csv", index=False)
    spi.to_csv(od / "early_warning_split_budget_by_issue.csv", index=False)
    log("report: tables 1 and 2 and early warning written")
    roc, rel, bri = S.roc_ap_brier()
    roc.to_csv(od / "roc_auc_average_precision.csv", index=False)
    rel.to_csv(od / "calibration_reliability.csv", index=False)
    bri.to_csv(od / "calibration_brier.csv", index=False)
    info = {}
    for s in S.cfg["scores_saved_for_later_steps"]:
        agg, per, inf = S.top_inputs(s)
        if len(agg):
            agg.to_csv(od / f"top_inputs_{s}.csv", index=False)
            per.to_csv(od / f"top3_inputs_per_issue_{s}.csv", index=False)
        info[s] = inf
    qc = S.quick_check()
    qc.to_csv(od / "quick_check_other_algorithms.csv", index=False)
    # validation scores kept for later steps (results/direct_v1/scores/): per PC per Saturday, raw and calibrated, labels and weights
    sd = paths.get_results_dir("direct_v1") / "scores"
    sd.mkdir(parents=True, exist_ok=True)
    for exp in S.primary():
        if S.runs[exp]["set"] in S.cfg["scores_saved_for_later_steps"]:
            shutil.copy2(S.runs[exp]["dir"] / "scores_validation.parquet", sd / f"validation_scores_{S.runs[exp]['set']}.parquet")
            shutil.copy2(S.runs[exp]["dir"] / "scores_oof.parquet", sd / f"oof_scores_{S.runs[exp]['set']}.parquet")
            shutil.copy2(S.runs[exp]["dir"] / "isotonic.json", sd / f"isotonic_{S.runs[exp]['set']}.json")
    RG.write_json(od / "wifi_and_pc_type_inputs.json", info)
    idx = RG.read_index()
    idx[idx["experiment"].astype(str).str.startswith("direct_v1")].to_csv(od / "run_index_direct_v1.csv", index=False)
    res.update(S=S, t1=t1, t1w=t1w, t2=t2, fl=fl, wl=wl, sp=sp, spi=spi, roc=roc, bri=bri, qc=qc, info=info)
    log(f"report: done in {time.time() - t0:.0f} s; files in reports/direct_v1/")
    return res


if __name__ == "__main__":
    run()
