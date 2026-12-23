#!/usr/bin/env python3
"""Append rows to all_results.csv that the first backfill script missed.

Each source JSON has a different schema; we extract relevant metrics,
build CSV rows, deduplicate against existing data, and append.
"""

import csv
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "outputs" / "results" / "all_results.csv"

COLUMNS = [
    "date", "prompt", "study", "what_was_tried", "setting_and_value",
    "population", "fold_or_week", "metric", "score", "decision",
    "source_file", "seed",
]


def _row(date, prompt, study, what, setting, population, fold,
         metric, score, decision, source, seed=""):
    """Return a dict for one CSV row."""
    return {
        "date": date,
        "prompt": prompt,
        "study": study,
        "what_was_tried": what,
        "setting_and_value": setting,
        "population": population,
        "fold_or_week": fold,
        "metric": metric,
        "score": _fmt(score),
        "decision": decision,
        "source_file": source,
        "seed": seed,
    }


def _fmt(v):
    """Format a numeric value; pass through strings and None."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def _load(relpath):
    full = ROOT / relpath
    if not full.exists():
        return None
    with open(full) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 1. reports/v4/results/backtest.json
# ---------------------------------------------------------------------------
def extract_backtest():
    src = "reports/v4/results/backtest.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for entry in data.get("summary", []):
        bt = entry["backtest"]
        group = entry.get("group", "")
        scale = entry.get("scale", "")
        pop = f"{group} / {scale}" if group and scale else group or scale
        for metric_key in ("roc_auc", "pr_auc", "pr_lift"):
            val = entry.get(metric_key)
            if val is None:
                continue
            rows.append(_row(
                "2026-10-12", "4 v4", "backtest", bt,
                f"horizon={entry.get('horizon_days', '')}d",
                pop, entry.get("as_of", ""),
                metric_key, val,
                "", src,
            ))
    return rows


# ---------------------------------------------------------------------------
# 2. reports/v5/pull_artifacts.json
# ---------------------------------------------------------------------------
def extract_pull_artifacts():
    src = "reports/v5/pull_artifacts.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    # groups: locked test / live check results per model
    for group_name, group_data in data.get("groups", {}).items():
        for model in ("v5", "v4", "pc_model_baseline"):
            mdata = group_data.get(model)
            if not isinstance(mdata, dict):
                continue
            for metric in ("auc", "n", "positives"):
                val = mdata.get(metric)
                if val is None:
                    continue
                rows.append(_row(
                    "2026-10-23", "8b", "pull artifacts", group_name,
                    model, "all PCs" if "all PCs" in group_name else "store PCs",
                    "", metric, val, "", src,
                ))
        # delong p-value
        dp = group_data.get("delong_v5_vs_v4_p")
        if dp is not None:
            rows.append(_row(
                "2026-10-23", "8b", "pull artifacts", group_name,
                "v5 vs v4", "", "",
                "delong_p", dp, "", src,
            ))

    # live_pull_check
    lpc = data.get("live_pull_check", {})
    if lpc:
        rows.append(_row(
            "2026-10-23", "8b", "pull artifacts", "live pull check",
            "out-of-fold", "", "",
            "roc_auc", lpc.get("roc_auc_out_of_fold", ""), "", src,
        ))
        for i, auc in enumerate(lpc.get("roc_auc_per_fold", [])):
            rows.append(_row(
                "2026-10-23", "8b", "pull artifacts", "live pull check",
                "per-fold", "", f"fold_{i}",
                "roc_auc", auc, "", src,
            ))
    return rows


# ---------------------------------------------------------------------------
# 3. reports/v5/model_age/results.json
# ---------------------------------------------------------------------------
def extract_model_age():
    src = "reports/v5/model_age/results.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    # fresh v5 model rows
    for entry in data.get("rows", []):
        for metric in ("auc", "auc_store_pcs"):
            rows.append(_row(
                "2026-10-23", "8b", "model age", entry["train"],
                f"weeks_after={entry['weeks_after_training']}",
                "all PCs" if metric == "auc" else "store PCs",
                entry["scored"],
                "roc_auc", entry[metric], "", src,
            ))
    # v4 saved model
    for entry in data.get("v4_saved_model", []):
        for metric in ("auc", "auc_store_pcs"):
            rows.append(_row(
                "2026-10-23", "8b", "model age v4 saved",
                f"in_v4_training={entry['in_v4_training']}",
                "v4 saved model",
                "all PCs" if metric == "auc" else "store PCs",
                entry["week"],
                "roc_auc", entry[metric], "", src,
            ))
    return rows


# ---------------------------------------------------------------------------
# 4. reports/v5.3/windows.json
# ---------------------------------------------------------------------------
def extract_windows():
    src = "reports/v5.3/windows.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for entry in data.get("rows", []):
        setting = (f"lb={entry['lookback']},mc={entry['min_coverage']},"
                   f"alg={entry['algorithm']},mam={entry['missing_as_missing']}")
        for i, auc in enumerate(entry.get("fold_aucs", [])):
            rows.append(_row(
                "2026-10-23", "8e v5.3", "window sweep", "fold AUC",
                setting, "store PCs", f"fold_{i}",
                "roc_auc", auc, "", src,
            ))
        rows.append(_row(
            "2026-10-23", "8e v5.3", "window sweep", "mean AUC",
            setting, "store PCs", "",
            "roc_auc", entry["mean"], "", src,
        ))
    # best
    best = data.get("best")
    if best:
        setting = (f"lb={best['lookback']},mc={best['min_coverage']},"
                   f"alg={best['algorithm']},mam={best['missing_as_missing']}")
        rows.append(_row(
            "2026-10-23", "8e v5.3", "window sweep", "best",
            setting, "store PCs", "",
            "roc_auc", best["mean"],
            "chosen", src,
        ))
    return rows


# ---------------------------------------------------------------------------
# 5. reports/v5.3/within_pull_folds.json
# ---------------------------------------------------------------------------
def extract_within_pull_folds():
    src = "reports/v5.3/within_pull_folds.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for version_key in ("v5.1 settings", "v4 settings", "v5.3 settings"):
        vdata = data.get(version_key)
        if not isinstance(vdata, dict):
            continue
        for pop_key, pop_data in vdata.items():
            if not isinstance(pop_data, dict) or "mean" not in pop_data:
                continue
            for i, auc in enumerate(pop_data.get("fold_aucs", [])):
                rows.append(_row(
                    "2026-10-23", "8e v5.3", "within-pull folds",
                    pop_key, version_key,
                    pop_key, f"fold_{i}",
                    "roc_auc", auc, "", src,
                ))
            rows.append(_row(
                "2026-10-23", "8e v5.3", "within-pull folds",
                pop_key, version_key,
                pop_key, "",
                "roc_auc", pop_data["mean"], "", src,
            ))
            # baselines
            if "baseline_mean" in pop_data:
                rows.append(_row(
                    "2026-10-23", "8e v5.3", "within-pull folds",
                    pop_key, f"{version_key} baseline",
                    pop_key, "",
                    "roc_auc", pop_data["baseline_mean"], "", src,
                ))
    return rows


# ---------------------------------------------------------------------------
# 6. reports/v5.3/drop_collection_readings.json
# ---------------------------------------------------------------------------
def extract_drop_collection():
    src = "reports/v5.3/drop_collection_readings.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for name, entry in data.items():
        for i, auc in enumerate(entry.get("fold_aucs", [])):
            rows.append(_row(
                "2026-10-23", "8e v5.3", "drop collection readings",
                name, name, "store PCs", f"fold_{i}",
                "roc_auc", auc, "", src,
            ))
        rows.append(_row(
            "2026-10-23", "8e v5.3", "drop collection readings",
            name, name, "store PCs", "",
            "roc_auc", entry.get("mean", ""), "", src,
        ))
    return rows


# ---------------------------------------------------------------------------
# 7. reports/v5.3/serving_decision.json
# ---------------------------------------------------------------------------
def extract_v53_serving():
    src = "reports/v5.3/serving_decision.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for ver in ("v5.1", "v5.3"):
        vdata = data.get(ver, {})
        if "mean" in vdata:
            rows.append(_row(
                "2026-10-23", "8e v5.3", "serving decision",
                f"{ver} fold mean", ver, "store PCs", "",
                "roc_auc", vdata["mean"], "", src,
            ))
            for i, auc in enumerate(vdata.get("fold_aucs", [])):
                rows.append(_row(
                    "2026-10-23", "8e v5.3", "serving decision",
                    f"{ver} fold AUC", ver, "store PCs", f"fold_{i}",
                    "roc_auc", auc, "", src,
                ))
    serve = data.get("serve", "")
    if serve:
        rows.append(_row(
            "2026-10-23", "8e v5.3", "serving decision",
            "serve", serve, "store PCs", "",
            "decision", serve, f"serve {serve}", src,
        ))
    return rows


# ---------------------------------------------------------------------------
# 8. reports/v5.1/serving_decision.json
# ---------------------------------------------------------------------------
def extract_v51_serving():
    src = "reports/v5.1/serving_decision.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for ver_key in ("v4 settings", "v5 settings", "v5.1 settings"):
        vdata = data.get(ver_key, {})
        if "mean" not in vdata:
            continue
        rows.append(_row(
            "2026-10-23", "8d v5.1", "serving decision",
            f"{ver_key} fold mean", ver_key, "store PCs", "",
            "roc_auc", vdata["mean"], "", src,
        ))
        for i, auc in enumerate(vdata.get("fold_aucs", [])):
            rows.append(_row(
                "2026-10-23", "8d v5.1", "serving decision",
                f"{ver_key} fold AUC", ver_key, "store PCs", f"fold_{i}",
                "roc_auc", auc, "", src,
            ))
    decision = data.get("decision", {})
    if decision:
        rows.append(_row(
            "2026-10-23", "8d v5.1", "serving decision",
            "serve", decision.get("serve", ""),
            "store PCs", "",
            "decision", decision.get("serve", ""),
            f"serve {decision.get('serve', '')}; margin={_fmt(decision.get('margin', ''))}",
            src,
        ))
    return rows


# ---------------------------------------------------------------------------
# 9. reports/v6/studies/list_design.json
# ---------------------------------------------------------------------------
def extract_list_design():
    src = "reports/v6/studies/list_design.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    # per_list entries (list, not dict)
    for entry in data.get("per_list", []):
        setting = (f"h={entry['horizon']},size={entry['size']},"
                   f"eff_h={entry.get('effective_horizon_days', '')}")
        day = entry.get("day", "")
        for metric in ("precision", "lift", "hits", "recall",
                       "precision_any_ticket", "lift_any_ticket"):
            val = entry.get(metric)
            if val is None:
                continue
            rows.append(_row(
                "2026-10-23", "12 v6 studies", "list design",
                f"{entry.get('week', '')} {entry.get('weekday', '')}",
                setting, "fleet", day,
                metric, val, "", src,
            ))
    # summary
    for entry in data.get("summary", []):
        cadence = entry.get("cadence", "")
        setting = (f"h={entry['horizon']},size={entry['size']},"
                   f"cadence={cadence}")
        for metric in ("precision", "recall", "lift",
                       "precision_any_ticket", "mean_warning_days",
                       "false_alarms_per_day"):
            val = entry.get(metric)
            if val is None:
                continue
            rows.append(_row(
                "2026-10-23", "12 v6 studies", "list design summary",
                cadence, setting, "fleet", "",
                metric, val, "", src,
            ))
    # chosen
    chosen = data.get("chosen")
    if chosen:
        setting = (f"h={chosen['horizon']},size={chosen['size']},"
                   f"cadence={chosen.get('cadence', '')}")
        for metric in ("precision", "recall", "lift",
                       "mean_warning_days", "false_alarms_per_day"):
            val = chosen.get(metric)
            if val is None:
                continue
            rows.append(_row(
                "2026-10-23", "12 v6 studies", "list design chosen",
                data.get("rule", ""), setting, "fleet", "",
                metric, val, "chosen", src,
            ))
    return rows


# ---------------------------------------------------------------------------
# 10. reports/v4/results/sensitivity_fixed_settings.json
# ---------------------------------------------------------------------------
def extract_sensitivity():
    src = "reports/v4/results/sensitivity_fixed_settings.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for setting_name, verdict in data.items():
        rows.append(_row(
            "2026-10-12", "4 v4", "sensitivity", setting_name,
            setting_name, "", "",
            "verdict", verdict, verdict, src,
        ))
    return rows


# ---------------------------------------------------------------------------
# 11. reports/v4/results/issue_type.json
# ---------------------------------------------------------------------------
def extract_issue_type():
    src = "reports/v4/results/issue_type.json"
    data = _load(src)
    if data is None:
        return []
    rows = []
    for key in ("top1", "top3", "base_top1", "base_top3"):
        entry = data.get(key, {})
        if isinstance(entry, dict) and "value" in entry:
            rows.append(_row(
                "2026-10-12", "4 v4", "issue type", key,
                data.get("chosen", ""), "", data.get("test_week", ""),
                "accuracy", entry["value"], "", src,
            ))
    # macro_f1 / base_macro_f1
    for mkey in ("macro_f1", "base_macro_f1"):
        val = data.get(mkey)
        if val is not None:
            rows.append(_row(
                "2026-10-12", "4 v4", "issue type", mkey,
                data.get("chosen", ""), "", data.get("test_week", ""),
                "macro_f1", val,
                "not adopted" if not data.get("adopted", False) else "adopted",
                src,
            ))
    # selection_gains_top1
    gains = data.get("selection_gains_top1")
    if gains:
        for i, g in enumerate(gains):
            rows.append(_row(
                "2026-10-12", "4 v4", "issue type", "selection_gains_top1",
                data.get("chosen", ""), "", f"gain_{i}",
                "gain", g, "", src,
            ))
    return rows


# ---------------------------------------------------------------------------
# 12. ticket_side results (v5, v5.3)
# ---------------------------------------------------------------------------
def extract_ticket_side(version, prompt, src):
    data = _load(src)
    if data is None:
        return []
    rows = []
    # text_model
    tm = data.get("text_model", {})
    if tm:
        rows.append(_row(
            "2026-10-23", prompt, "ticket side: text model",
            "hw root cause classifier", version, "ticket PCs", "",
            "roc_auc", tm.get("roc_auc", ""), "", src,
        ))
    # likely_fix
    lf = data.get("likely_fix", {})
    if lf:
        for metric in ("macro_f1", "top1_accuracy", "top3_accuracy"):
            val = lf.get(metric)
            if val is not None:
                rows.append(_row(
                    "2026-10-23", prompt, "ticket side: likely fix",
                    "fix category classifier", version, "ticket PCs", "",
                    metric, val, "", src,
                ))
        for metric in ("baseline_top1_accuracy", "baseline_top3_accuracy",
                       "baseline_macro_f1"):
            val = lf.get(metric)
            if val is not None:
                rows.append(_row(
                    "2026-10-23", prompt, "ticket side: likely fix",
                    "baseline", version, "ticket PCs", "",
                    metric, val, "", src,
                ))
    # similar_tickets
    st = data.get("similar_tickets", {})
    if st:
        for metric in ("precision_at_3", "hit_at_3"):
            val = st.get(metric)
            if val is not None:
                rows.append(_row(
                    "2026-10-23", prompt, "ticket side: similar tickets",
                    "nearest neighbour", version, "ticket PCs", "",
                    metric, val, "", src,
                ))
    # duplicate_groups
    dg = data.get("duplicate_groups", {})
    if dg:
        for metric in ("pairs_found", "parent_pairs_recalled"):
            val = dg.get(metric)
            if val is not None:
                rows.append(_row(
                    "2026-10-23", prompt, "ticket side: duplicate groups",
                    "dedup", version, "ticket PCs", "",
                    metric, val, "", src,
                ))
    return rows


# ---------------------------------------------------------------------------
# 13. kg results (v5, v5.3)
# ---------------------------------------------------------------------------
def extract_kg(version, prompt, src):
    data = _load(src)
    if data is None:
        return []
    rows = []
    for group_name, gdata in data.get("groups", {}).items():
        for metric in ("kg_accuracy", "baseline_accuracy"):
            val = gdata.get(metric)
            if val is not None:
                rows.append(_row(
                    "2026-10-23", prompt, "knowledge graph",
                    group_name, version, "ticket PCs",
                    f"tickets={gdata.get('tickets', '')}",
                    metric, val, "", src,
                ))
        # mcnemar p-value
        mc = gdata.get("mcnemar", {})
        pval = mc.get("p_value")
        if pval is not None:
            rows.append(_row(
                "2026-10-23", prompt, "knowledge graph",
                group_name, version, "ticket PCs", "",
                "mcnemar_p", pval, "", src,
            ))
    return rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    # Collect all new rows
    sources = {}

    def add(name, new_rows):
        sources[name] = new_rows

    add("backtest.json", extract_backtest())
    add("pull_artifacts.json", extract_pull_artifacts())
    add("model_age/results.json", extract_model_age())
    add("windows.json", extract_windows())
    add("within_pull_folds.json", extract_within_pull_folds())
    add("drop_collection_readings.json", extract_drop_collection())
    add("v5.3/serving_decision.json", extract_v53_serving())
    add("v5.1/serving_decision.json", extract_v51_serving())
    add("list_design.json", extract_list_design())
    add("sensitivity_fixed_settings.json", extract_sensitivity())
    add("issue_type.json", extract_issue_type())
    add("v5/ticket_side", extract_ticket_side(
        "v5", "8 v5", "reports/v5/ticket_side/results.json"))
    add("v5.3/ticket_side", extract_ticket_side(
        "v5.3", "8e v5.3", "reports/v5.3/ticket_side/results.json"))
    add("v5/kg", extract_kg("v5", "8 v5", "reports/v5/kg/results.json"))
    add("v5.3/kg", extract_kg("v5.3", "8e v5.3", "reports/v5.3/kg/results.json"))

    # Read existing CSV to build dedup set
    existing = set()
    with open(CSV_PATH, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = tuple(row.get(c, "") for c in COLUMNS)
            existing.add(key)

    print(f"Existing rows in CSV: {len(existing)}")

    # Deduplicate and collect rows to append
    to_append = []
    for name, new_rows in sources.items():
        added = 0
        for r in new_rows:
            key = tuple(r.get(c, "") for c in COLUMNS)
            if key not in existing:
                to_append.append(r)
                existing.add(key)
                added += 1
        print(f"  {name}: {added} new rows (of {len(new_rows)} extracted)")

    if not to_append:
        print("\nNo new rows to append.")
        return

    # Append
    with open(CSV_PATH, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        for r in to_append:
            writer.writerow(r)

    print(f"\nTotal rows appended: {len(to_append)}")


if __name__ == "__main__":
    main()
