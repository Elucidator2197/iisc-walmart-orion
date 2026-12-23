"""Review of the fixed values that have no recorded reason (PREPLAN step 1): docs/parameters/fixed_values_review.csv.

For each row of fixed_values.csv whose `why_basis` is none: area, kind, name, value, location, `could_change_results` ("yes: ..." or "no: ...") and the reason in one line. The judgement is made
by the rules below, applied to the name, value and place of the constant, and was then read area by area (the "no" rules are the narrow ones: runtime-only settings, ordering, names of
files and tables, format and bookkeeping, and numerical guards below 1e-9; every other constant is "yes" because a different value could give a different score, sample, label or ranking).
Run from the project root: `.venv/bin/python docs/parameters/review_fixed.py` (reads fixed_values.csv, writes the review file only).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# (regex on "name", reason) -> no
NO_NAME = [
    (r"sort_keys|\bkind\b|mergesort|\bstable\b|show_progress_bar|update_status|readonly|frozen|\bcopy\b|ensure_ascii|indent\b|iter\(lambda|f\.read\(|fh\.read\(|65536",
     "no: ordering, JSON format or file reading; the same rows come out whatever the value"),
    (r"n_jobs|threads|thread_count|num_threads|batch_first|\bchunk\b|batch_size|batch\b|8192|dtype|COMPRESSION|compression|cache_size|verbose|replace$|\breplace\b",
     "no: runtime setting (speed, memory, storage); the result does not depend on it"),
    (r"JSON_COLUMNS|PREDICTION_COLUMNS|PLACEHOLDER_STATUSES|HASH_COLUMNS|BUILDERS|NUMERIC|TEXT_MODELS|TFIDF_KEYS|TFIDF_SETTING_KEYS|REQUIRES|SEQUENCE|DAILY|ROW_BASED|COUNTS\b|KEY\b|"
     r"CSV_DIR_NAME|NON_ESTIMATOR|SCALED\b|_WEEKDAYS|POINTER|STR_KW",
     "no: a list of names or a dispatch table, not a number that decides a result"),
    (r"top_settings: default n|fit_seconds|\bdim\b|n_outputs|label_|csv_", "no: bookkeeping or a default that the contest YAML overrides"),
    (r"MAD_SCALE", "no: 1.4826 makes the median absolute deviation comparable to a standard deviation (a definition, not a choice)"),
    (r"directed|normalize\b|normalize_embeddings|regex|fill_value|zero_division", "no: a library option of an operation whose other value is not meaningful here"),
    (r"readonly|float\(|\.3f|:\.\d", "no: text formatting"),
]
NO_VALUE_TINY = 1e-9
YES_REASON = [
    (r"max_iter", "yes: iteration cap of a solver; a cap reached before convergence changes the fitted model"),
    (r"\bdual\b|solver|svd_solver|kernel|linkage|tree_method|eval_metric|\bmethod\b|\bcv\b|strategy|\bscoring\b|\bC\b|\balpha\b|\btol\b|novelty|out_of_bounds|y_min|y_max|\bside\b|\bp\b",
     "yes: a library option that selects the algorithm variant (not tried in a grid); another value fits a different model or breaks ties differently"),
    (r"UNKNOWN|unknown_fix", "yes: decides which tickets count as having a known fix"),
    (r"LINK_KINDS", "yes: decides how a ticket is linked to a PC"),
    (r"slice\(0, 1500\)|1500", "yes: how many characters of ticket text a label rule reads"),
    (r"days\b", "yes: a day count in date arithmetic (window, lead time or purge); another value moves rows between classes"),
    (r"EPS|1e-", "yes: a small constant added to a score or scale; ties near zero could reorder"),
    (r"HIST_CAP|history_cap|cap\b", "yes: cap on how much history a sequence model reads"),
]


def classify(kind: str, area: str, name: str, value: str, location: str) -> tuple:
    for pat, why in NO_NAME:
        if re.search(pat, name):
            return "no", why
    # tiny numerical guards
    try:
        v = float(value)
        if 0 < abs(v) <= NO_VALUE_TINY and kind == "code":
            return "no", "no: numerical guard against division by zero or a flat score; changes a score by less than 1e-9"
    except ValueError:
        pass
    if kind == "config":
        if re.search(r"^(eda|store\.expected|gate|privacy|logs|fleet\.FLEET|readings\.PROFILE_ATTRS|ingest\.CATEGORY_KEYS|ingest\._NUM|ingest\._RANGE|ingest\.EXTRA_TABLES)\b|^extra_groups", name):
            return "no", "no: a check, a privacy list, an EDA setting or the name of a table or column group; it does not change a training row, a label or a score"
        if re.search(r"^(paths|plan|time_budget_hours|run_order|trim_order|disk_floor_gb|heavy_jobs_at_a_time|caffeinate|config_hash_ignore|tiers|marker_file|g6\.csv_prefix|files\.)", name):
            return "no", "no: run planning, file names or budgets; they decide when and where a job runs, not what it computes"
        if re.search(r"(^|\.)(pull|table|tables|file|files|path|paths|dir|prefix|saved_file|saved_meta|collection|names_dir|cols|columns|extra_columns|kind|source|sources|store_tables|"
                     r"pull_provenance|description|note|label|tag|optimiser|device|offline|dtype|export|graphml|json|nodes|relations|not_built|text_joiner|marker_file|config_file)(\.|\[|$)", name):
            return "no", "no: the name or location of a file, table or column, or a label; it selects where data is read from, not what is computed"
        if re.search(r"threads|n_jobs|batch|chunk|speed_sample|queries_per|smoke|memory", name):
            return "no", "no: runtime or smoke-scale setting; full-scale results do not depend on it" if "smoke" in name else "no: runtime setting (speed, memory)"
        if re.search(r"salt|seed|random|draw", name):
            return "yes", "yes: a different seed or salt draws a different sample or ordering (the choice is arbitrary but fixed)"
    for pat, why in YES_REASON:
        if re.search(pat, name):
            return "yes", why
    if kind == "config":
        return "yes", "yes: a setting of the frame, labels, data cleaning, detectors or tickets; a different value changes which rows are used or how a score is built"
    return "yes", "yes: a constant inside a model, score or selection step that is not tried in a grid"


def main():
    src = ROOT / "docs" / "parameters" / "fixed_values.csv"
    rows = list(csv.DictReader(src.open(encoding="utf-8")))
    out = []
    for r in rows:
        if r["why_basis"] != "none":
            continue
        yn, why = classify(r["kind"], r["area"], r["name"], str(r["value"]), r["location"])
        out.append({"area": r["area"], "kind": r["kind"], "name": r["name"], "value": r["value"], "location": r["location"], "could_change_results": f"{yn}: {why.split(': ', 1)[1] if ': ' in why else why}" if not why.startswith(("yes", "no")) else why})
    out.sort(key=lambda x: (x["area"], x["kind"], x["location"]))
    dst = ROOT / "docs" / "parameters" / "fixed_values_review.csv"
    with dst.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["area", "kind", "name", "value", "location", "could_change_results"])
        w.writeheader()
        w.writerows(out)
    yes = sum(1 for o in out if o["could_change_results"].startswith("yes"))
    print(f"{len(out)} rows reviewed: yes {yes}, no {len(out) - yes}")


if __name__ == "__main__":
    main()
