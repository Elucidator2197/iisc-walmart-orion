#!/usr/bin/env python3
"""D10 (exclude virtual machines) and D11 (other-ticket devices as negatives): before/after on the same test rows.

Four training settings x the protocol folds (W35 -> W36, W36 -> W35 selection; W35+W36 -> W37 locked, report only).
Every setting is scored on the SAME test rows: the D10+D11 population (VMs out, device-health devices at their first
device-health ticket), split three ways:
  E1 device-health vs clean controls     (the metric reported so far)
  E2 device-health vs other-ticket devices (M3: where the model was weak)
  E3 device-health vs everyone, fleet-weighted PR-AUC (controls stand for the no-ticket fleet, others for themselves)
Writes outputs/thesis/results/d10_d11_negatives.{md,json}.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.models import model as M  # noqa: E402
from orion_ew.evaluation.ablation import selection_folds  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

SETTINGS = _cfg("scripts", "d10_d11_study")["SETTINGS"]
OUT = _paths("scripts.d10_d11_study")["OUT"]


def build(vm_out, other_neg, stores, inc, dev):
    C.EXCLUDE_VIRTUAL, C.OTHER_TICKETS_AS_NEGATIVES = vm_out, other_neg
    if vm_out not in stores:
        stores[vm_out] = F.TelemetryStore()
    tr = F.build_training_set(stores[vm_out], inc, dev, None, lambda *a: None, write=False)
    tr = tr[tr["source"] != "feedback"].reset_index(drop=True)
    return M.target_frame(tr, "hw")[0]


def main():
    inc, dev = pd.read_parquet(C.INCIDENTS), pd.read_parquet(C.DEVICES)
    stores = {}
    frames = {name: build(*flags, stores, inc, dev) for name, flags in SETTINGS.items()}
    test = frames["D10 + D11"]
    folds, locked = selection_folds(test)
    clean_hosts = set(dev.loc[dev["pool"] == "control_pull", "host"]) - set(inc["host"])
    share = (test["label_any"] == 0).sum() / len(clean_hosts)   # eligible share of the clean control pull
    rows = []
    for fname, _, te in folds:
        tw = test.loc[te, "week"].iat[0]
        t = test[te]
        y, other = t["label_hw"].to_numpy(), ((t["label_any"] == 1) & (t["label_hw"] == 0)).to_numpy()
        ctrl = t["label_any"].to_numpy() == 0
        w = np.where(ctrl, C.FLEET_NO_TICKET_DEVICES * share / ctrl.sum(), 1.0)
        for name, df in frames.items():
            trm = (df["week"].isin([w_ for w_ in fname.split(" -> ")[0].split("+")])).to_numpy()
            trm &= ~df["host"].isin(t["host"]).to_numpy()   # control weeks differ by setting: no test host trains
            mdl = M.fit(M.model_x(df[trm]), df.loc[trm, "label_hw"].to_numpy())
            s = mdl.predict_proba(M.model_x(t))[:, 1]
            e1, e2 = (y == 1) | ctrl, (y == 1) | other
            rows.append({"fold": fname, "test_week": tw, "setting": name,
                         "train_rows": int(trm.sum()), "train_pos": int(df.loc[trm, "label_hw"].sum()),
                         "E1_auc_vs_controls": roc_auc_score(y[e1], s[e1]),
                         "E2_auc_vs_other_tickets": roc_auc_score(y[e2], s[e2]),
                         "E3_auc_vs_all": roc_auc_score(y, s),
                         "E3_fleet_pr_auc": average_precision_score(y, s, sample_weight=w),
                         "E3_top50_fleet_precision": float(_top_fleet_precision(y, s, w, 50 * 7))})
            print(rows[-1]["fold"], name, {k: round(v, 3) for k, v in rows[-1].items() if k.startswith("E")})
    r = pd.DataFrame(rows)
    write(r, locked, test)


def _top_fleet_precision(y, s, w, k):
    o = np.argsort(-s, kind="mergesort")
    cw = np.cumsum(w[o])
    i = min(int(np.searchsorted(cw, k)), len(cw) - 1)
    return (w[o] * y[o])[: i + 1].sum() / cw[i]


def write(r, locked, test):
    OUT.mkdir(parents=True, exist_ok=True)
    metrics = [c for c in r.columns if c.startswith("E")]
    sel = r[r["test_week"] != locked]
    base = "current (VMs in, controls only)"
    gain = {}
    for name in r["setting"].unique():
        g = {}
        for m in metrics:
            d = (sel[sel["setting"] == name].set_index("fold")[m] - sel[sel["setting"] == base].set_index("fold")[m])
            g[m] = {"mean": float(d.mean()), "both_better": bool((d > 0).all())}
        gain[name] = g
    lines = ["# D10 + D11 - exclude virtual machines, add other-ticket devices as negatives", "",
             "*Same test rows for every setting: VMs out, device-health devices at their first device-health "
             f"ticket. {int(test['label_hw'].sum())} device-health, {int(((test['label_any'] == 1) & (test['label_hw'] == 0)).sum())} "
             f"other-ticket, {int((test['label_any'] == 0).sum())} clean-control rows. Model: production "
             f"{C.PREDICTOR['algorithm']} "
             "(raw score; ranking only). E3 fleet weights: each clean control = the eligible no-ticket fleet / "
             "controls in the week; each other-ticket device = 1. Top-50 = 50 alerts a day for 7 days, fleet scale.*", "",
             "## All folds", "", EV._md(r.round(4), index=False), "",
             f"## Gain vs current on the selection folds (locked {locked} is report only)", ""]
    for name, g in gain.items():
        if name == base:
            continue
        lines.append(f"- **{name}**: " + "; ".join(
            f"{m} {v['mean']:+.3f}{' (both folds)' if v['both_better'] else ''}" for m, v in g.items()))
    (OUT / "d10_d11_negatives.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "d10_d11_negatives.json").write_text(json.dumps({"rows": r.to_dict("records"), "gain": gain}, indent=2))
    print("\n".join(lines[-len(gain):]))


if __name__ == "__main__":
    main()
