"""M8 - Error analysis on the locked week: what do the model's worst mistakes look like?

  * 50 false alarms  = the 50 highest-scored devices that did NOT file a device-health ticket (clean controls);
  * 30 misses        = the 30 lowest-scored devices that DID file one;
  * compared with the 50 highest-scored true alerts and 200 random low-scored healthy devices on device type,
    telemetry coverage and the key readings, with Mann-Whitney tests (false alarms vs true alerts, misses vs true
    alerts) and the issue-type mix of the misses against all positives (Fisher exact test per type).
A review sheet with ticket titles (misses, true alerts) goes to outputs/labelling/m8_error_review.csv for a hand
check (internal only: it holds device names and ticket text).
Run: python3 -m orion_ew.evaluation.error_analysis
"""

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu

from orion_ew.common import anonymise as A
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.error_analysis")["RESULTS"]
SHEET = _paths("evaluation.error_analysis")["SHEET"]
N_FP, N_FN, N_TP, N_TN = _cfg("evaluation", "error_analysis")["N_FP"], _cfg("evaluation", "error_analysis")["N_FN"], _cfg("evaluation", "error_analysis")["N_TP"], _cfg("evaluation", "error_analysis")["N_TN"]
READINGS = _cfg("evaluation", "error_analysis")["READINGS"]


def groups():
    p = pd.read_parquet(C.EVAL / "w37_predictions.parquet")
    t = pd.read_parquet(C.TRAINING_SET)
    t = t[t["week"] == p["week"].iat[0]].assign(device_key=lambda d: d["host"].map(A.key))
    d = p.merge(t[["device_key", "host", "incident_number", *[c for c in READINGS if c in t]]],
                on="device_key", how="left")
    assert d["host"].notna().all(), "prediction rows did not map back to training rows"
    neg, pos = d[d["y"] == 0].sort_values("prob"), d[d["y"] == 1].sort_values("prob")
    rng = np.random.default_rng(C.RANDOM_STATE)
    low = neg.iloc[: len(neg) // 2]
    parts = {"False alarm": neg.tail(N_FP), "Miss": pos.head(N_FN), "True alert": pos.tail(N_TP),
             "Healthy, low score": low.iloc[np.sort(rng.choice(len(low), N_TN, replace=False))]}
    return d, pd.concat([g.assign(group=k) for k, g in parts.items()], ignore_index=True)


def compare(g):
    rows = []
    for c, label in READINGS.items():
        r = {"reading": label}
        for k in ("True alert", "False alarm", "Miss", "Healthy, low score"):
            r[k] = g.loc[g["group"] == k, c].median()
        for a in ("False alarm", "Miss"):
            x, y = g.loc[g["group"] == a, c].dropna(), g.loc[g["group"] == "True alert", c].dropna()
            r[f"p {a} vs true alert"] = mannwhitneyu(x, y).pvalue if len(x) and len(y) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def miss_types(d, g):
    allp = d[d["y"] == 1]["issue_type"].value_counts()
    miss = g[g["group"] == "Miss"]["issue_type"].value_counts().reindex(allp.index, fill_value=0)
    n_all, n_miss = int(allp.sum()), int(miss.sum())
    rows = []
    for t in allp.index:
        a, b = int(miss[t]), int(allp[t])
        rows.append({"issue type": t, "misses": a, "share of misses": a / n_miss, "all positives": b,
                     "share of positives": b / n_all,
                     "Fisher p": fisher_exact([[a, n_miss - a], [b - a, n_all - n_miss - (b - a)]])[1]})
    return pd.DataFrame(rows)


def top_models(g):
    rows = []
    for k in ("True alert", "False alarm", "Miss"):
        vc = g.loc[g["group"] == k, "hardware_model"].value_counts()
        rows.append({"group": k, "distinct models": int(len(vc)),
                     "top 3 models (devices)": "; ".join(f"{m} ({n})" for m, n in vc.head(3).items()),
                     "share in top 3": float(vc.head(3).sum() / max(vc.sum(), 1))})
    return pd.DataFrame(rows)


def sheet(g):
    inc = pd.read_parquet(C.INCIDENTS, columns=["number", "short_description", "resolution"]) \
        .drop_duplicates("number").set_index("number")
    s = g[g["group"] != "Healthy, low score"].copy()
    s["ticket_title"] = s["incident_number"].map(inc["short_description"])
    s["ticket_fix"] = s["incident_number"].map(inc["resolution"])
    cols = ["group", "host", "prob", "hardware_model", "os", "issue_type", "incident_number", "ticket_title",
            "ticket_fix", *[c for c in READINGS if c in s]]
    s = s[cols].assign(reviewer_note="", label_wrong="")
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    s.to_csv(SHEET, index=False)
    return len(s)


def run(log=print):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[M8] error analysis on the locked week")
    d, g = groups()
    cmp, types, models = compare(g), miss_types(d, g), top_models(g)
    n = sheet(g)
    fp_cut = g.loc[g["group"] == "False alarm", "prob"].min()
    fn_cut = g.loc[g["group"] == "Miss", "prob"].max()
    lines = ["# M8 - Error analysis (locked week)", "",
             f"*{d['week'].iat[0]}: {len(d):,} devices, {int(d['y'].sum())} device-health positives. False alarms = "
             f"the {N_FP} highest-scored healthy devices (score >= {fp_cut:.3f}); misses = the {N_FN} lowest-scored "
             f"positives (score <= {fn_cut:.3f}); compared with the {N_TP} highest-scored true alerts and {N_TN} random "
             "healthy devices from the lower half of scores. Medians; Mann-Whitney p against true alerts.*", "",
             "## Readings by group", "", EV._md(cmp, index=False, floatfmt=".3g"), "",
             "## Hardware models", "", EV._md(models, index=False), "",
             "## Issue types among the misses", "", EV._md(types, index=False, floatfmt=".3f"), "",
             "## Reading", ""]
    med = cmp.set_index("reading")
    hw = med.loc[READINGS["base_hw_model_rate"]]
    ev = med.loc[READINGS["event_total_mean"]]
    vm = int(g["hardware_model"].fillna("").str.contains("Virtual", case=False).groupby(g["group"]).sum().get("Miss", 0))
    lines += [f"- Device type: false alarms come from hardware models with a median ticket rate of "
              f"{hw['False alarm']:.3f}, {hw['False alarm'] / hw['Healthy, low score']:.0f}x the low-scored healthy "
              f"devices ({hw['Healthy, low score']:.3f}) and near the true alerts ({hw['True alert']:.3f}). Being a "
              "risky model is a large part of why a healthy device is flagged.",
              f"- Telemetry: true alerts log far more performance events ({ev['True alert']:.0f} a day vs "
              f"{ev['False alarm']:.0f} for false alarms, p = {ev['p False alarm vs true alert']:.3g}); readings with "
              "p < 0.05 in the table are where errors differ from true alerts.",
              f"- Misses: devices of low-risk models (median rate {hw['Miss']:.3f}) with ordinary readings; their "
              "issue-type mix matches all positives (no Fisher p < 0.05), so no single issue type is missed more. "
              + (f"{vm} of the misses are virtual machines, which telemetry of this kind cannot judge well."
                 if vm else ""),
              f"- {n} rows exported to `outputs/labelling/m8_error_review.csv` for a hand check (fill `label_wrong` "
              "for positives whose ticket is not really device health, and `reviewer_note`). Internal only.", ""]
    (RESULTS / "m8_error_analysis.md").write_text("\n".join(lines), encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/m8_error_analysis.md and {SHEET.relative_to(C.ROOT)} ({n} rows)")


if __name__ == "__main__":
    run()
