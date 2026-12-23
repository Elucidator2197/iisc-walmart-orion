#!/usr/bin/env python3
"""Fill the explanation columns of the v5 alert list (step 3 of 23 Oct). Reads the frozen v5 model and the saved alert
list; writes reports/v5/alerts.parquet (+ a dated copy) and reports/v5/shap_alerts.parquet only. Nothing is retrained.

  python3 scripts/v5_alert_explanations.py [--run DIR]

* Reasons: Shapley values of the frozen v5 model per alert (explain.shapley: permutation sampling over the 15 signal
  groups, background = healthy v5 training PCs), for every alert above Normal (as v4). The top 3 positive groups are
  written in plain words (`reasons`) and in the dashboard's driver format (`drivers`: label, value now, healthy range
  of the v5 training fleet, level or trend); the per-group values go to reports/v5/shap_alerts.parquet (v4 format).
* Issue and likely fix: the v4 rule (P3) - "Disk / Storage" and "Disk cleanup" only when the disk is >= DISK_FULL_PCT
  used, else Unknown; the recommended action from serving.predict.
* Knowledge-graph pattern: symptoms against the v5 healthy fleet's quantiles, matched with the v4 graph's patterns
  that held on an unseen week (Explainer.load(replicated_only=True); the v5 graph is case-based and has no patterns).
* Also fills what the daily scorer left empty: evidence readings (it looked for `disk_pct__last`; the inputs are named
  `disk_pct_last`), symptoms, ticket status from the v5 tickets.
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
from orion_ew.explain import graph as G  # noqa: E402
from orion_ew.explain import shapley as SH  # noqa: E402
from orion_ew.explain.importance import groups  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402
from orion_ew.serving import predict as P  # noqa: E402

REPORTS, MODELS = SP.outputs()["reports"], SP.outputs()["models"]      # variant folders (ORION_VARIANT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_alert_explanations"))
    run = Path(ap.parse_args().run)
    run.mkdir(parents=True, exist_ok=True)
    cur = json.loads((MODELS / "CURRENT.json").read_text())["folder"]
    bundle = joblib.load(MODELS / cur / "model.joblib")
    cols, t = bundle["feature_cols"], bundle["settings"]
    al = pd.read_parquet(REPORTS / "alerts.parquet")
    end = pd.Timestamp(al["window_end"].iloc[0])
    # features of every alert row, same window as the daily scorer
    tel = ST.telemetry_v5(None, ("main",))
    tel["date"] = pd.to_datetime(tel["date"])
    store = F.TelemetryStore(tel)
    hosts = al["host"].tolist()
    x, _ = F.feature_matrix(store, hosts, [F.to_day(end)] * len(hosts), t["window"]["lookback"] - C.GAP)
    feat = pd.DataFrame(x, columns=C.FEATURE_COLS)
    if [c for c in cols if c not in feat]:
        sys.exit("the frozen model uses input groups beyond the 135 telemetry inputs; not handled here")
    # healthy v5 training PCs: background for Shapley and the fleet's normal ranges
    tr, _ = V5.build(lookback=t["window"]["lookback"], min_coverage=t["window"]["min_coverage"], include_test=False,
                     log=lambda *x: None)
    healthy = tr[tr["label_any"] == 0]
    q = F.feature_quantiles(healthy)
    bg = healthy.sample(min(SH.N_BACKGROUND, len(healthy)), random_state=C.RANDOM_STATE)[cols].to_numpy(float)
    f = lambda z: bundle["model"].predict_proba(z)[:, 1]              # noqa: E731
    grp = groups(cols, "metric")
    flagged = np.flatnonzero((al["tier"] != "Normal").to_numpy())
    phi, se, fx, base = SH.shapley(f, feat.iloc[flagged][cols].to_numpy(float), bg, grp)
    names = list(grp)
    phi, se = np.asarray(phi, float), np.asarray(se, float)
    reasons, drivers = [""] * len(al), ["[]"] * len(al)
    shap_rows = []
    for k, i in enumerate(flagged):
        p = pd.Series(phi[k], index=names)
        shap_rows.append({"host": al.at[i, "host"], **p.to_dict(), "background_risk": float(np.mean(base))})
        top = p[p > 0].sort_values(ascending=False).head(3)
        rd, rt = [], []
        for m, v in top.items():
            label, unit = C.METRIC_LABELS[m]
            lvl, last, slope = feat.at[i, f"{m}_mean"], feat.at[i, f"{m}_last"], feat.at[i, f"{m}_slope"]
            lo, hi = q[f"{m}_mean"]["10"], q[f"{m}_mean"]["90"]
            ts = q[f"{m}_slope"]
            z_l = (lvl - q[f"{m}_mean"]["50"]) / ((hi - lo) or 1)
            z_t = ((slope or 0) - ts["50"]) / ((ts["90"] - ts["10"]) or 1)
            kind = "trend" if abs(z_t) > abs(z_l) else "level"
            word = ("falling" if (slope or 0) < 0 else "rising") if kind == "trend" else \
                ("low" if lvl < q[f"{m}_mean"]["50"] else "high")
            if pd.isna(lvl):
                word, kind = "missing", "missing"                  # no readings in the window: the gap itself scores
            u = f" {unit}" if unit else ""
            now = "no reading on the last day" if pd.isna(last) else f"{last:.1f}{u} on the last day"
            avg = "no readings" if pd.isna(lvl) else f"{lvl:.1f}{u} on average"
            rt.append(f"{label} {word}: {avg} over the window, {now} (healthy fleet average {lo:.1f}-{hi:.1f}{u}) "
                      f"adds {v * 100:+.1f} risk points")
            rd.append({"metric": m, "label": label, "unit": unit, "score": float(v), "value": float(last), "mean": float(lvl),
                       "slope": float(slope or 0), "normal_low": float(lo), "normal_high": float(hi), "kind": kind})
        reasons[i] = "; ".join(rt)
        drivers[i] = json.dumps(rd)
    al["reasons"] = reasons
    al["drivers"] = drivers
    # issue / fix (v4 rule P3), action
    for e in P.EVIDENCE:
        if e in feat:
            al[e] = feat[e].to_numpy()
    disk = al["disk_pct_last"].fillna(0).to_numpy() >= C.DISK_FULL_PCT
    al["likely_issue"] = np.where(disk, "Disk / Storage", "Unknown")
    al["likely_fix"] = np.where(disk, "Disk cleanup", "Unknown")
    al["action"] = [P.recommended_action(fx_, is_) for fx_, is_ in zip(al["likely_fix"], al["likely_issue"])]
    # symptoms and knowledge-graph patterns
    sym = G.symptom_lists(G.symptoms_frame(feat, q))
    ex = G.Explainer.load(replicated_only=True)
    pats = [ex.explain(s) for s in sym]
    al["symptoms"] = [[G.CATALOG[s]["label"] for s in sl] for sl in sym]
    al["symptom_ids"] = [list(sl) for sl in sym]
    al["n_symptoms"] = [len(sl) for sl in sym]
    for c in ("pattern", "pattern_lift", "pattern_support", "pattern_rate"):
        al[c] = [p_[c] for p_ in pats]
    al["pattern_issue"] = [p_["likely_issue"] for p_ in pats]
    al["pattern_fix"] = [p_["likely_fix"] for p_ in pats]
    # ticket status from the v5 tickets (as v4's predict)
    inc = ST.tickets_v5()
    st = P.ticket_status(inc[inc["host"] != ""], end)
    al["status"] = [st.at[h, "status"] if h in st.index else "No ticket" for h in al["host"]]
    al["open_ticket"] = [None if h not in st.index or pd.isna(st.at[h, "open_ticket"]) else str(st.at[h, "open_ticket"])
                         for h in al["host"]]
    al["last_ticket"] = [st.at[h, "last_ticket"] if h in st.index else pd.NaT for h in al["host"]]
    al["tickets_in_window"] = [int(st.at[h, "tickets"]) if h in st.index else 0 for h in al["host"]]
    al["in_training"] = al["host"].isin(set(tr["host"]))
    al.to_parquet(REPORTS / "alerts.parquet", index=False)
    al.to_parquet(REPORTS / "daily" / f"alerts_{end:%Y-%m-%d}_explained.parquet", index=False)
    pd.DataFrame(shap_rows).to_parquet(REPORTS / "shap_alerts.parquet", index=False)
    fl = al.iloc[flagged]
    summ = {"window_end": str(end.date()), "alerts_explained": int(len(flagged)),
            "with_reasons": int((fl["reasons"] != "").sum()), "with_pattern": int(fl["pattern"].notna().sum()),
            "disk_issue": int((fl["likely_issue"] == "Disk / Storage").sum()),
            "shapley_mean_se": float(np.mean(se)), "background_risk": float(np.mean(base)),
            "most_common_top_reason": pd.Series([json.loads(d)[0]["label"] for d in fl["drivers"] if d != "[]"])
            .value_counts().head(5).to_dict()}
    (run / "alert_explanations.json").write_text(json.dumps(summ, indent=1, default=str))
    print(summ)
    print(fl[["rank", "tier", "risk", "reasons", "likely_issue", "pattern"]].head(5).to_string()[:2500])


if __name__ == "__main__":
    main()
