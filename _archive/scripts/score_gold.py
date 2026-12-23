#!/usr/bin/env python3
"""Score the gold labels: old vs v4 device-health rule (outputs/labelling/GOLD_PROTOCOL.md).

Reads gold_sample.csv (rater 1), gold_second_rater.csv (rater 2), gold_key.csv (hidden rule outputs) and
gold_strata.json (stratum sizes). Y = device health, N = not; Unsure and blanks are left out and counted.
Per rule: stratum-weighted precision, recall and F1 against rater 1 (weight N_h / n_h), 95% CIs from a stratified
bootstrap (resample within strata, 2,000 times, seed 42), the CI of the F1 difference (old - v4), Cohen's kappa
between the raters, and the protocol decision: switch away from v4 only if old F1 > v4 F1 AND the difference CI
excludes 0. Writes outputs/thesis/results/gold_labels.md (+ .json). Does nothing until rater 1 has labels.
Usage: python3 scripts/score_gold.py [--dir outputs/labelling] [--out outputs/thesis/results/gold_labels.md]
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.evaluation.evaluation import _md  # noqa: E402
from orion_ew.common.config import module_settings as _cfg  # noqa: E402

N_BOOT, SEED, KAPPA_MIN = _cfg("scripts", "score_gold")["N_BOOT"], _cfg("scripts", "score_gold")["SEED"], _cfg("scripts", "score_gold")["KAPPA_MIN"]
RULES = _cfg("scripts", "score_gold")["RULES"]


def norm(v):
    s = str(v).strip().lower() if isinstance(v, str) else ""
    return {"y": "Y", "yes": "Y", "n": "N", "no": "N", "unsure": "Unsure", "u": "Unsure", "?": "Unsure"}.get(s, "")


def prf(y, p, w):
    tp, fp, fn = (w * y * p).sum(), (w * (1 - y) * p).sum(), (w * y * (1 - p)).sum()
    prec = tp / (tp + fp) if tp + fp else np.nan
    rec = tp / (tp + fn) if tp + fn else np.nan
    f1 = 2 * prec * rec / (prec + rec) if prec + rec and not np.isnan(prec + rec) else np.nan
    return prec, rec, f1


def estimate(df, sizes):
    """{rule: (precision, recall, F1)} with weights N_h / n_h over the labelled rows."""
    n = df.groupby("stratum").size()
    w = df["stratum"].map(lambda s: sizes[s] / n[s]).to_numpy(float)
    y = df["y"].to_numpy(float)
    return {r: prf(y, df[c].to_numpy(float), w) for r, c in RULES.items()}, float((w * y).sum() / w.sum())


def bootstrap(df, sizes):
    rng = np.random.default_rng(SEED)
    groups = {s: g for s, g in df.groupby("stratum")}
    out = []
    for _ in range(N_BOOT):
        b = pd.concat([g.iloc[rng.integers(0, len(g), len(g))] for g in groups.values()], ignore_index=True)
        est, _ = estimate(b, sizes)
        out.append([*est["old"], *est["v4"], est["old"][2] - est["v4"][2]])
    return np.array(out)


def ci(a):
    a = a[~np.isnan(a)]
    return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if len(a) else (np.nan, np.nan)


def fmt(v, lo=None, hi=None):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    return f"{v:.3f}" + ("" if lo is None else f" ({lo:.3f} to {hi:.3f})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(ROOT / "outputs" / "labelling"))
    ap.add_argument("--out", default=str(ROOT / "outputs" / "thesis" / "results" / "gold_labels.md"))
    a = ap.parse_args()
    d, out = Path(a.dir), Path(a.out)
    key = pd.read_csv(d / "gold_key.csv")
    info = json.loads((d / "gold_strata.json").read_text())
    sizes = {s: int(v) for s, v in info["stratum_sizes"].items()}
    r1 = pd.read_csv(d / "gold_sample.csv", dtype=str)
    r1["label"] = r1["device_health"].map(norm)
    if not r1["label"].isin(["Y", "N"]).any():
        sys.exit("No Y/N labels in gold_sample.csv yet - nothing scored, nothing written.")
    df = key.merge(r1[["sample_id", "label"]], on="sample_id", how="left")
    df["label"] = df["label"].fillna("")
    for c in RULES.values():
        df[c] = df[c].astype(str).str.lower().isin(["true", "1", "yes"]).astype(int)

    strata = []
    for s in sorted(sizes):
        g = df[df["stratum"] == s]
        yn = g[g["label"].isin(["Y", "N"])]
        strata.append({"stratum": s, "population": sizes[s], "sampled": len(g), "labelled Y/N": len(yn),
                       "Y": int((yn["label"] == "Y").sum()), "N": int((yn["label"] == "N").sum()),
                       "Unsure": int((g["label"] == "Unsure").sum()), "blank": int((g["label"] == "").sum()),
                       "share Y": fmt(float((yn["label"] == "Y").mean())) if len(yn) else "n/a"})
    lab = df[df["label"].isin(["Y", "N"])].assign(y=lambda t: (t["label"] == "Y").astype(int))
    missing = [s["stratum"] for s in strata if s["population"] > 0 and s["labelled Y/N"] == 0]

    res = {"generated": datetime.now().isoformat(timespec="seconds"), "strata": strata, "missing_strata": missing}
    lines = ["# Gold labels: old vs v4 device-health rule", "",
             f"*Protocol: `outputs/labelling/GOLD_PROTOCOL.md`. Population {info['population_size']:,} tickets "
             f"({info['population']}); sample drawn {info['drawn']} (seed {info['seed']}). Rater 1 labels define the "
             f"truth; Unsure and blanks are left out. Weights N_h / n_h. 95% CIs: stratified bootstrap ({N_BOOT}).*",
             "", "## Strata", "", _md(pd.DataFrame(strata), index=False), ""]
    if missing:
        decision = (f"KEEP v4 - cannot decide: strata {missing} have no Y/N labels, so the population estimates are "
                    "incomplete.")
        lines += [f"**Decision: {decision}**", ""]
    else:
        est, prev = estimate(lab, sizes)
        bs = bootstrap(lab, sizes)
        cis = [ci(bs[:, i]) for i in range(bs.shape[1])]
        diff = est["old"][2] - est["v4"][2]
        dlo, dhi = cis[6]
        switch = (not np.isnan(diff)) and diff > 0 and dlo > 0
        decision = ("SWITCH to the old rule: its F1 is higher and the 95% CI of the F1 difference excludes 0."
                    if switch else "KEEP v4: the old rule's F1 is not higher, or the 95% CI of the F1 difference "
                                   "includes 0.")
        mrows = [{"rule": r, "precision": fmt(est[r][0], *cis[3 * i]), "recall": fmt(est[r][1], *cis[3 * i + 1]),
                  "F1": fmt(est[r][2], *cis[3 * i + 2])} for i, r in enumerate(RULES)]
        lines += ["## Precision, recall, F1 (weighted to the population)", "",
                  f"Weighted device-health prevalence by rater 1: {fmt(prev)}.", "",
                  _md(pd.DataFrame(mrows), index=False), "",
                  f"**F1 difference (old - v4): {fmt(diff, dlo, dhi)}**", ""]
        res.update({"prevalence": prev, "metrics": {r: dict(zip(("precision", "recall", "f1"), est[r])) for r in RULES},
                    "metric_ci": {r: [cis[3 * i], cis[3 * i + 1], cis[3 * i + 2]] for i, r in enumerate(RULES)},
                    "f1_diff": diff, "f1_diff_ci": [dlo, dhi], "switch": bool(switch)})

    kap = "n/a"
    p2 = d / "gold_second_rater.csv"
    if p2.exists():
        r2 = pd.read_csv(p2, dtype=str)
        r2["label2"] = r2["device_health"].map(norm)
        both = r1[["sample_id", "label"]].merge(r2[["sample_id", "label2"]], on="sample_id")
        yn = both[both["label"].isin(["Y", "N"]) & both["label2"].isin(["Y", "N"])]
        if len(yn) and yn["label"].nunique() + yn["label2"].nunique() > 2:
            kap = float(cohen_kappa_score(yn["label"], yn["label2"]))
        elif len(yn):
            kap = 1.0 if (yn["label"] == yn["label2"]).all() else 0.0
        agree = pd.crosstab(yn["label"], yn["label2"]) if len(yn) else None
        lines += ["## Agreement between raters", "",
                  f"Overlap: {len(both)} tickets; both gave Y/N on {len(yn)}. Unsure: rater 1 "
                  f"{int((both['label'] == 'Unsure').sum())}, rater 2 {int((r2['label2'] == 'Unsure').sum())}. "
                  f"Blank in rater 2: {int((r2['label2'] == '').sum())}.", "",
                  f"Cohen's kappa: {fmt(kap) if isinstance(kap, float) else kap}", "",
                  _md(agree) if agree is not None else "", ""]
        res["kappa"] = kap
    unsure = int((df["label"] == "Unsure").sum())
    lines += [f"Unsure (left out of the metrics): {unsure}.", ""]
    if isinstance(kap, float) and kap < KAPPA_MIN:
        lines += [f"*Kappa {kap:.2f} is below {KAPPA_MIN}: per protocol, run a rater calibration round on the "
                  "definition before the decision is used.*", ""]
    lines += ["## Decision (rule fixed in the protocol before labelling)", "", f"**{decision}**", ""]
    res.update({"unsure": unsure, "decision": decision})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(res, indent=2, default=float))
    print(f"wrote {out}: {decision}")


if __name__ == "__main__":
    main()
