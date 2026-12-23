"""Stage 5a - Triage queue: fused risk for tickets that are already open.

Signal A (ticket text -> P(hardware root cause)) is fused with the device's telemetry risk.
The fusion method is the one selected by the fusion study (run_tuning.py, 16 methods compared
with grouped cross-validation); before tuning, it falls back to the architecture plan's
AUC-proportional rule. Tickets filed under a software/access category that both signals say is
hardware are flagged as likely misrouted.
"""

import json

import joblib
import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.features import features as F
from orion_ew.ticketside import fusion as FU
from orion_ew.explain import graph as G
from orion_ew.labels import labels as L
from orion_ew.explain import memory as MEM
from orion_ew.models import model as M
from orion_ew.common.config import module_settings as _cfg

HW_CATEGORIES = _cfg("ticketside", "triage")["HW_CATEGORIES"]


def attach_root_cause(q, store):
    """Mode B: ticket text + telemetry (window up to the ticket) when monitored; text only otherwise."""
    q["root_cause"], q["root_cause_conf"], q["root_cause_top3"], q["references"] = None, np.nan, "[]", "[]"
    if not C.MEMORY.exists():
        return
    mem = MEM.load()
    text = (q["short_description"].fillna("") + " " + q["description"].fillna("")).str.strip().to_numpy()
    tel = q["has_telemetry"].to_numpy()
    out = [None] * len(q)
    if tel.any():
        idx = np.flatnonzero(tel)
        ends = [F.to_day(t) for t in q.loc[idx, "opened_at"]]
        x, _ = F.feature_matrix(store, q.loc[idx, "host"].tolist(), ends, C.LOOKBACK - C.GAP)
        for j, r in zip(idx, mem.explain("B", x, text[idx])):
            out[j] = r
    if (~tel).any():
        idx = np.flatnonzero(~tel)
        for j, r in zip(idx, mem.explain("B", None, text[idx])):
            out[j] = r
    q["root_cause"] = [r["root_cause"] for r in out]
    q["root_cause_conf"] = [r["confidence"] for r in out]
    q["root_cause_top3"] = [json.dumps(r["top3"]) for r in out]
    q["references"] = [json.dumps(r["references"]) for r in out]


def load_fusion(card=None):
    if C.FUSION.exists():
        return joblib.load(C.FUSION)
    card = card or M.load_card()
    a = max(card["text_model"]["test_auc"] - 0.5, 0.01)
    t = max(card["targets"][M.PRIMARY]["auc"] - 0.5, 0.01)
    f = FU.FixedWeight(a / (a + t), "AUC-proportional weights (untuned)", "Architecture plan · Method A")
    return {"fusion": f, "name": f.name, "description": f.describe(), "tuned": False}


def run(store, log=print):
    log("[triage] fusing ticket text + device telemetry for open tickets")
    card, bundle = M.load_card(), M.load()
    pop = F.load_population()
    explainer = G.Explainer.load()
    inc = pd.read_parquet(C.INCIDENTS)
    q = inc[inc["state"].isin(C.ACTIVE_STATES)].copy().reset_index(drop=True)

    q["text_hw"] = L.text_hardware_proba(q)
    has = q["host"].fillna("").isin(store.index).to_numpy()
    q["has_telemetry"] = has
    q["telemetry_risk"] = np.nan
    q["pattern"] = None
    q["likely_fix"] = None
    if has.any():
        sub = q[has]
        ends = [F.to_day(t) for t in sub["opened_at"]]
        x, cov = F.feature_matrix(store, sub["host"].tolist(), ends, C.LOOKBACK - C.GAP)
        ok = cov >= C.MIN_COVERAGE // 2
        feat = pd.DataFrame(x, columns=C.FEATURE_COLS)
        xm = np.hstack([x, F.profile_codes(sub["host"], pd.read_parquet(C.DEVICES), ends)]) if C.PROFILE else x
        s = bundle["models"]["hw"].predict_proba(xm)[:, 1]
        idx = sub.index[ok]
        q.loc[idx, "telemetry_risk"] = s[ok]
        syms = G.symptom_lists(G.symptoms_frame(feat, pop["feature_quantiles"]))
        exs = [explainer.explain(sy) if k else None for sy, k in zip(syms, ok)]
        q.loc[sub.index, "pattern"] = [e["pattern"] if e else None for e in exs]
        q.loc[sub.index, "likely_fix"] = [e["likely_fix"] if e else None for e in exs]
        q.loc[sub.index[~ok], "has_telemetry"] = False

    fz = load_fusion(card)
    tel = q["telemetry_risk"]
    both = tel.notna().to_numpy()
    fused = q["text_hw"].to_numpy().copy()
    if both.any():
        fused[both] = fz["fusion"].score(q.loc[both, "text_hw"].to_numpy(), tel[both].to_numpy())
    q["fused_risk"] = np.clip(fused, 0, 1)
    soft = ~q["category"].fillna("").isin(HW_CATEGORIES)
    q["misrouted"] = soft & (q["text_hw"] >= 0.6) & (tel.fillna(0) >= 0.5)
    attach_root_cause(q, store)
    from orion_ew.ticketside.duplicates import open_groups   # B5: near-duplicate open tickets (text + 3 days + team + CI class)
    grp = open_groups(q["number"])[["number", "dup_group", "dup_group_size"]].drop_duplicates("number")
    q = q.merge(grp, on="number", how="left")
    q["dup_group"] = q["dup_group"].fillna(q["number"])
    q["dup_group_size"] = q["dup_group_size"].fillna(1).astype(int)
    q["age_days"] = (F.from_day(store.last_day) - q["opened_at"]).dt.days.clip(lower=0)
    q["signals"] = np.where(q["has_telemetry"], "Text + telemetry", "Text only")
    cols = ["number", "host", "opened_at", "age_days", "state", "priority", "category", "subcategory",
            "assignment_group", "short_description", "issue_type", "text_hw", "telemetry_risk",
            "fused_risk", "signals", "has_telemetry", "misrouted", "pattern", "likely_fix",
            "root_cause", "root_cause_conf", "root_cause_top3", "references", "dup_group", "dup_group_size"]
    out = q[cols].sort_values("fused_risk", ascending=False).reset_index(drop=True)
    for c in ("pattern", "likely_fix"):
        out[c] = out[c].astype("string")
    out.to_parquet(C.TRIAGE, index=False)
    log(f"  triage queue: {len(out):,} open tickets | {int(out['has_telemetry'].sum()):,} with telemetry | "
        f"{int(out['misrouted'].sum()):,} flagged as likely misrouted | fusion: {fz['name']} "
        f"({fz['description']})")
    return out
