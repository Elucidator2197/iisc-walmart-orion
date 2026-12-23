"""Tables of the Mac measures (step 5): every method on the Mac validation tickets, per issue, with paired intervals against the baselines. Written to reports/mac_v1/ (counts, hours and names of issues only)."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import models as MD
from ew.improve.i8_mac import settings as S
from ew.improve.i8_mac import world as WD

METHODS = [("rule_b", "rule b (own last 3)"), ("hardware", "hardware-model list"), ("arm_A1", FR.ARM_TITLE["A1"]), ("arm_A2", FR.ARM_TITLE["A2"]), ("arm_B2", FR.ARM_TITLE["B2"]),
           ("arm_A3r_mac", FR.ARM_TITLE["A3r_mac"]), ("arm_A4_mac", FR.ARM_TITLE["A4_mac"]),
           ("pooled_mac", "pooled model (Windows + Mac rows, is_mac flag)")]


def load_all(W: WD.MacWorld) -> Dict[str, MD.Eval]:
    return {k: MD.load_eval(W, k, name) for k, name in METHODS}


def fmt_ci(v, lo, hi):
    return f"{v:,.0f} [{lo:,.0f}, {hi:,.0f}]"


def headline(W: WD.MacWorld, evs: Dict[str, MD.Eval], main_of: Dict[str, str]) -> pd.DataFrame:
    """One row per method: scorable tickets, top-3 / top-1 (tickets, hours), main list at 0.25 / 1 / 5% and fleet list (tickets, hours), mean ROC-AUC and AP over the measured issues."""
    rows = []
    for k, name in METHODS:
        e = evs[k]
        main = e.lists
        sm = W.summary(main)
        sf = W.summary(e.fleet)
        rec: Dict[str, Any] = {"method": name, "key": k, "scorable_tickets": sm["scorable_tickets"], "scorable_hours": round(sm["scorable_hours"], 0)}
        for m in ("h3", "h1"):
            rec[f"{m}_tickets"], rec[f"{m}_tickets_lo"], rec[f"{m}_tickets_hi"] = sm[f"{m}_tickets"], sm[f"{m}_tickets_lo"], sm[f"{m}_tickets_hi"]
            rec[f"{m}_hours"], rec[f"{m}_hours_lo"], rec[f"{m}_hours_hi"] = sm[f"{m}_hours"], sm[f"{m}_hours_lo"], sm[f"{m}_hours_hi"]
        for m in ("c025", "c1", "c5"):
            for nm, s in (("main", sm), ("fleet", sf)):
                for u in ("tickets", "hours"):
                    rec[f"{nm}_{m}_{u}"], rec[f"{nm}_{m}_{u}_lo"], rec[f"{nm}_{m}_{u}_hi"] = s[f"{m}_{u}"], s[f"{m}_{u}_lo"], s[f"{m}_{u}_hi"]
        if e.raw is not None:
            a = W.auc_ap(e.raw)
            a = a[a["issue"].isin([S.SHORT[i] for i in S.MEASURED])]
            rec["roc_auc_measured_mean"], rec["average_precision_measured_mean"] = float(a["roc_auc"].mean()), float(a["average_precision"].mean())
        rows.append(rec)
    return pd.DataFrame(rows)


def paired_table(W: WD.MacWorld, evs: Dict[str, MD.Eval], pairs: List[tuple]) -> pd.DataFrame:
    rows = []
    for a, b in pairs:
        for lst, va, vb in (("main list", evs[a].lists, evs[b].lists), ("fleet list", evs[a].fleet, evs[b].fleet)):
            p = W.paired(va, vb)
            rec = {"a": evs[a].name, "b": evs[b].name, "list": lst}
            for m in ("h3", "h1", "c025", "c1", "c5"):
                for u in ("tickets", "hours"):
                    rec[f"{m}_{u}_diff"], rec[f"{m}_{u}_lo"], rec[f"{m}_{u}_hi"] = p[f"{m}_{u}_diff"], p[f"{m}_{u}_diff_lo"], p[f"{m}_{u}_diff_hi"]
            rows.append(rec)
    return pd.DataFrame(rows)


def per_issue_table(W: WD.MacWorld, evs: Dict[str, MD.Eval]) -> pd.DataFrame:
    out = []
    for k, name in METHODS:
        e = evs[k]
        t = W.per_issue_counts(e.lists)
        t.insert(0, "method", name)
        if e.raw is not None:
            a = W.auc_ap(e.raw)
            t["roc_auc"], t["average_precision"] = a["roc_auc"].to_numpy(), a["average_precision"].to_numpy()
            t["validation_positive_rows"] = a["positive_rows"].to_numpy()
        out.append(t)
    return pd.concat(out, ignore_index=True)


def run(log=S.log):
    W = MD.world()
    evs = load_all(W)
    chosen = json.loads((S.report_dir() / "chosen_arm.json").read_text())["chosen"]
    od = S.report_dir()
    h = headline(W, evs, {})
    h.to_csv(od / "table_mac_headline.csv", index=False)
    ch = f"arm_{chosen}"
    pairs = [(ch, "arm_B2"), (ch, "rule_b"), (ch, "hardware"), ("hardware", "arm_B2"), ("arm_B2", "rule_b"), ("pooled_mac", ch), ("pooled_mac", "arm_B2"), ("pooled_mac", "hardware"), ("pooled_mac", "arm_A4_mac")]
    for arm in ("A1", "A2", "A3r_mac", "A4_mac"):
        if f"arm_{arm}" != ch:
            pairs.append((f"arm_{arm}", "arm_B2"))
    pt = paired_table(W, evs, pairs)
    pt.to_csv(od / "table_mac_paired.csv", index=False)
    pi = per_issue_table(W, evs)
    pi.to_csv(od / "table_mac_per_issue.csv", index=False)
    log("Mac tables written")
    return h, pt, pi
