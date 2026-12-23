#!/usr/bin/env python3
"""Validity audits T08-T11 (THESIS_GAPS.md) -> outputs/thesis/checks/*.md.

  T08 weekday leak        - do control reference dates encode the weekday of real tickets?
  T09 calibration fit     - which rows the calibrator is fitted on; monotonicity; tier order
  T10 sampling            - how controls and positives were drawn; fleet-count query
  T11 text split          - how 'unseen wording' is defined; near-duplicate leakage; 0.987 vs 0.985

Usage:  python scripts/run_audits.py [--only t08|t09|t10|t11]
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.models import model as M  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

OUT = _paths("scripts.run_audits")["OUT"]
B = _cfg("scripts", "run_audits")["B"]
DAYS = _cfg("scripts", "run_audits")["DAYS"]


def auc_ci(y, s, seed=C.RANDOM_STATE):
    """AUC with a stratified bootstrap 95% CI."""
    rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    boots = [roc_auc_score(y[i], s[i]) for i in
             (np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))] for _ in range(B))]
    return float(roc_auc_score(y, s)), *[float(v) for v in np.percentile(boots, [2.5, 97.5])]


def md_table(rows, cols):
    head = "| " + " | ".join(c for c, _ in cols) + " |\n|" + "---|" * len(cols) + "\n"
    return head + "".join("| " + " | ".join(f(r) for _, f in cols) + " |\n" for r in rows)


def write(name, title, body):
    OUT.mkdir(parents=True, exist_ok=True)
    text = f"# {title}\n\n*Generated {datetime.now():%Y-%m-%d %H:%M} by `scripts/run_audits.py`.*\n\n{body}"
    (OUT / name).write_text(text, encoding="utf-8")
    print(f"  wrote {OUT / name}")


def hw_frame():
    df, label = M.target_frame(pd.read_parquet(C.TRAINING_SET), "hw")
    return df, df[label].to_numpy()


# ------------------------------------------------------------------ T08
def t08():
    df, y = hw_frame()
    wk = df["week"].to_numpy()
    weeks = sorted(set(wk))
    dev_weeks, test_week = weeks[:-1], weeks[-1]
    dow = df["ref_date"].dt.dayofweek.to_numpy()
    pos_share = np.bincount(dow[y == 1], minlength=7) / (y == 1).sum()
    neg_share = np.bincount(dow[y == 0], minlength=7) / (y == 0).sum()
    chi2, p, _, _ = chi2_contingency(np.vstack([np.bincount(dow[y == 1], minlength=7),
                                                np.bincount(dow[y == 0], minlength=7)]))
    x = np.eye(7)[dow]
    folds = [(f"{a} -> {b} (selection)", wk == a, wk == b) for a, b in ((dev_weeks[0], dev_weeks[1]),
                                                                          (dev_weeks[1], dev_weeks[0]))]
    folds.append((f"{' + '.join(dev_weeks)} -> {test_week} (reported only)", wk != test_week, wk == test_week))
    rows = []
    for name, tr, te in folds:
        s = LogisticRegression(max_iter=1000).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
        auc, lo, hi = auc_ci(y[te], s)
        rows.append({"split": name, "auc": auc, "lo": lo, "hi": hi, "leak": lo > 0.5})
    leak = any(r["leak"] for r in rows[:2])

    body = "## Question\n\nPositives use the ticket date as reference date; tickets cluster on weekdays. If controls had " \
           "random dates, features such as `first`, `last`, `slope` and `cusum` could encode the weekday and the model " \
           "would learn the calendar instead of device health.\n\n"
    body += "## How control dates are drawn (code: `features.build_training_set`)\n\nEach control gets a reference " \
            "date sampled **from the reference dates of the ticket devices** (all ticket types), so controls already " \
            "follow the ticket weekday pattern. The device-health positives are a subset of those tickets, so small " \
            "differences remain (mainly weekends).\n\n"
    body += "## Weekday share\n\n" + md_table(
        [{"d": d, "p": pos_share[i], "n": neg_share[i]} for i, d in enumerate(DAYS)],
        [("Day", lambda r: r["d"]), ("Device-health positives", lambda r: f"{r['p']:.1%}"),
         ("Controls", lambda r: f"{r['n']:.1%}")])
    body += f"\nChi-square test of equal weekday distributions: χ² = {chi2:.1f}, p = {p:.3g} " \
            f"({int((y == 1).sum())} positives, {int((y == 0).sum())} controls).\n\n"
    body += "## Can the weekday alone predict a ticket?\n\nLogistic regression on 7 weekday indicators only. " \
            f"AUC 0.5 = no information. 95% CI: stratified bootstrap, {B} resamples.\n\n" + md_table(
        rows, [("Split", lambda r: r["split"]), ("AUC", lambda r: f"{r['auc']:.3f}"),
               ("95% CI", lambda r: f"[{r['lo']:.3f}, {r['hi']:.3f}]"),
               ("CI excludes 0.5", lambda r: "yes" if r["leak"] else "no")])
    body += "\n## Verdict\n\n"
    if leak:
        body += "**Weekday carries signal on a selection week.** Per THESIS_GAPS T08 the predictor study and the " \
                "untouched-week evaluation must be rerun with control dates matched to the positives' weekdays, and " \
                "both results reported.\n"
    else:
        body += "**No weekday leak.** On both selection weeks the weekday-only model's CI includes 0.5. The " \
                "`match_weekday` option from T08 is not needed: control dates are already drawn from real ticket " \
                "dates. Even where weekday shares differ slightly (weekends), weekday alone does not separate " \
                "positives from controls.\n"
    write("weekday_check.md", "T08 - Weekday leak check", body)


# ------------------------------------------------------------------ T09
def t09():
    df, y = hw_frame()
    tr, te, weeks = M.time_split(df)
    hist = (df["source"] != "feedback").to_numpy()
    fit_rows = df[tr & hist].groupby("week").size()
    test_in_fit = int((tr & te).sum()) + int(fit_rows.get(weeks[-1], 0))
    bundle = M.load()
    lines = []
    for target, m in bundle["models"].items():
        method = getattr(m, "method", "none (uncalibrated object)")
        grid = np.linspace(0, 1, 201)
        if hasattr(m, "cal"):
            mono = bool(np.all(np.diff(m.cal.transform(grid)) >= -1e-12))
            coef = float(np.ravel(m.cal.m.coef_)[0]) if hasattr(m.cal, "m") else None
        else:
            mono, coef = None, None
        lines.append({"t": target, "m": method, "mono": mono, "coef": coef})
    tiers = bundle["tiers"]
    thr = [tiers[n]["threshold"] for n in ("Critical", "High", "Elevated")]
    ordered = all(a is None or b is None or a >= b for a, b in zip(thr, thr[1:]))
    card = json.loads(C.MODEL_CARD.read_text()) if C.MODEL_CARD.exists() else {}
    card_fit = card.get("targets", {}).get("hw", {}).get("calibration_fit")

    body = "## Where Platt scaling is fitted (code path)\n\n" \
           "1. `model.evaluate()` (all reported metrics): `calibrated_fit(x[train weeks], y[train weeks])` fits the " \
           "predictor on the training weeks, then computes **5-fold out-of-fold scores on those same training rows** " \
           "(`calibration.inner_oof`) and fits the calibrator on them. The test week is scored only afterwards.\n" \
           "2. `model.run()` (deployed model): the same procedure on all labelled weeks. This model is never used " \
           "to report test metrics.\n" \
           "3. Study 8 and the final study: calibrators fitted on inner out-of-fold scores of the development weeks only.\n\n" \
           "An assertion in `model.evaluate()` stops the run if any test-week row enters training or calibration.\n\n"
    body += "## Rows used to fit the calibrator for the reported metrics\n\n" + md_table(
        [{"w": w, "n": int(n)} for w, n in fit_rows.items()] + [{"w": f"{weeks[-1]} (test week)", "n": test_in_fit}],
        [("Week", lambda r: r["w"]), ("Rows", lambda r: f"{r['n']:,}")])
    body += "\n## Deployed calibrators\n\n" + md_table(
        lines, [("Target", lambda r: r["t"]), ("Method", lambda r: str(r["m"])),
                ("Monotone in raw score", lambda r: "yes" if r["mono"] else ("n/a" if r["mono"] is None else "NO")),
                ("Slope", lambda r: "-" if r["coef"] is None else f"{r['coef']:.3f}")])
    body += f"\nTier cut-offs (Critical ≥ High ≥ Elevated): {thr} → {'ordered' if ordered else 'NOT ORDERED'}.\n\n"
    body += f"Model card `calibration_fit`: {card_fit or '(not in the card yet - rerun the pipeline from `model`)'}\n\n"
    ok = test_in_fit == 0 and all(r["mono"] in (True, None) for r in lines) and ordered
    body += "## Verdict\n\n" + ("**Pass.** The test week never reaches the calibrator, calibration preserves the " \
                                "ranking, and tier cut-offs are ordered.\n" if ok else "**Fail** - see the rows above.\n")
    write("calibration_fit.md", "T09 - Calibration-fit audit", body)


# ------------------------------------------------------------------ T10
def t10():
    tr = pd.read_parquet(C.TRAINING_SET)
    dev = pd.read_parquet(C.DEVICES)
    inc = pd.read_parquet(C.INCIDENTS, columns=["number", "host", "ci_host", "match", "opened_at", "is_hardware"])
    last_day = pd.read_parquet(C.TELEMETRY, columns=["date"])["date"].max()
    ctl_hosts = set(dev.loc[dev["pool"] == "control_pull", "host"])
    inc_hosts = set(dev.loc[dev["pool"] == "incident_pull", "host"])
    ticket_hosts = inc.loc[inc["host"].fillna("") != "", "host"]
    ctl_ticket = inc[inc["host"].isin(ctl_hosts)]
    ctl_late = ctl_ticket[ctl_ticket["opened_at"].dt.normalize() > last_day]
    negs = tr[tr["label_any"] == 0]

    w = inc[(inc["opened_at"].dt.normalize() <= last_day)]
    hw = w[w["is_hardware"].fillna(False).astype(bool)]
    linked = hw[hw["match"].isin(["hostname", "serial"])]
    first = w[w["match"].isin(["hostname", "serial"])].sort_values("opened_at").groupby("host").first()
    later_hw = (w[w["match"].isin(["hostname", "serial"]) & w["is_hardware"].fillna(False).astype(bool)]
                .groupby("host").size().index.difference(first[first["is_hardware"].fillna(False).astype(bool)].index))
    pos = tr[tr["label_hw"] == 1]

    dry = "not run"
    try:
        from google.cloud import bigquery
        QUERY_PROJECT = C.cfg("bigquery")["QUERY_PROJECT"]
        sql = (C.ROOT / "scripts" / "fleet_count.sql").read_text()
        job = bigquery.Client(project=QUERY_PROJECT).query(
            sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
        dry = f"{job.total_bytes_processed / 1e9:.1f} GB would be scanned (dry run, nothing scanned)"
    except Exception as exc:  # no credentials / network: the query is still documented
        dry = f"dry run not possible here ({type(exc).__name__})"

    body = "## Healthy controls - how they were drawn (`experiments/pull_temporal_controls.py`)\n\n" \
           "- **Population:** every device name in Orion `device_performance_daily_summary` with a `load_date` " \
           "between 2026-07-27 and 2026-09-13.\n" \
           "- **'No ticket' means:** the device's short hostname was not the `cmdb_ci` of **any** ticket (any type) in " \
           "the SNOW weekly files present when the sample was drawn (W35-W37, 24 Aug - 13 Sep 2026).\n" \
           "- **Sampling:** 10,000 devices, ordered by `FARM_FINGERPRINT(host || 'ctrl')` - a fixed pseudo-random " \
           "order, so the sample is reproducible and not biased by name.\n" \
           "- **Telemetry:** the same 4 tables and the same window as the incident devices, pulled with the same " \
           "`SELECT *` query.\n\n"
    body += "## Controls after linking (`features.build_training_set`)\n\n" + md_table([
        {"k": "Controls drawn", "v": f"{len(ctl_hosts):,}"},
        {"k": "Controls later found to have a ticket (hostname or serial link)", "v":
            f"{ctl_ticket['host'].nunique():,} devices ({(ctl_ticket['match'] == 'serial').sum():,} tickets via serial)"},
        {"k": "  ...of which the ticket is after the last telemetry day", "v": f"{ctl_late['host'].nunique():,} devices"},
        {"k": "Controls used as negatives (no ticket at all, >= min coverage)", "v": f"{len(negs):,}"},
    ], [("Step", lambda r: r["k"]), ("Count", lambda r: r["v"])])
    body += "\nControls with **any** ticket in the SNOW data (including after 13 Sep) are removed from the negatives; " \
            "those with a device-health ticket inside the window become positives.\n\n"
    body += "## Positives - were all device-health tickets included?\n\n" \
            "`experiments/pull_monthly_orion.py` downloaded **every** `cmdb_ci` hostname of every ticket in each week " \
            "(no sampling). So among tickets whose device reports to Orion, the positive sampling fraction is **1.0**; " \
            "losses come from linking and data coverage only:\n\n" + md_table([
                {"k": "Device-health tickets up to the last telemetry day", "v": len(hw)},
                {"k": "...linked to an Orion device (hostname or serial)", "v": len(linked)},
                {"k": "Distinct linked devices with a device-health ticket", "v": linked["host"].nunique()},
                {"k": "Positives in the training set (first ticket is device-health, >= min coverage)", "v": len(pos)},
                {"k": "Devices whose FIRST ticket was not device-health but a later one was", "v": len(later_hw)},
            ], [("Step", lambda r: r["k"]), ("Count", lambda r: f"{r['v']:,}")])
    body += "\n**Note for the thesis:** a device's label comes from its **first** linked ticket in the window. Devices " \
            "whose first ticket was, say, an account issue and a later one a disk issue are not device-health " \
            "positives; they are also excluded from the negatives (they have a ticket). This is conservative but " \
            "should be stated.\n\n"
    body += "## Fleet count (for fleet-scale precision)\n\n" \
            "`scripts/fleet_count.sql` counts distinct devices in the same table and window, reading only " \
            f"`computer_name` and `load_date`. Cost: {dry}.\n\n" \
            f"Then `FLEET_NO_TICKET_DEVICES = orion_devices - {len(inc_hosts):,}` (ticket devices found in Orion) goes " \
            "into `src/orion_ew/common/config.py`; `NEG_FRACTION = 10,000 / FLEET_NO_TICKET_DEVICES` is computed from it. " \
            f"Current value: `FLEET_NO_TICKET_DEVICES = {C.FLEET_NO_TICKET_DEVICES}` → reports stay on the sample scale.\n"
    write("sampling.md", "T10 - Control sampling and fleet count", body)


# ------------------------------------------------------------------ T11
def t11():
    inc = pd.read_parquet(C.INCIDENTS)
    lab, x, y, groups = L.text_dataset(inc)
    titles = lab["short_description"].fillna("").str.lower()
    g_strong = titles.str.replace(r"[^a-z ]", " ", regex=True).str.split().str.join(" ").values
    g_prefix = pd.Series(g_strong).str.split().str[:4].str.join(" ").values
    sizes = pd.Series(groups).value_counts()
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, groups))
    near = np.isin(g_strong[te], np.unique(g_strong[tr]))
    near_tpl = pd.Series(groups[te])[near].nunique()

    results = []
    for name, key in (("Template = title, digits removed (used)", groups),
                      ("Stronger: + punctuation removed, spaces collapsed", g_strong),
                      ("Strongest: first 4 words of the stronger key", g_prefix)):
        a, b = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, key))
        s = E.build_text().fit(x[a], y[a]).predict_proba(x[b])[:, 1]
        auc, lo, hi = auc_ci(y[b], s)
        results.append({"k": name, "groups": len(np.unique(key)), "n": len(b), "auc": auc, "lo": lo, "hi": hi})
        print(f"    {name}: AUC {auc:.4f}")
    rng = np.random.default_rng(C.RANDOM_STATE)
    idx = rng.permutation(len(y))
    cut = int(0.8 * len(y))
    s = E.build_text().fit(x[idx[:cut]], y[idx[:cut]]).predict_proba(x[idx[cut:]])[:, 1]
    rand = auc_ci(y[idx[cut:]], s)

    tm = joblib.load(C.TEXT_MODEL)["metrics"] if C.TEXT_MODEL.exists() else {}
    st = json.loads((C.TUNING_OUT / "3_text_results.json").read_text()) if (C.TUNING_OUT / "3_text_results.json").exists() else {}
    fam = st.get("families", {}).get(st.get("decision", {}).get("algorithm", ""), {})

    body = "## What the text model learns\n\n" \
           f"- **Input:** ticket title + description written at creation (`labels.text_dataset`). Close notes are **not** input.\n" \
           f"- **Label:** how the ticket was fixed, read from the **close notes** (`labels.resolution_target`): hardware-type " \
           f"fixes (replace/repair, reimage, disk cleanup, restart, driver/patch) = 1; software/account fixes = 0; " \
           f"anything else is left out. {len(y):,} labelled tickets, {y.mean():.1%} hardware.\n" \
           "- Because the label comes from a different field than the input, the score is not a re-read of the label " \
           "text. (The issue-type keyword labels used elsewhere DO read the same text - that is T29-T31.)\n\n"
    body += "## Grouping key for 'unseen wording'\n\n" \
            "`labels.ticket_template`: the ticket **title, lower-cased, with every digit run replaced by `#`**. Catalog " \
            "tickets that differ only by a store or asset number share one template. `GroupShuffleSplit(test_size=0.2, " \
            "random_state=42)` holds out **20% of templates** (not 20% of rows), so no held-out title template is seen " \
            "in training.\n\n" + md_table([
                {"k": "Templates", "v": f"{len(sizes):,}"},
                {"k": "Largest template", "v": f"{sizes.iloc[0]:,} tickets ({sizes.iloc[0] / len(y):.1%})"},
                {"k": "Top-10 templates", "v": f"{sizes.iloc[:10].sum() / len(y):.1%} of tickets"},
                {"k": "Templates with a single ticket", "v": f"{(sizes == 1).mean():.1%} of templates"},
                {"k": "Held-out tickets / templates", "v": f"{len(te):,} / {len(np.unique(groups[te])):,}"},
            ], [("", lambda r: r["k"]), ("", lambda r: r["v"])])
    body += f"\n## Near-duplicate leakage\n\nThe digit-only key does not merge titles that differ by punctuation or " \
            f"spacing. With a stronger key (punctuation removed, spaces collapsed), **{near_tpl:,} held-out templates " \
            f"({near.mean():.1%} of held-out tickets)** have a near-duplicate title in training. To measure the effect, " \
            f"the split is redone with stronger keys (tuned text model, 95% CI by stratified bootstrap):\n\n" + md_table(
                results + [{"k": "Random split (no grouping) - for comparison", "groups": "-", "n": len(y) - cut,
                            "auc": rand[0], "lo": rand[1], "hi": rand[2]}],
                [("Grouping key", lambda r: r["k"]), ("Groups", lambda r: f"{r['groups']:,}" if r["groups"] != "-" else "-"),
                 ("Held-out tickets", lambda r: f"{r['n']:,}"), ("AUC", lambda r: f"{r['auc']:.4f}"),
                 ("95% CI", lambda r: f"[{r['lo']:.4f}, {r['hi']:.4f}]")])
    drop = results[0]["auc"] - results[-1]["auc"]
    body += f"\nGoing from the used key to the strongest key changes AUC by {-drop:+.4f}. " + (
        "The score holds, so it is not explained by near-duplicate titles.\n\n" if drop < 0.01 else
        "This is a material drop: report the stronger-key number as the honest 'unseen wording' AUC.\n\n")
    body += "## Why 0.987 in one place and 0.985 in study 3\n\n" + md_table([
        {"w": "Pipeline (`labels.train_text_model`, model card, dashboard)",
         "h": "One 80/20 template-held-out split, trained on all 80%", "v": tm.get("unseen_template_auc")},
        {"w": "Study 3 'CV AUC' (selection metric)",
         "h": "Mean of 3 GroupKFold folds on a 15,000-ticket sample of the 80% training part", "v": fam.get("cv_auc")},
        {"w": "Study 3 'held-out AUC'",
         "h": "Same 20% held-out templates as the pipeline, model trained on the 80% part", "v": fam.get("unseen_template_auc")},
    ], [("Where", lambda r: r["w"]), ("How", lambda r: r["h"]),
        ("AUC", lambda r: "-" if r["v"] is None else f"{r['v']:.4f}")])
    body += "\nThe difference is the evaluation set (cross-validation folds on a sample vs one fixed held-out " \
            "split), not a different model. The thesis should quote one of them consistently - the held-out split, " \
            "with its CI from the table above.\n"
    write("text_split.md", "T11 - Text-model split audit", body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["t08", "t09", "t10", "t11"])
    args = ap.parse_args()
    for name, fn in (("t08", t08), ("t09", t09), ("t10", t10), ("t11", t11)):
        if not args.only or args.only == name:
            print(f"[{name}]")
            fn()


if __name__ == "__main__":
    main()
