"""STEP 3C check 4 (save check): does a stored row of every contest hold everything a row must hold?

Part 1 reads one stored smoke row per setting kind of every contest (results/<contest>/_rows/*.json, scale smoke) and checks the fields; part 2 runs ONE job per contest through the
round engine (round R1, K 8, fold W39, smoke scale) in a temporary results folder and checks that its row also carries the round and the training weeks.
A row must hold: the setting, the resolved library values, every metric of its contest (with the thresholds and the confusion matrix where the contest has them), the counts of
rows and cases, the time and the peak memory, the code, config, frame and data hashes, the package versions, stage, scale, fold, seed, the round and training weeks (round rows)
and a predictions file. Writes docs/build_log/READINESS_save_check.csv (one line per contest and field problem) and prints a summary.
Run from the project root: EW_RESULTS_ROOT=<fresh folder> PYTHONPATH=src .venv/bin/python -m ew smoke; then
PYTHONPATH=src .venv/bin/python docs/build_log/scripts/save_check.py --results <that folder> [--rounds]
"""

from __future__ import annotations

import glob
import json
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

BINARY = {"roc_auc"}                    # contests decided by ROC-AUC on a 0/1 label (frames of PC rows)
BINARY_KEYS = ["roc_auc", "pr_auc", "brier", "cases", "rows", "threshold", "threshold_rule", "top_fraction", "top_fraction_threshold", "confusion_matrix",
               "confusion_matrix_top_fraction", "f1_best", "precision_at_top_fraction", "precision_at_50", "recall_at_50", "nab_standard"]
CLASS_KEYS = ["f1_macro", "f1_micro", "top1", "top3", "confusion_matrix", "n_classes", "n_valid_tickets", "n_train_tickets"]
OTHER_KEYS = {"mrr": ["mrr"], "recall_at_10": ["recall_at_10"], "pair_f1": ["pair_f1"], "top1": ["top1"], "neg_brier": ["brier"], "precision": ["precision"]}
NO_THRESHOLD = {"calibration", "lists", "duplicates", "retrieval", "vectordb", "kg"}      # their metrics have no alarm threshold; stated in the output
HASHES = ["code_hash", "config_hash", "frame_hash", "data_hash"]
ALWAYS = ["key", "run_id", "contest", "candidate", "family", "params_json", "tier", "stage", "scale", "fold", "seed", "n_train", "n_train_cases", "n_valid", "n_valid_cases",
          "metrics_json", "seconds", "peak_mb", "status", "started", "finished", "packages_json"] + HASHES


FRAME_CONTESTS = {"gap", "window", "metric_detectors", "log_detectors", "seq_detectors", "fusion", "predictor", "addons", "learning_curve", "a_plus_b", "macs", "extras", "variants"}
BASE_FRAME = ["roc_auc", "pr_auc", "brier", "cases", "rows", "threshold", "threshold_rule", "top_fraction", "top_fraction_threshold", "confusion_matrix", "confusion_matrix_top_fraction",
              "f1_best", "f1_macro", "f1_micro", "precision_at_top_fraction", "precision_at_50", "recall_at_50", "false_alarms_per_1000_pc_days_top_fraction"]
SPECIAL = {                          # contests whose rows are not PC frames: the metrics their task has (docs/PLAN.md section 10)
    "calibration": ["brier", "auc", "ece", "log_loss", "calibration_rows", "confusion_matrix", "threshold"],
    "lists": ["precision", "recall", "cases", "alerts", "size", "confusion_matrix", "threshold", "false_alarms_per_1000_pc_days"],
    "label_classifier": ["roc_auc", "pr_auc", "f1_macro", "f1_micro", "accuracy", "confusion_matrix", "threshold", "n_valid_tickets", "valid_positive_share"],
    "ticket_triage": ["roc_auc", "pr_auc", "brier", "threshold", "threshold_rule", "confusion_matrix", "f1_macro", "f1_micro", "rows", "cases", "precision_at_list", "n_valid_tickets", "n_train_tickets"],
    "fix_classifier": ["f1_macro", "f1_micro", "top1", "top3", "mrr", "confusion_matrix", "classes", "n_classes", "n_valid_tickets", "n_train_tickets", "reference_top1", "reference_top3"],
    "kg": ["f1_macro", "f1_micro", "top1", "top3", "mrr", "confusion_matrix", "classes", "n_classes", "n_valid_tickets", "reference_top1", "reference_top3"],
    "issue_type": ["f1_macro", "f1_micro", "top1", "top3", "mrr", "confusion_matrix", "classes", "cases_scored", "reference_top1", "reference_top3", "threshold"],
    "retrieval": ["mrr", "recall_at_1", "recall_at_3", "recall_at_5", "precision_at_3", "queries", "chance_precision"],
    "duplicates": ["pair_f1", "pair_precision", "pair_recall", "purity", "tickets", "linked_pairs", "share_grouped", "group_size_max"],
    "vectordb": ["recall_at_10"],
}


def required_metric_keys(contest: str, metric: str) -> list:
    if contest in SPECIAL:
        return list(SPECIAL[contest])
    keys = list(BASE_FRAME)
    from ew.core import config
    th = (config.load_contest_config(contest).get("thresholds") or {})
    if int(th.get("nab_train_sample", 0) or 0) > 0:
        keys += ["nab_standard", "nab_reward_low_fp_rate", "nab_reward_low_fn_rate", "nab_threshold"]
    if contest in ("log_detectors", "seq_detectors"):
        keys += ["roc_auc_critical", "roc_auc_ticket_3_9"]
    return keys


def check_row(row: dict, contest: str, metric: str, pred_dir: Path, rounds: bool = False) -> list:
    problems = []
    for k in ALWAYS:
        if k not in row or row[k] in (None, ""):
            problems.append(f"missing field {k}")
    body = json.loads(row.get("params_json") or "{}")
    if not isinstance(body.get("setting"), dict):
        problems.append("params_json has no setting")
    if "resolved" not in body:
        problems.append("params_json has no resolved block")
    if rounds:
        for k in ("round", "train_weeks"):
            if k not in body:
                problems.append(f"params_json has no {k}")
    m = json.loads(row.get("metrics_json") or "{}")
    if row.get("status") == "ok":
        for k in required_metric_keys(contest, metric):
            if k not in m:
                problems.append(f"missing metric {k}")
        if not str(row.get("peak_mb", "")).replace(".", "").isdigit() and not isinstance(row.get("peak_mb"), (int, float)):
            problems.append("peak_mb not a number")
        pk = json.loads(row.get("packages_json") or "{}")
        if len(pk) < 10:
            problems.append("packages_json lists fewer than 10 packages")
        for h in HASHES:
            if len(str(row.get(h, ""))) != 64:
                problems.append(f"{h} is not a sha256")
        pf = pred_dir / f"{row['key']}.parquet"
        if not pf.is_file() or pf.stat().st_size == 0:
            problems.append("no predictions file")
    else:
        problems.append(f"row status {row.get('status')}")
    return problems


def resolved_extra(row: dict) -> bool:
    body = json.loads(row["params_json"])
    return len(set(body.get("resolved") or {}) - set(body.get("setting") or {})) > 0


def part1(results: Path, contests: list) -> tuple:
    out, kinds, empty_resolved, skipped = [], {}, defaultdict(set), defaultdict(set)
    for c, metric in contests:
        files = sorted(glob.glob(str(results / c / "_rows" / "*.json")))
        seen_cand, n = set(), 0
        for f in files:
            r = json.load(open(f))
            if r.get("scale") != "smoke":
                continue
            if r.get("status") == "skipped":                      # a skip is allowed only with its stored reason
                if not str(r.get("reason_or_traceback", "")).strip():
                    out.append((c, r["candidate"], "skipped without a stored reason"))
                skipped[c].add(r["candidate"])
                continue
            if r.get("status") != "ok":
                out.append((c, r["candidate"], f"row status {r.get('status')}"))
                continue
            n += 1
            for p in check_row(r, c, metric, results / c / "predictions"):
                out.append((c, r["candidate"], p))
            if not resolved_extra(r):
                empty_resolved[c].add(r["candidate"])
            seen_cand.add(r["candidate"])
        kinds[c] = (n, len(seen_cand))
    print('  skipped with a stored reason:', {c: sorted(v) for c, v in skipped.items()})
    return out, kinds, empty_resolved


def part2(contests: list) -> list:
    """One fresh job per contest (the first setting) through the round engine in a temporary results folder (round R1, K 8, fold W39, smoke scale), so no stale stored row is read and the
    row carries the round and the training weeks. seq_detectors (it needs the Drain template events) runs through the plain runner with the smoke tag instead."""
    from ew.contest.grid import expand_grid
    from ew.core import config
    from ew.predictor import contests as CT
    from ew.rounds import context, spec as S
    from ew.rounds.runner import make_round_runner
    res = []
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["EW_RESULTS_ROOT"] = tmp
        spec = S.for_round("R1", k=8, folds=["2026-W39"])
        for c, metric in contests:
            try:
                s = expand_grid(config.load_contest_config(c))[0]
                if c == "seq_detectors":
                    os.environ["EW_SCORES_SCOPE"] = "smoke"
                    runner = CT.make_runner(c, f"save_check_{c}")
                    runner.run_jobs([s], "smoke", 1)
                    os.environ.pop("EW_SCORES_SCOPE", None)
                    base = Path(tmp) / c
                    rounds = False
                else:
                    with context.activate(spec):
                        runner = make_round_runner(c, spec)
                        runner.run_jobs([s], "smoke", 1, folds=["2026-W39"])
                    base = Path(tmp) / c / "rounds" / "R1"
                    rounds = True
                rows = [json.load(open(f)) for f in glob.glob(str(base / "_rows" / "*.json"))]
                if not rows:
                    res.append((c, s.candidate_name, "no row written"))
                for r in rows:
                    probs = check_row(r, c, metric, base / "predictions", rounds=rounds)
                    for p in probs:
                        res.append((c, r["candidate"], p))
                    if not probs:
                        res.append((c, r["candidate"], "ok" + ("" if rounds else " (plain runner: no round fields by design)") + f"; resolved extra keys: {resolved_extra(r)}"))
            except Exception as e:  # noqa: BLE001
                res.append((c, "-", f"job raised {type(e).__name__}: {str(e)[:160]}"))
    return res


def main() -> int:
    from ew.core import config, paths
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    contests = [(c, config.load_contest_config(c).get("metric", "roc_auc")) for c in order]
    results = Path(sys.argv[sys.argv.index("--results") + 1]) if "--results" in sys.argv else paths.get_results_dir()
    problems, kinds, empty = ([], {}, {}) if "--no-stored" in sys.argv else part1(results, contests)
    print(f"part 1: every stored smoke row of {results.name} (--results DIR: a folder written by one fresh `ew smoke` run, so every row is of the code now)")
    for c, (n, k) in kinds.items():
        print(f"  {c:18s} {n:4d} rows {k:3d} candidates")
    by = defaultdict(set)
    for c, cand, p in problems:
        by[(c, p)].add(cand)
    for (c, p), cands in sorted(by.items()):
        print(f"  PROBLEM {c}: {p} ({len(cands)} candidates: {', '.join(sorted(cands))[:100]})")
    print("  resolved block equal to the setting (no library object; listed, not a failure):")
    for c, cands in empty.items():
        print(f"    {c}: {', '.join(sorted(cands))}")
    rows = [{"part": 1, "contest": c, "candidate": cand, "problem": p} for c, cand, p in problems]
    if "--rounds" in sys.argv:
        p2 = part2(contests)
        print("part 2: one round job per contest")
        for c, cand, msg in p2:
            print(f"  {c:18s} {cand:28s} {msg}")
        rows += [{"part": 2, "contest": c, "candidate": cand, "problem": msg} for c, cand, msg in p2]
    pd.DataFrame(rows, columns=["part", "contest", "candidate", "problem"]).to_csv(ROOT / "docs" / "build_log" / "READINESS_save_check.csv", index=False)
    return 1 if any(r["part"] == 2 and not r["problem"].startswith("ok") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
