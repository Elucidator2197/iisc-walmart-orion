"""Synthetic stored results for the tests of the report (AG8, gate G7): rows, saved predictions and winner files for every contest the report reads, written with the real
ResultStore into the results/ of a temporary root, in the formats the real contests write. Nothing here is a real result and nothing of the real project is read.

Four forward folds, two seeds. Every layer scores the same fake rows of a fold (so paired tests have shared rows); a layer's strength is the shift it adds to the score of a case.
`build(results_dir, fix_winner=...)` returns the facts the tests assert on. Rows are written with fake hashes: the tests count rows by status (`counted_by_status`), the way
the report counts them when the hashes of a real frame are not available.
"""

from __future__ import annotations

import json
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

from ew.contest import current as CU
from ew.contest.store import ResultStore
from ew.core import hashing, paths

FOLDS = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
SEEDS = [0, 1]
FRAME, DATA, CODE, CONFIG = "a" * 64, "b" * 64, "c" * 64, "d" * 64
CLASSES = ["Disk", "Boot", "Hardware"]
N_ROWS = 90


def counted_by_status(rows: pd.DataFrame, contest: str) -> pd.Series:
    """`reasons_of` for ew.report.sources.Sources: a row counts when its status is ok (the fake rows carry fake hashes)."""
    return CU.reasons(rows, None)


def fold_rows(fold: str):
    """(pc_keys, ref_days, labels) of the fake validation rows of a fold: the same for every layer."""
    rng = np.random.RandomState(zlib.crc32(fold.encode()))
    y = (rng.rand(N_ROWS) < 0.25).astype(int)
    y[:6] = 1
    return [f"{fold}-pc{i:03d}" for i in range(N_ROWS)], ["2026-03-07"] * N_ROWS, y


def scores(y: np.ndarray, shift: float, seed: int) -> np.ndarray:
    return np.random.RandomState(seed).normal(size=len(y)) + shift * y


def tier_counts(y: np.ndarray, s: np.ndarray, k: int) -> Dict[str, int]:
    top = np.argsort(-s, kind="mergesort")[:k]
    tp = int(y[top].sum())
    fn = int(y.sum()) - tp
    return {"tn": int(len(y) - k - fn), "fp": int(k - tp), "fn": fn, "tp": tp}


def layer_metrics(y: np.ndarray, s: np.ndarray, seed: int) -> Dict[str, Any]:
    """Fold metrics with every key the report reads (the real contests store these and more)."""
    rng = np.random.RandomState(seed + 7)
    top = np.argsort(-s, kind="mergesort")[:20]
    high, elev = tier_counts(y, s, 5), tier_counts(y, s, 20)
    p = 1.0 / (1.0 + np.exp(-s))
    return {"roc_auc": float(roc_auc_score(y, s)), "pr_auc": float(average_precision_score(y, s)), "precision_at_top_fraction": float(y[top[:5]].mean()),
            "precision_at_50": float(y[top].mean()), "recall_at_50": float(y[top].sum() / y.sum()), "f1_best": float(rng.rand()), "f1_macro": float(rng.rand()),
            "f1_micro": float(rng.rand()), "brier": float(np.mean((p - y) ** 2)), "brier_weighted": float(np.mean((p - y) ** 2)), "fleet_precision_top_share": float(rng.rand() / 2),
            "false_alarms_per_1000_pc_days_top_fraction": float(rng.rand() * 100), "false_alarms_per_1000_pc_days_best_f1": float(rng.rand() * 100),
            "false_alarms_per_1000_pc_days_list": float(rng.rand() * 100), "lead_time_median_days": float(3 + rng.rand() * 9), "lead_time_mean_days": float(3 + rng.rand() * 9),
            "lead_time_n": int(elev["tp"]), "nab_standard": float(-rng.rand() * 100), "nab_reward_low_fp_rate": float(-rng.rand() * 100), "nab_reward_low_fn_rate": float(-rng.rand() * 100),
            "cases": int(y.sum()), "rows": int(len(y)), "tier_high": high, "tier_elevated": elev, "confusion_matrix": [[high["tn"], high["fp"]], [high["fn"], high["tp"]]],
            "threshold": 0.5, "rows_scored": int(len(y)), "rows_missing": 0}


class Writer:
    """Writes rows and predictions through the real ResultStore."""

    def __init__(self) -> None:
        self.stores: Dict[str, ResultStore] = {}
        self.n_rows = 0

    def add(self, contest: str, candidate: str, setting: Dict[str, Any], fold: str, seed: int, metrics: Optional[Dict[str, Any]], preds: Optional[pd.DataFrame] = None, *,
            scale: str = "full", reference: bool = False, rank: int = 1, family: Optional[str] = None, status: str = "ok", reason: str = "", stage: int = 0,
            resolved: Optional[Dict[str, Any]] = None, n_valid_cases: int = 0) -> str:
        key = hashing.sha256_str("|".join([contest, candidate, hashing.canonical_json(setting), fold, str(seed), scale]))
        params: Dict[str, Any] = {"setting": setting, "reference": reference, "simplicity_rank": rank}
        if resolved is not None:
            params["resolved"] = resolved
        row = {"key": key, "run_id": "fixture", "contest": contest, "candidate": candidate, "family": family or candidate, "params_json": hashing.canonical_json(params), "tier": 1,
               "stage": stage, "scale": scale, "variant_json": "{}", "fold": fold, "seed": seed, "n_train": 500, "n_train_cases": 120, "n_valid": N_ROWS, "n_valid_cases": n_valid_cases,
               "metrics_json": hashing.canonical_json(metrics or {}), "seconds": 1.5, "peak_mb": 120.0, "status": status, "reason_or_traceback": reason, "frame_hash": FRAME,
               "data_hash": DATA, "code_hash": CODE, "config_hash": CONFIG, "packages_json": "{}", "started": "2026-10-26T00:00:00", "finished": "2026-10-26T00:00:01"}
        store = self.stores.setdefault(contest, ResultStore(contest))
        store.add_row(row, preds if status == "ok" else None, expected_frame_hash=FRAME)
        self.n_rows += 1
        return key

    def layer(self, contest: str, candidate: str, setting: Dict[str, Any], shift: float, *, scale: str = "full", folds: List[str] = FOLDS, seeds: List[int] = SEEDS,
              extra: Optional[Dict[str, Any]] = None, **kw: Any) -> None:
        """One row per fold and seed of a detector, fusion or predictor setting: fake scores of strength `shift`, their metrics (and `extra` ones) and predictions."""
        for fold in folds:
            pc, day, y = fold_rows(fold)
            for seed in seeds:
                s = scores(y, shift, zlib.crc32(f"{contest}{candidate}{fold}{seed}{shift}".encode()) % (2 ** 31))
                preds = pd.DataFrame({"pc_key": pc, "ref_day": day, "label": y, "score": s})
                self.add(contest, candidate, setting, fold, seed, {**layer_metrics(y, s, seed), **(extra or {})}, preds, scale=scale, n_valid_cases=int(y.sum()), **kw)


def write_json(path: Path, body: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=2), encoding="utf-8")


def selector_winner(contest: str, candidate: str, params: Dict[str, Any], reference: bool = False) -> Dict[str, Any]:
    return {"contest": contest, "scale": "full", "not_for_freeze": False, "setting": {"candidate": candidate, "family": candidate, "params": params, "reference": reference},
            "rule": "highest_mean", "numbers": {"mean_metric": 0.8, "fold_scores": {}, "seeds": SEEDS}, "tie_flag": False}


def detector_winner(contest: str, candidate: str, setting: Dict[str, Any]) -> Dict[str, Any]:
    return {"contest": contest, "scale": "full", "not_for_freeze": False, "metric": "roc_auc", "rule": "highest_mean", "tie_flag": False,
            "winner": {"candidate": candidate, "setting": setting, "mean_metric": 0.8, "fold_scores": {}, "seeds": SEEDS, "reference": False, "detector_id": f"{candidate}__fixture"}}


def classifier_rows(w: Writer, contest: str, candidate: str, setting: Dict[str, Any], accuracy: float, *, reference: bool = False, rank: int = 1, scale: str = "full") -> None:
    """Ticket-side rows: class predictions with their confusion matrix, the simple rule's accuracy beside them, and the saved answers."""
    for fold in FOLDS[:2]:
        n = 60
        rng = np.random.RandomState(zlib.crc32(fold.encode()))
        true = np.array(CLASSES)[rng.randint(0, 3, n)]
        for seed in SEEDS:
            r = np.random.RandomState(zlib.crc32(f"{contest}{candidate}{fold}{seed}".encode()) % (2 ** 31))
            pred = np.where(r.rand(n) < accuracy, true, np.array(CLASSES)[r.randint(0, 3, n)])
            if candidate == "most_common_fix":
                pred = np.array([CLASSES[0]] * n)
            cm = confusion_matrix(true, pred, labels=CLASSES).tolist()
            m = {"top1": float((true == pred).mean()), "top3": 1.0, "mrr": float(0.5 + (true == pred).mean() / 2), "f1_macro": float(r.rand()), "f1_micro": float(r.rand()),
                 "classes": CLASSES, "confusion_matrix": cm, "reference_top1": float((true == CLASSES[0]).mean()), "reference_top3": 1.0, "n_valid_tickets": n,
                 "cases_scored": n, "n_classes": 3, "precision_at_3_cases": float(r.rand()), "recall_at_5_cases": float(r.rand())}
            preds = pd.DataFrame({"pc_key": [f"{fold}-t{i:03d}" for i in range(n)], "ref_day": ["2026-03-07"] * n, "label": (true == pred).astype(int), "score": r.rand(n),
                                  "true_class": true, "pred_class": pred, "correct_top1": (true == pred), "correct_top3": [True] * n})
            w.add(contest, candidate, setting, fold, seed, m, preds, reference=reference, rank=rank, scale=scale)


def build(results: Path, fix_winner: str = "text_logistic", with_locked: bool = True) -> Dict[str, Any]:
    """Write the fake results of every contest into `results` (the results/ of the active temporary root) and return the facts the tests assert on."""
    w = Writer()
    facts: Dict[str, Any] = {"folds": FOLDS, "seeds": SEEDS}
    wp = lambda c: paths.get_winner_path(c, "full")            # noqa: E731

    # ---- detectors, fusion, predictor, A+B
    w.layer("metric_detectors", "ocsvm", {"gamma": "scale", "nu": 0.01}, 1.3)
    w.layer("metric_detectors", "cusum", {"base_days": 7, "h": 3, "k": 0.5}, 0.8, rank=2)
    write_json(wp("metric_detectors"), detector_winner("metric_detectors", "ocsvm", {"gamma": "scale", "nu": 0.01}))
    w.layer("log_detectors", "count_pca", {"n_components": 5}, 1.0, rank=2)
    w.layer("log_detectors", "simple_rule_any_critical", {"rule": "any_critical"}, 0.5)
    w.layer("log_detectors", "simple_rule_volume", {"rule": "volume"}, 0.3)
    write_json(wp("log_detectors"), detector_winner("log_detectors", "count_pca", {"n_components": 5}))
    w.layer("seq_detectors", "markov", {"order": 1}, 0.4, folds=FOLDS[2:])
    write_json(wp("seq_detectors"), detector_winner("seq_detectors", "markov", {"order": 1}))
    for inputs, shift in (("top1", 1.5), ("top3", 1.6)):
        for method in ("average", "logistic"):
            for fold in FOLDS:
                pc, day, y = fold_rows(fold)
                for seed in SEEDS:
                    s = scores(y, shift if method == "average" else shift - 0.3, zlib.crc32(f"fusion{method}{inputs}{fold}{seed}".encode()) % (2 ** 31))
                    m = layer_metrics(y, s, seed)
                    m.update(best_single_auc_all_rows=float(roc_auc_score(y, scores(y, 1.3, 11))), single_auc_all_rows={"ocsvm__fixture": 0.8, "count_pca__fixture": 0.7}, input_set=inputs)
                    w.add("fusion", method, {"inputs": inputs}, fold, seed, m, pd.DataFrame({"pc_key": pc, "ref_day": day, "label": y, "score": s}), n_valid_cases=int(y.sum()))
    write_json(wp("fusion"), {"contest": "fusion", "scale": "full", "not_for_freeze": False, "passed_all_rows": True,
                              "best_fusion_all_rows": {"setting": {"inputs": "top3", "method": "average"}, "all_rows": {"mean_auc": 0.9, "gain": 0.1, "better_folds": 4, "passed": True}}})
    lr = {"C": 0.1, "class_weight": "balanced", "penalty": "l1", "profile_codes": False}
    w.layer("predictor", "logistic_regression", lr, 1.8, rank=2)
    w.layer("predictor", "random_forest", {"n_estimators": 400, "profile_codes": False}, 1.7, reference=True, rank=3)
    w.layer("predictor", "dummy_prior", {}, 0.0, rank=1)
    write_json(wp("predictor"), selector_winner("predictor", "logistic_regression", lr))
    w.layer("predictor", "logistic_regression", lr, 1.8, scale="dev", seeds=[0], rank=2)                      # the dev screen: the same winner, and a setting only the dev screen ran
    w.layer("predictor", "logistic_regression", {**lr, "C": 1.0}, 1.7, scale="dev", seeds=[0], rank=2)
    for test_set, shift in (("none", 1.8), ("top1", 1.9), ("top3", 2.0)):
        w.layer("a_plus_b", "logistic_regression", {**lr, "score_set": test_set, "part": "test"}, shift, reference=(test_set == "none"), rank=2)
    ab_setting = {**lr, "score_set": "top3", "part": "finalists"}
    w.layer("a_plus_b", "logistic_regression", ab_setting, 2.0, rank=2)
    write_json(wp("a_plus_b"), {"contest": "a_plus_b", "scale": "full", "not_for_freeze": False, "adopted": True, "rule": {"min_gain": 0.02, "folds_better": 3},
                                "part1": {"sets": {"top1": {"passed": False}, "top3": {"passed": True}}, "passed": ["top3"], "best": "top3"},
                                "part2": {"family": "logistic_regression", "winner": {"candidate": "logistic_regression", "family": "logistic_regression", "setting": ab_setting}}})

    # ---- studies of the frame: gap, window, add-ons (a dev and a full scale each)
    for contest, cand in (("gap", "gap_forest"), ("window", "window_forest")):
        for scale in ("dev", "full"):                                           # the second setting leads at dev and trails at full: the family verdict is `not trusted`
            w.layer(contest, cand, {"min_days": 7, "window_days": 45}, 1.5 if scale == "dev" else 2.2, scale=scale, seeds=[0], reference=True)
            w.layer(contest, cand, {"min_days": 7, "window_days": 30}, 2.4 if scale == "dev" else 1.0, scale=scale, seeds=[0], rank=2)
        write_json(wp(contest), {"contest": contest, "scale": "full", "not_for_freeze": False, "default_changed": False})
    for scale in ("dev", "full"):
        w.layer("addons", "addon_forest", {"group": "ledger_system_events", "with_group": False}, 1.5, scale=scale, seeds=[0], reference=True)
        w.layer("addons", "addon_forest", {"group": "ledger_system_events", "with_group": True}, 1.7, scale=scale, seeds=[0], rank=2)
    write_json(wp("addons"), {"contest": "addons", "scale": "full", "not_for_freeze": False, "kept": ["ledger_system_events"], "groups": {"ledger_system_events": {"kept": True}}})

    # ---- calibration, lists, learning curve
    for method, rank in (("none", 1), ("platt", 2), ("isotonic", 3)):
        for fold in FOLDS:
            pc, day, y = fold_rows(fold)
            for seed in SEEDS:
                if fold == FOLDS[0]:
                    w.add("calibration", method, {"method": method}, fold, seed, None, status="skipped", reason="no earlier saved predictions to fit the calibrator on", reference=(method == "none"), rank=rank)
                    continue
                r = np.random.RandomState(zlib.crc32(f"cal{method}{fold}{seed}".encode()) % (2 ** 31))
                p = np.clip(0.25 + 0.4 * (y - 0.25) * (1.0 if method != "none" else 0.5) + r.normal(0, 0.1, len(y)), 0.01, 0.99)
                m = {"brier": float(np.mean((p - y) ** 2)), "neg_brier": float(-np.mean((p - y) ** 2)), "brier_weighted": float(np.mean((p - y) ** 2)), "raw_brier": 0.25, "log_loss": 0.5,
                     "ece": float(r.rand() / 10), "ece_mass": float(r.rand() / 10), "slope": 1.0, "intercept": 0.0, "calibration_rows": 200, "mean_pred": float(p.mean()), "observed": float(y.mean())}
                w.add("calibration", method, {"method": method}, fold, seed, m, pd.DataFrame({"pc_key": pc, "ref_day": day, "label": y, "score": p}), reference=(method == "none"), rank=rank)
    write_json(wp("calibration"), selector_winner("calibration", "platt", {"method": "platt"}))
    designs = [(c, size, h) for c in ("weekly", "daily") for size in (50, 100) for h in (7, 14)]
    for i, (cadence, size, h) in enumerate(designs):
        for fold in FOLDS:
            pc, day, y = fold_rows(fold)
            for seed in SEEDS:
                m = {"precision": 0.2 + 0.001 * i, "recall": min(1.0, size / 200 + 0.01 * i), "lift": 1.5, "alerts": 40 + size, "lists": 4, "false_alarms_per_1000_pc_days": 3.0, "median_warning_days": 6.0,
                     "share_of_cases_with_lead_over_horizon": 0.4, "size": size, "horizon": h, "cadence": cadence, "true_positives": 10, "roc_auc": 0.7}
                w.add("lists", f"list_{cadence}_{size}_{h}d", {"cadence": cadence, "size": size, "horizon": h}, fold, seed, m,
                      pd.DataFrame({"pc_key": pc, "ref_day": day, "label": y, "score": scores(y, 1.0, 5)}), family="list", reference=(cadence, size, h) == ("weekly", 50, 14), rank=i + 1)
    write_json(wp("lists"), {"contest": "lists", "scale": "full", "not_for_freeze": False, "changed": False,
                             "tied_groups": [{"designs": [{"cadence": "weekly", "horizon": 7, "size": 50}, {"cadence": "weekly", "horizon": 14, "size": 50}]}]})
    for weeks in (5, 9, None):
        w.layer("learning_curve", "curve_forest", {"train_weeks": weeks, "model": "reference"}, 1.0 + (0.2 if weeks is None else 0.05 * (weeks or 0)), reference=weeks is None, seeds=[0],
                extra={"train_weeks_used": weeks if weeks is not None else 30})
    write_json(wp("learning_curve"), {"contest": "learning_curve", "scale": "full", "not_for_freeze": False, "changed_setting": False, "curve": []})

    # ---- ticket side, knowledge graph, retrieval, vector database, duplicates, label classifier
    classifier_rows(w, "fix_classifier", "most_common_fix", {}, 0.0, reference=True)
    classifier_rows(w, "fix_classifier", "text_logistic", {"C": 1.0}, 0.8, rank=2)
    classifier_rows(w, "fix_classifier", "nearest_tickets", {"k": 1, "weighting": "uniform"}, 0.6, rank=3)
    winner = {"setting": {} if fix_winner == "most_common_fix" else {"C": 1.0}, "candidate": fix_winner, "mean_metric": 0.5, "fold_scores": {}, "seeds": SEEDS, "reference": fix_winner == "most_common_fix"}
    write_json(wp("fix_classifier"), {"contest": "fix_classifier", "scale": "full", "not_for_freeze": False, "winner": winner, "settings": []})
    classifier_rows(w, "issue_type", "issue_logistic", {"model": "logistic_regression"}, 0.7, reference=True)
    classifier_rows(w, "issue_type", "issue_forest", {"model": "random_forest"}, 0.75, rank=2)
    write_json(wp("issue_type"), selector_winner("issue_type", "issue_forest", {"model": "random_forest"}))
    kg_settings = [("most_common_fix", {}, 0.0, True), ("tfidf_nearest_cases", {"k": 5}, 0.8, False), ("text_plus_graph", {"graph_weight": 0.3, "k": 15}, 0.6, False)]
    listed = []
    for name, setting, acc, ref in kg_settings:
        classifier_rows(w, "kg", name, setting, acc, reference=ref)
        listed.append({"candidate": name, "setting": setting, "reference": ref, "mcnemar_p": 7.4e-9 if name == "tfidf_nearest_cases" else 0.38, "beats_reference": name == "tfidf_nearest_cases"})
    write_json(wp("kg"), {"contest": "kg", "scale": "full", "not_for_freeze": False, "winner": {"candidate": "tfidf_nearest_cases", "setting": {"k": 5}}, "settings": listed})
    for name, acc in (("random_past_ticket", 0.2), ("tfidf_cosine", 0.8), ("embedding_cosine", 0.75)):
        for fold in FOLDS[:2]:
            m = {"mrr": acc, "precision_at_3": acc / 2, "recall_at_1": acc, "recall_at_3": acc + 0.1, "recall_at_5": acc + 0.15, "queries": 50, "memory_tickets": 400}
            w.add("retrieval", name, {}, fold, 0, m, pd.DataFrame({"pc_key": ["q"], "ref_day": ["2026-03-07"], "label": [1], "score": [acc]}), family=name)
    write_json(wp("retrieval"), {"contest": "retrieval", "scale": "full", "not_for_freeze": False, "serving_choice": "tfidf_cosine"})
    w.add("vectordb", "hnsw", {"M": 16, "ef": 50}, FOLDS[0], 0, None, status="skipped", reason="no HNSW job ran: hnswlib is not installed (OQ-51)")
    write_json(wp("vectordb"), {"contest": "vectordb", "scale": "full", "not_for_freeze": False, "winner": None, "status": "not measured", "reason": "not measured: hnswlib is not installed", "settings": []})
    lib = pd.DataFrame([{"library": "hnswlib", "module": "hnswlib", "installed": False, "version": "", "study_coded": True, "used": False, "why": "not installed", "checked": "x"},
                        {"library": "faiss-cpu", "module": "faiss", "installed": False, "version": "", "study_coded": False, "used": False, "why": "not installed", "checked": "x"}])
    paths.get_table_path("vectordb", "index_library").parent.mkdir(parents=True, exist_ok=True)
    lib.to_csv(paths.get_table_path("vectordb", "index_library"), index=False)
    for cand, f1 in (("average_link", 0.4), ("leader", 0.3)):
        for i, thr in enumerate((0.5, 0.6)):
            m = {"pair_f1": f1 - 0.01 * i, "pair_precision": 0.5, "pair_recall": 0.4, "purity": 0.8, "chance_purity": 0.5, "share_grouped": 0.3, "groups_of_2plus": 20, "group_size_median": 2.0,
                 "group_size_p95": 5.0, "group_size_max": 9, "tickets": 300}
            w.add("duplicates", cand, {"threshold": thr}, FOLDS[1], 0, m, pd.DataFrame({"pc_key": ["t"], "ref_day": ["2026-03-07"], "label": [1], "score": [0.5]}), family=cand, reference=(cand == "leader"), rank=i + 1)
    for cand, auc in (("minilm_logistic", 0.97), ("complement_nb", 0.95)):
        m = {"roc_auc": auc, "pr_auc": auc - 0.05, "f1_macro": 0.8, "f1_micro": 0.85, "accuracy": 0.9, "n_valid_templates": 200}
        w.add("label_classifier", cand, {"C": 0.1}, FOLDS[1], 0, m, pd.DataFrame({"pc_key": ["t"], "ref_day": ["2026-03-07"], "label": [1], "score": [0.5]}), family=cand)

    # ---- variants and the locked test
    for name, shift in (("B", 1.8), ("A+B", 1.8), ("A", 1.5)):
        w.layer("variants", name, {"variant": name}, shift, reference=(name == "B"), rank={"B": 1, "A+B": 2, "A": 3}[name])
    write_json(wp("variants"), {"contest": "variants", "scale": "full", "not_for_freeze": False, "served": "B", "variants": {},
                                "decisions": [{"variant": "A+B", "against": "B", "rule": "add-on rule", "gain": 0.0123, "better_folds": 2, "status": "failed", "passed": False},
                                              {"variant": "A", "against": "B", "rule": "switching rule", "gain": -0.2, "better_folds": 0, "status": "failed", "passed": False}],
                                "orders": {"roc_auc": ["B", "A+B", "A"], "pr_auc": ["A+B", "B", "A"]}, "disagreement": [{"measure": "pr_auc", "order": ["A+B", "B", "A"], "text": "PR-AUC orders them differently."}]})
    if with_locked:
        store = paths.get_locked_store_name("full")
        for which, fold, stage, label in (("test", "2026-W40+2026-W41", 1, "locked test"), ("live", "2026-W42+2026-W43", 2, "live check")):
            for name, shift in (("B", 1.8), ("A+B", None), ("A", 1.5)):
                resolved = {"model_sha256": hashing.sha256_str(name + which), "set_label": label, "calibration": "platt"}
                if shift is None:
                    w.add(store, name, {}, fold, 0, None, status="skipped", reason="A+B was not adopted at the freeze", stage=stage, resolved=resolved)
                    continue
                pc, day, y = fold_rows(FOLDS[3])
                s = scores(y, shift, zlib.crc32((name + which).encode()))
                m = layer_metrics(y, s, 0)
                m.update(seen={"rows": 60, "cases": 12, "roc_auc": 0.8, "pr_auc": 0.5}, unseen={"rows": 30, "cases": 8, "roc_auc": 0.7, "pr_auc": 0.4}, calibrated={"brier": 0.1, "brier_weighted": 0.1})
                w.add(store, name, {}, fold, 0, m, pd.DataFrame({"pc_key": pc, "ref_day": day, "label": y, "score": s}), stage=stage, resolved=resolved, n_valid_cases=int(y.sum()))

    # ---- files that are not rows
    eda = paths.get_results_dir() / "eda"
    eda.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"week": ["2026-W05", "2026-W06"], "label": [0, 1], "rows": [100, 20], "gap_counts": [0.0, -0.03], "gap_text": [0.0, 0.01], "max_gap_allowed": [0.02, 0.02],
                  "exceeds": [False, True]}).to_csv(eda / "log_availability_by_label.csv", index=False)
    pd.DataFrame({"contest": ["gap", "gap", "window"], "status": ["ok", "ok", "failed"], "seconds": [1.0, 2.0, 3.0]}).to_csv(paths.get_probe_audit_path(), index=False)
    kg = paths.get_kg_dir("full")
    kg.mkdir(parents=True, exist_ok=True)
    write_json(kg / "graph_counts.json", {"2026-W37": {"nodes": {"pc": 100, "ticket": 120, "issue_type": 5, "symptom": 28, "fix": 11, "app": 600, "driver": 220, "operating_system": 7, "hardware_model": 83},
                                                       "relations": {"HAD": 120, "SHOWED": 900, "IS_TYPE": 120, "PRECEDED_BY": 900, "INDICATES": 21, "RESOLVED_BY": 80, "HAS_APP": 3000,
                                                                     "HAS_DRIVER": 1000, "RUNS": 90, "IS_MODEL": 90}}})
    facts["rows_written"] = w.n_rows
    return facts
