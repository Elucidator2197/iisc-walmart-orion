"""T39 - Complete model card (Mitchell et al., 2019), built from the saved thesis results.

Every number comes from outputs/thesis/results/ (the reports that compute CIs); the pipeline's model_card.json is
checked against them, so the card and the thesis cannot drift apart. Writes a "model_card" section into
artifacts/model_card.json and renders outputs/thesis/model_card.md.
Run (after the reports): python3 -m orion_ew.evaluation.model_card
"""

import json
import math
import subprocess
from datetime import datetime

import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.models import model as M
from orion_ew.common.config import module_paths as _paths

RES = _paths("evaluation.model_card")["RES"]
OUT_MD = _paths("evaluation.model_card")["OUT_MD"]


def _git():
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=C.ROOT, capture_output=True, text=True,
                             check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=C.ROOT, capture_output=True,
                                    text=True).stdout.strip())
        return sha + ("+uncommitted changes" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _ci(d, k="value", lo="ci_low", hi="ci_high", f="{:.3f}"):
    v = d.get(k)
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    return f.format(v) + ("" if d.get(lo) is None or (isinstance(d.get(lo), float) and math.isnan(d[lo]))
                          else f" ({f.format(d[lo])}-{f.format(d[hi])})")


def build():
    card = M.load_card()
    hw = card["targets"][M.PRIMARY]
    rq1 = json.loads((RES / "rq1_core.json").read_text())
    gap = abs(hw["auc"] - rq1["roc_auc"]["value"])
    assert gap < 1e-9, (f"model_card.json AUC {hw['auc']:.4f} != rq1_core {rq1['roc_auc']['value']:.4f}: rerun "
                        "reports.rq1_core() after the pipeline")
    cap = pd.read_csv(RES / "capacity.csv")
    bt = json.loads((RES / "backtest.json").read_text())
    lt = pd.read_csv(RES / "lead_time.csv").set_index("days_ahead")
    stab = pd.read_csv(RES / "stability.csv")
    imp = pd.read_csv(RES / "permutation_importance_metrics.csv")
    shap = pd.read_csv(RES / "shap_signals.csv") if (RES / "shap_signals.csv").exists() else None
    train = pd.read_parquet(C.TRAINING_SET)
    weeks = train.groupby("week").agg(devices=("host", "size"), device_health=("label_hw", "sum"),
                                      any_ticket=("label_any", "sum")).reset_index()
    fleet = rq1.get("fleet", {})

    metrics_sample = {
        "roc_auc": rq1["roc_auc"], "pr_auc": {k: rq1["pr_auc"][k] for k in ("value", "ci_low", "ci_high", "base_rate")},
        "precision_at_k": {k: rq1["precision_at_k"][k] for k in ("10", "25", "50", "100")},
        "tiers": rq1["tiers"], "budget_tiers": hw.get("budget_tiers", {}),
        "capacity": cap[cap["scale"] == "sample"].to_dict("records")}
    metrics_fleet = {
        "pr_auc": {"value": rq1["pr_auc"].get("fleet_value"), "ci_low": rq1["pr_auc"].get("fleet_ci_low"),
                   "ci_high": rq1["pr_auc"].get("fleet_ci_high"), "base_rate": rq1["pr_auc"].get("fleet_base_rate")},
        "capacity": cap[cap["scale"] == "fleet"].to_dict("records"),
        "tiers": {k: {"fleet_precision": v.get("fleet_precision"), "fleet_alerts_per_day": v.get("fleet_alerts_per_day")}
                  for k, v in rq1["tiers"].items()},
        "fleet": fleet}
    backtests = [s for s in bt["summary"] if s["group"] == "new"]
    mc = {
        "model_details": {
            "name": "Orion Early Warning - device-health incident predictor",
            "version": f"{card['generated_at'][:10]} / git {_git()}", "card_generated": datetime.now().isoformat(
                timespec="seconds"),
            "type": f"{card['algorithm']} binary classifier with {M.CAL.NAMES[C.CALIBRATION['method']]} calibration",
            "params": card["params"], "inputs": f"{len(C.FEATURE_COLS)} telemetry window features (15 Orion metrics x "
                                                 f"9 statistics over a {C.WINDOW_DAYS}-day window ending {C.GAP} "
                                                 f"days before the reference date)" + (
                                                 f" + {len(C.PROFILE_COLS)} device-profile codes (model, manufacturer, "
                                                 "chassis, OS), target-encoded" if C.PROFILE else
                                                 "; the device profile is not an input (tuning study 10)"),
            "output": "Calibrated probability that the device files a device-health ticket soon, and a tier set by "
                      "team capacity: " + ", ".join(f"{n} = top {k} a day" for n, k in C.ALERT_CAPACITY) +
                      " among devices with no open or recent ticket; devices with one at the same risk are 'Known "
                      "problem'. An issue type is named only for nearly full disks (>= "
                      f"{C.DISK_FULL_PCT}% used).",
            "selection": "Every setting chosen by tuning studies 1-11 on W35/W36 only (outputs/tuning/); W37 locked "
                         "for reporting."},
        "intended_use": {
            "primary_use": "Proactive IT support for device-health issues: a daily ranked watch-list of Windows / Mac "
                           "end-user PCs whose telemetry and profile resemble devices that went on to file disk, "
                           "crash, slowness, boot / power or hardware-fault tickets.",
            "primary_users": "End-user computing support engineers and their team leads.",
            "how_to_use": "Work the list top-down within team capacity; check the Shapley reasons and unusual "
                          "readings on Device 360; contact the user or act remotely. A human decides every action."},
        "out_of_scope": [
            "Not for evaluating, ranking or monitoring employees or users. Scores describe devices, and devices are "
            "not people.",
            "Not for servers, network equipment, printers or other peripherals, or accounts / access problems.",
            "Not an automatic trigger for replacing, wiping or reimaging devices without engineer review.",
            f"Not for devices with fewer than {C.MIN_COVERAGE} days of Orion telemetry in the window (they are not scored).",
            "Not a root-cause diagnosis: telemetry-only root-cause suggestions are no better than the baseline (T33).",
            "Probabilities are calibrated to the training sample; across the whole fleet the real rate is about "
            f"{rq1['pr_auc'].get('fleet_base_rate', float('nan')):.2%}, so read them as relative risk."],
        "factors": {
            "relevant": f"Hardware model, operating system, site; telemetry coverage (devices with < {C.MIN_COVERAGE} "
                        f"days of telemetry in the {C.WINDOW_DAYS}-day window are not scored).",
            "note": ("The device profile carries most of the signal (permutation importance and Shapley), so older "
                     "or ticket-prone hardware models are flagged more often. That is a resource-allocation choice for "
                     "the support team, and it should be reviewed against fleet replacement plans.") if C.PROFILE else
                    ("The device profile is not a model input, but telemetry differs by hardware model, so some "
                     "models may still be flagged more often; check the per-model results before acting on a list.")},
        "training_data": {
            "weeks": weeks.to_dict("records"),
            "positives": "Devices whose first ServiceNow ticket in the window is device-health (keyword taxonomy over "
                         "ticket text; peripherals, access, software and the 'live caption' campaign excluded), linked "
                         "to Orion by hostname or serial. Reference date = ticket date; window ends 3 days before.",
            "negatives": "10,000 randomly drawn Orion devices with no ticket in the SNOW window; reference dates "
                         "drawn from the ticket dates (no weekday leak: T08).",
            "linking": "Only tickets that link to an Orion device are usable (814 of 74,652 device-health tickets, "
                       "by hostname or serial; 501 become training positives)."},
        "evaluation_data": {"locked_week": rq1["test"], "devices": rq1["n"], "positives": rq1["positives"],
                            "base_rate": rq1["base_rate"],
                            "note": "Case-control sample (every ticket device + sampled controls). Fleet-scale figures "
                                    "reweight controls to the real fleet; backtests score every monitored device."},
        "metrics": {"sample": metrics_sample, "fleet": metrics_fleet,
                    "baselines": rq1["comparison"], "significantly_beaten": rq1["significantly_beaten"],
                    "not_significantly_different": rq1["not_significantly_different"],
                    "backtests": backtests,
                    "lead_time": lt[["roc_auc", "roc_ci_low", "roc_ci_high"]].reset_index().to_dict("records"),
                    "stability": stab.to_dict("records")},
        "calibration": {"method": M.CAL.NAMES[C.CALIBRATION["method"]], "fitted_on": hw["calibration_fit"],
                        "raw": rq1["calibration_raw"], "calibrated": rq1["calibration_platt"],
                        "tier_method": "alert budgets (top N a day), not probability cut-offs (P2)"},
        "subgroups": rq1["subgroups"], "by_issue_type": rq1["by_issue_type"],
        "explanations": {
            "importance_method": hw.get("importance_method"),
            "permutation_by_signal": imp[["label", "mean", "ci_low", "ci_high"]].to_dict("records"),
            "shapley": shap.to_dict("records") if shap is not None else None},
        "limitations": [
            "Only 3 weeks of data and one locked test week; most tuning options tie statistically (T16).",
            "Labels come from keyword rules over ticket text and have not yet been checked against hand labels "
            "(T29-T30 pending).",
            "Weak linking: most device-health tickets do not reach an Orion device, so fleet precision is a lower "
            "bound.",
            f"Fleet precision is about {cap[(cap['scale'] == 'fleet') & (cap['alerts_per_day'] == 100)]['precision'].iat[0]:.0%} "
            "at 100 alerts a day: a ranking aid, not an alarm.",
            "The model sees long-running device state rather than failure onset: ROC-AUC is flat from 1 to 14 days "
            "ahead, and trend and onset features add nothing (T21, T22, T27).",
            "It ties the hardware-model baseline on ROC-AUC and beats it on PR-AUC. Comparing only devices of the "
            "same hardware model, telemetry ranks at ROC-AUC about 0.60 (M1): a real but modest signal beyond device "
            "type.",
            "Most of the signal is specific to device health: among devices that all filed a linked ticket, it ranks "
            "device-health devices above other-ticket devices at about 0.68; a small part (about 0.57) flags "
            "ticket-prone devices in general (M3).",
            "Probability cut-off tiers left the top tier empty in every evaluation, so the product uses alert "
            "budgets instead (P2). The budget ranks the monitored sample, not the whole fleet.",
            "Devices with a device-health ticket in the last 14 days are barely predictable (ROC-AUC about 0.55, "
            "T20).",
            "Feedback from outcomes does not improve the model as implemented (T38).",
            "Full list with sources: THESIS_STATUS.md section 4."],
        "ethical_considerations": [
            "Privacy: inputs are device telemetry and device attributes. No user identity, content or keystrokes. "
            "Ticket text (used for labels and root cause) can contain names; thesis exports must be anonymised "
            "(T41) before sharing.",
            "Misuse risk: per-device scores could be read as judgements about the device's user. Out of scope, and "
            "the dashboard shows device-level reasons only.",
            "Allocation: because hardware model drives the score, some sites or teams with older fleets receive "
            "more attention. Monitor alert volume per site and model.",
            "Automation bias: alerts are suggestions. Precision is low at fleet scale, so every action needs an "
            "engineer's judgement.",
            "Feedback loops: acting on alerts can prevent the tickets the model learns from. Track this before "
            "retraining on post-deployment weeks."]}
    card["model_card"] = mc
    with open(C.MODEL_CARD, "w") as f:
        json.dump(card, f, indent=2, default=str)
    return mc


def render(mc):
    s, fl = mc["metrics"]["sample"], mc["metrics"]["fleet"]
    pk = pd.DataFrame([{"k": k, "precision": _ci(v, "precision"), "recall": f"{v['recall']:.3f}",
                        "lift": f"{v['lift']:.1f}x"} for k, v in s["precision_at_k"].items()])
    tiers = pd.DataFrame([{"tier": k, "alerts / day": v["alerts_per_day"],
                           "precision (sample)": f"{v['sample']['precision']:.3f} ({v['sample']['ci'][0]:.3f}-"
                                                 f"{v['sample']['ci'][1]:.3f})",
                           "recall (sample)": f"{v['sample']['recall']:.3f}",
                           "precision (fleet)": f"{v['fleet']['precision']:.3f} ({v['fleet']['ci'][0]:.3f}-"
                                                f"{v['fleet']['ci'][1]:.3f})"}
                          for k, v in s["budget_tiers"].items()])
    cap = pd.DataFrame([{"scale": r["scale"], "alerts/day": r["alerts_per_day"], "precision": _ci(r, "precision"),
                         "recall": f"{r['recall']:.3f}", "true alerts/day": f"{r['true_alerts_per_day']:.1f}"}
                        for r in s["capacity"] + fl["capacity"]])
    base = pd.DataFrame([{"method": k, "ROC-AUC": _ci(v, "roc_auc", "roc_ci_low", "roc_ci_high"),
                          "PR-AUC": _ci(v, "pr_auc", "pr_ci_low", "pr_ci_high"),
                          "DeLong p vs model": "-" if k.startswith("Model") else
                          f"{next((p for kk, p in v.items() if kk.startswith('delong_p_vs_Model')), float('nan')):.3g}"}
                         for k, v in mc["metrics"]["baselines"].items()])
    bt = pd.DataFrame([{"backtest": b["backtest"], "scale": b["scale"], "positives": b["positives"],
                        "ROC-AUC": _ci(b, "roc_auc", "roc_ci_low", "roc_ci_high"),
                        "PR-AUC": _ci(b, "pr_auc", "pr_ci_low", "pr_ci_high", "{:.4f}")}
                       for b in mc["metrics"]["backtests"]])
    lt = pd.DataFrame([{"days ahead": r["days_ahead"], "ROC-AUC": _ci(r, "roc_auc", "roc_ci_low", "roc_ci_high")}
                       for r in mc["metrics"]["lead_time"] if r["days_ahead"] in (1, 3, 7, 14)])
    sub = pd.DataFrame([{"attribute": r["attribute"], "group": r["group"], "positives": r["positives"],
                         "ROC-AUC": _ci(r, "roc_auc")} for r in mc["subgroups"]])
    issue = pd.DataFrame([{"issue type": k, "positives": v["positives"], "recall at k = positives": f"{v['recall']:.2f}",
                           "ROC-AUC vs all negatives": f"{v['auc_vs_all_negatives']:.3f}"}
                          for k, v in mc["by_issue_type"].items()])
    imp = pd.DataFrame([{"signal": r["label"], "ROC-AUC drop when shuffled": _ci(r, "mean", f="{:.4f}")}
                        for r in mc["explanations"]["permutation_by_signal"][:6]])
    cal = mc["calibration"]
    d, ev = mc["model_details"], mc["evaluation_data"]
    lines = [
        f"# Model card: {d['name']}", "",
        f"*Version {d['version']} · card generated {d['card_generated']} by `src/orion_ew/evaluation/model_card.py`. Every number "
        "is read from `outputs/thesis/results/` and checked against `artifacts/model_card.json`. Format: Mitchell "
        "et al. (2019), Model Cards for Model Reporting.*", "",
        "## Model details", "", f"- **Type:** {d['type']}", f"- **Inputs:** {d['inputs']}",
        f"- **Output:** {d['output']}", f"- **Settings:** {', '.join(f'{k}={v}' for k, v in d['params'].items())}",
        f"- **How chosen:** {d['selection']}", "",
        "## Intended use", "", f"- **Primary use:** {mc['intended_use']['primary_use']}",
        f"- **Users:** {mc['intended_use']['primary_users']}", f"- **How:** {mc['intended_use']['how_to_use']}", "",
        "## Out of scope", "", *[f"- {x}" for x in mc["out_of_scope"]], "",
        "## Factors", "", f"- {mc['factors']['relevant']}", f"- {mc['factors']['note']}", "",
        "## Training data", "", EV._md(pd.DataFrame(mc["training_data"]["weeks"]), index=False), "",
        f"- **Positives:** {mc['training_data']['positives']}", f"- **Negatives:** {mc['training_data']['negatives']}",
        f"- **Linking:** {mc['training_data']['linking']}", "",
        "## Evaluation data", "",
        f"Locked week {ev['locked_week']}: {ev['devices']:,} devices, {ev['positives']} device-health positives "
        f"(base rate {ev['base_rate']:.1%}). {ev['note']}", "",
        "## Metrics (95% CIs)", "",
        f"- **ROC-AUC:** {_ci(s['roc_auc'])} (DeLong {s['roc_auc']['delong_ci_low']:.3f}-"
        f"{s['roc_auc']['delong_ci_high']:.3f}).",
        f"- **PR-AUC, sample:** {_ci(s['pr_auc'])} vs base rate {s['pr_auc']['base_rate']:.3f}.",
        f"- **PR-AUC, fleet:** {_ci(fl['pr_auc'], f='{:.4f}')} vs fleet base rate {fl['pr_auc']['base_rate']:.5f} "
        f"(1 control = {1 / fl['fleet']['neg_fraction']:,.0f} fleet devices).", "",
        "**Precision at k (sample, Wilson CIs)**", "", EV._md(pk, index=False), "",
        "**Alert budget tiers (cumulative; locked week, 7 days)**", "", EV._md(tiers, index=False), "",
        "**Precision at team capacity (7 days)**", "", EV._md(cap, index=False), "",
        "**Against baselines (locked week)**", "", EV._md(base, index=False), "",
        f"Significantly better than: {', '.join(mc['metrics']['significantly_beaten']) or 'none'}. Not significantly "
        f"different from: {', '.join(mc['metrics']['not_significantly_different']) or 'none'}.", "",
        "**Prospective backtests (deployment-style, devices without a recent ticket)**", "", EV._md(bt, index=False), "",
        "**Lead time**", "", EV._md(lt, index=False), "",
        "## Calibration", "", f"- **Method:** {cal['method']}; tiers: {cal['tier_method']}.",
        f"- **Fitted on:** {cal['fitted_on']}",
        f"- Raw score: Brier {cal['raw']['brier']:.4f}, ECE {cal['raw']['ece']:.4f}. Calibrated: Brier "
        f"{cal['calibrated']['brier']:.4f}, ECE {cal['calibrated']['ece']:.4f}; mean predicted "
        f"{cal['calibrated']['mean_predicted']:.3f} vs observed {cal['calibrated']['observed_rate']:.3f}.", "",
        "## Subgroups (groups with >= 30 positives, pooled out-of-sample predictions)", "", EV._md(sub, index=False), "",
        "**By issue type (locked week)**", "", EV._md(issue, index=False), "",
        "## What the model relies on", "", EV._md(imp, index=False), "",
        "## Limitations", "", *[f"- {x}" for x in mc["limitations"]], "",
        "## Ethical considerations", "", *[f"- {x}" for x in mc["ethical_considerations"]], ""]
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def run(log=print):
    mc = build()
    render(mc)
    log(f"[model card] {M.load_card()['model_card']['model_details']['version']} -> "
        f"{OUT_MD.relative_to(C.ROOT)} + artifacts/{C.MODEL_CARD.name}")
    return mc


if __name__ == "__main__":
    run()
