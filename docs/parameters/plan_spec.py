"""The grids docs/PLAN.md states, typed from PLAN sections 4 to 9 (the only hand-typed numbers of the inventory; each entry cites its section).

Used by build_documents.py to compare the plan with configs/contests/*.yaml. `full` = the parameter values of the plan's full grid (a cross product);
`t1` = a list of cross products whose union is the plan's Tier 1 subset; `count` / `t1_count` are the numbers the plan prints. A parameter named in `ignore`
is left out of the comparison (profile_codes is false in every B setting: decision AG4-3).
"""

from __future__ import annotations

from typing import Any, Dict, List

NONE = None

# (contest, candidate) -> {"section", "full": {param: [values]}, "t1": [{param: [values]}], "count", "t1_count", "fixed": {param: value}}
PLAN: Dict[tuple, Dict[str, Any]] = {
    ("predictor", "dummy_prior"): {"section": "4.1", "full": {"strategy": ["prior"]}, "t1": [{"strategy": ["prior"]}], "count": 1, "t1_count": 1},
    ("predictor", "gaussian_nb"): {"section": "4.1", "full": {"var_smoothing": [1e-9, 1e-8, 1e-7, 1e-6]}, "t1": [{"var_smoothing": [1e-9, 1e-8, 1e-7, 1e-6]}], "count": 4, "t1_count": 4},
    ("predictor", "logistic_regression"): {"section": "4.1", "full": {"C": [0.03, 0.1, 0.3, 1, 3, 10, 30, 100], "penalty": ["l1", "l2"], "class_weight": ["balanced", None]},
                                           "t1": [{"C": [0.1, 1, 10], "penalty": ["l1", "l2"], "class_weight": ["balanced", None]}], "count": 32, "t1_count": 12},
    ("predictor", "linear_svm"): {"section": "4.1", "full": {"C": [0.03, 0.1, 0.3, 1, 3, 10, 30, 100], "class_weight": ["balanced", None]},
                                  "t1": [{"C": [0.03, 0.1, 0.3, 1], "class_weight": ["balanced"]}], "count": 16, "t1_count": 4},
    ("predictor", "sgd"): {"section": "4.1", "full": {"loss": ["log_loss", "hinge", "modified_huber"], "alpha": [1e-5, 1e-4, 1e-3, 1e-2], "penalty": ["l2", "l1", "elasticnet"],
                                                      "class_weight": ["balanced", None]},
                           "t1": [{"loss": ["log_loss"], "alpha": [1e-5, 1e-4, 1e-3, 1e-2], "penalty": ["l2", "elasticnet"], "class_weight": ["balanced"]}], "count": 72, "t1_count": 8},
    ("predictor", "knn"): {"section": "4.1", "full": {"n_neighbors": [5, 15, 25, 45], "weights": ["uniform", "distance"], "metric": ["euclidean", "manhattan"]},
                           "t1": [{"n_neighbors": [15, 45], "weights": ["distance"], "metric": ["euclidean", "manhattan"]}], "count": 16, "t1_count": 4, "fixed": {"train_sample": 50000},
                           "note": "plan: the 50,000-row training sample is named for the Tier 1 subset; the code applies it to all 16 (OQ-31)"},
    ("predictor", "decision_tree"): {"section": "4.1", "full": {"max_depth": [5, 10, 20, None], "min_samples_leaf": [1, 5, 20], "criterion": ["gini", "entropy"], "class_weight": ["balanced", None]},
                                     "t1": [{"max_depth": [5, 10, 20], "min_samples_leaf": [5, 20], "criterion": ["entropy"], "class_weight": ["balanced"]}], "count": 48, "t1_count": 6},
    ("predictor", "random_forest"): {"section": "4.1", "full": {"n_estimators": [200, 400], "max_depth": [10, 20, None], "min_samples_leaf": [1, 5], "max_features": ["sqrt", 0.3],
                                                                "class_weight": ["balanced", "balanced_subsample"]},
                                    "t1": [{"n_estimators": [400], "max_depth": [10, 20, None], "min_samples_leaf": [1, 5], "max_features": ["sqrt", 0.3], "class_weight": ["balanced"]}],
                                    "count": 48, "t1_count": 12},
    ("predictor", "extra_trees"): {"section": "4.1", "full": {"n_estimators": [200, 400], "max_depth": [10, 20, None], "min_samples_leaf": [1, 5], "class_weight": ["balanced", "balanced_subsample"]},
                                   "t1": [{"n_estimators": [400], "max_depth": [20, None], "min_samples_leaf": [1, 5], "class_weight": ["balanced"]}], "count": 24, "t1_count": 4},
    ("predictor", "hist_gradient_boosting"): {"section": "4.1", "full": {"learning_rate": [0.03, 0.1, 0.3], "max_iter": [200, 400], "max_depth": [None, 6, 12], "l2_regularization": [0.0, 1.0]},
                                              "t1": [{"learning_rate": [0.03, 0.1], "max_iter": [200], "max_depth": [6, 12], "l2_regularization": [0.0, 1.0]}], "count": 36, "t1_count": 8},
    ("predictor", "lightgbm"): {"section": "4.1", "full": {"learning_rate": [0.03, 0.1], "n_estimators": [200, 400], "num_leaves": [15, 31, 63], "min_child_samples": [20, 50],
                                                           "class_weight": ["balanced", None]},
                                "t1": [{"learning_rate": [0.03], "n_estimators": [200, 400], "num_leaves": [15, 31], "min_child_samples": [20, 50], "class_weight": [None]}], "count": 48, "t1_count": 8},
    ("predictor", "xgboost"): {"section": "4.1", "full": {"learning_rate": [0.03, 0.1], "n_estimators": [200, 400], "max_depth": [3, 6, 9], "min_child_weight": [1, 5], "subsample": [0.8, 1.0]},
                               "t1": [{"learning_rate": [0.03], "n_estimators": [200, 400], "max_depth": [3, 6], "min_child_weight": [1, 5], "subsample": [0.8, 1.0]}], "count": 48, "t1_count": 16},
    # 5.1 metric detectors
    ("metric_detectors", "iforest"): {"section": "5.1", "full": {"n_estimators": [100, 300, 500], "max_samples": [256, 0.5, "auto"], "max_features": [1.0, 0.5]},
                                      "t1": [{"n_estimators": [300], "max_samples": [256, "auto"], "max_features": [1.0]}], "count": 18, "t1_count": 2,
                                      "note": "plan T1 says '300 trees, max_samples 256 and auto'; max_features 1.0 is the build's reading (OQ-38)"},
    ("metric_detectors", "pca"): {"section": "5.1", "full_union": [{"mode": ["n_components"], "value": [5, 10, 20]}, {"mode": ["variance"], "value": [0.8, 0.9, 0.95]}],
                                  "t1": [{"mode": ["variance"], "value": [0.9]}, {"mode": ["n_components"], "value": [10]}], "count": 6, "t1_count": 2},
    ("metric_detectors", "unusual_count"): {"section": "5.1", "full": {"percentile": [80, 90, 95]}, "t1": [{"percentile": [80, 90, 95]}], "count": 3, "t1_count": 3},
    ("metric_detectors", "cusum"): {"section": "5.1", "full": {"base_days": [7, 14], "k": [0.25, 0.5, 1.0], "h": [3, 4, 5]}, "t1": [{"base_days": [7], "k": [0.5], "h": [3, 4, 5]}], "count": 18, "t1_count": 3},
    ("metric_detectors", "zscore"): {"section": "5.1", "full": {"k": [2, 3, 4], "combine": ["max", "mean_top3"]}, "t1": [{"k": [2, 3, 4], "combine": ["max", "mean_top3"]}], "count": 6, "t1_count": 6},
    ("metric_detectors", "ewma"): {"section": "5.1", "full": {"lambda": [0.1, 0.2, 0.3], "limit": [2.5, 3.0]}, "t1": [{"lambda": [0.1, 0.2, 0.3], "limit": [2.5, 3.0]}], "count": 6, "t1_count": 6},
    ("metric_detectors", "lof"): {"section": "5.1", "full": {"n_neighbors": [20, 35, 50]}, "t1": [], "count": 3, "t1_count": 0},
    ("metric_detectors", "ocsvm"): {"section": "5.1", "full": {"nu": [0.01, 0.05], "gamma": ["scale", 0.01]}, "t1": [], "count": 4, "t1_count": 0},
    ("metric_detectors", "autoencoder"): {"section": "5.1", "full": {"bottleneck": [4, 8, 16], "hidden": [64, 32], "epochs": [20, 50]}, "t1": [], "count": 12, "t1_count": 0},
    # 5.3 log detectors
    ("log_detectors", "count_pca"): {"section": "5.3", "full": {"n_components": [5, 10, 20]}, "t1": [{"n_components": [5, 10, 20]}], "count": 3, "t1_count": 3},
    ("log_detectors", "count_iforest"): {"section": "5.3", "full": {"n_estimators": [100, 300, 500]}, "t1": [{"n_estimators": [300]}], "count": 3, "t1_count": 1},
    ("log_detectors", "count_lof"): {"section": "5.3", "full": {"n_neighbors": [20, 35, 50]}, "t1": [{"n_neighbors": [20, 35, 50]}], "count": 3, "t1_count": 3},
    ("log_detectors", "simple_rule_volume"): {"section": "5.3", "full": {"rule": ["volume"]}, "t1": [{"rule": ["volume"]}], "count": 1, "t1_count": 1},
    ("log_detectors", "simple_rule_any_critical"): {"section": "5.3", "full": {"rule": ["any_critical"]}, "t1": [{"rule": ["any_critical"]}], "count": 1, "t1_count": 1},
    ("seq_detectors", "markov"): {"section": "5.2/5.3", "full": {"order": [1, 2], "smoothing": [0.5, 1.0], "drain_sim": [0.4, 0.5, 0.6], "drain_depth": [3, 4, 5]},
                                  "t1": [{"order": [1, 2], "smoothing": [0.5, 1.0], "drain_sim": [0.5], "drain_depth": [4]}], "count": 36, "t1_count": 4},
    ("seq_detectors", "lstm"): {"section": "5.3", "full": {"embedding": [16, 32], "hidden": [32, 64, 128], "context": [10, 20, 50], "epochs": [3, 10], "score": ["mean_surprise", "share_outside_top5"],
                                                         "drain_sim": [0.5], "drain_depth": [4]},
                               "t1": [{"embedding": [16], "hidden": [32, 64], "context": [10, 20], "epochs": [3], "score": ["mean_surprise", "share_outside_top5"], "drain_sim": [0.5], "drain_depth": [4]}],
                               "count": 72, "t1_count": 8},
    # 5.4 fusion
    ("fusion", "average"): {"section": "5.4", "full": {"inputs": ["top1", "top3"]}, "t1": [{"inputs": ["top1", "top3"]}], "count": 2, "t1_count": 2},
    ("fusion", "maximum"): {"section": "5.4", "full": {"inputs": ["top1", "top3"]}, "t1": [{"inputs": ["top1", "top3"]}], "count": 2, "t1_count": 2},
    ("fusion", "geometric_mean"): {"section": "5.4", "full": {"inputs": ["top1", "top3"]}, "t1": [{"inputs": ["top1", "top3"]}], "count": 2, "t1_count": 2},
    ("fusion", "noisy_or"): {"section": "5.4", "full": {"inputs": ["top1", "top3"]}, "t1": [{"inputs": ["top1", "top3"]}], "count": 2, "t1_count": 2},
    ("fusion", "rank_average"): {"section": "5.4", "full": {"inputs": ["top1", "top3"]}, "t1": [{"inputs": ["top1", "top3"]}], "count": 2, "t1_count": 2},
    ("fusion", "weighted_rank_average"): {"section": "5.4", "full": {"inputs": ["top1", "top3"]}, "t1": [{"inputs": ["top1", "top3"]}], "count": 2, "t1_count": 2,
                                          "note": "plan: weight on the log score 0.0 to 1.0 in steps of 0.1 'picked on training weeks'; in code an inner search inside fit (11 values), not a setting"},
    ("fusion", "calibrated_average"): {"section": "5.4", "full": {"inputs": ["top1", "top3"], "calibrator": ["platt", "isotonic"]}, "t1": [{"inputs": ["top1", "top3"], "calibrator": ["platt", "isotonic"]}],
                                       "count": 4, "t1_count": 4},
    ("fusion", "logistic"): {"section": "5.4", "full": {"inputs": ["top1", "top3"], "C": [0.01, 0.1, 1, 10], "interaction": [False, True]}, "t1": [{"inputs": ["top1", "top3"], "C": [0.01, 0.1, 1, 10], "interaction": [False, True]}],
                             "count": 16, "t1_count": 16},
    ("fusion", "gradient_boosting"): {"section": "5.4", "full": {"inputs": ["top1", "top3"], "max_depth": [2, 3], "n_estimators": [100, 200], "learning_rate": [0.05, 0.1]}, "t1": [], "count": 16, "t1_count": 0},
    ("fusion", "stacking"): {"section": "5.4", "full": {"inputs": ["top3"]}, "t1": [], "count": 1, "t1_count": 0, "note": "plan: logistic regression over the out-of-fold scores of every detector (no C stated)"},
    # 7.1 / 7.2 / 4.6
    ("calibration", "*"): {"section": "7.1", "methods": ["none", "platt", "logit", "beta", "histogram", "isotonic", "cv_sigmoid", "cv_isotonic"], "count": 8, "t1_count": 8},
    ("lists", "*"): {"section": "7.2", "full": {"cadence": ["daily", "weekly"], "size": [50, 100, 500], "horizon": [7, 14, 30]}, "count": 18, "t1_count": 18},
    ("gap", "gap_forest"): {"section": "4.3", "ignore": ["model"], "full": {"gap_days": [1, 3, 14], "design": ["r1", "all_saturday"]}, "t1": [{"gap_days": [1, 3, 14], "design": ["r1", "all_saturday"]}], "count": 6, "t1_count": 6},
    ("window", "window_forest"): {"section": "4.3", "full_union": [{"window_days": [30, 45, 60, 90, 180], "min_days": [7], "model": ["reference"]},
                                                                  {"window_days": [120], "min_days": [7], "model": ["reference"]}, {"window_days": [45], "min_days": [14], "model": ["reference"]},
                                                                  {"window_days": [30, 45, 60, 90, 180, 120], "min_days": [7], "model": ["extra_trees"]}],
                                  "t1": [{"window_days": [30, 45, 60, 90, 180], "min_days": [7], "model": ["reference"]}], "count": 13, "t1_count": 5,
                                  "note": "plan Tier 2: 120 days, minimum days 14, and extra trees (the extra-trees windows are read as all 6 look-backs)"},
    ("learning_curve", "curve_forest"): {"section": "4.4", "ignore": ["model"], "full": {"train_weeks": [5, 9, 13, 17, 25, None]}, "t1": [{"train_weeks": [5, 9, 13, 17, 25, None]}], "count": 6, "t1_count": 6},
    ("macs", "*"): {"section": "4.6", "candidates": ["random_forest", "extra_trees", "xgboost"], "count": 3, "t1_count": 3},
    ("extras", "extras"): {"section": "4.5", "count": 21, "t1_count": 0,
                           "kinds": {"survival_cox": 1, "survival_rsf": 1, "cnn": 6, "gru": 6, "tsfresh": 3, "per_group": 4},
                           "note": "plan: Cox penalizer 2.0; RSF 200 trees leaf 20; CNN channels 16, 32, 64 x kernel 3, 7; GRU hidden 16, 32, 64 x layers 1, 2; tsfresh fdr 0.01, 0.05, 0.10; per group: chassis, maker, role, country"},
    # 8.1 label classifier: 33 settings x 8 TF-IDF settings = 264 + MiniLM 3
    ("label_classifier", "logistic_regression"): {"section": "8.1", "tfidf": True, "own": {"C": [0.3, 1, 3, 10, 30], "class_weight": ["none", "balanced"]}, "own_count": 10},
    ("label_classifier", "linear_svm"): {"section": "8.1", "tfidf": True, "own": {"C": [0.1, 0.3, 1, 3]}, "own_count": 4},
    ("label_classifier", "sgd"): {"section": "8.1", "tfidf": True, "own": {"loss": ["log_loss", "modified_huber"], "alpha": [1e-5, 1e-4, 1e-3]}, "own_count": 6},
    ("label_classifier", "multinomial_nb"): {"section": "8.1", "tfidf": True, "own": {"alpha": [0.01, 0.1, 0.3, 1.0]}, "own_count": 4},
    ("label_classifier", "complement_nb"): {"section": "8.1", "tfidf": True, "own": {"alpha": [0.1, 0.3, 1.0]}, "own_count": 3},
    ("label_classifier", "ridge"): {"section": "8.1", "tfidf": True, "own": {"alpha": [0.3, 1.0, 3.0]}, "own_count": 3},
    ("label_classifier", "passive_aggressive"): {"section": "8.1", "tfidf": True, "own": {"C": [0.01, 0.03, 0.1]}, "own_count": 3},
    ("label_classifier", "minilm_logistic"): {"section": "8.1", "tfidf": False, "own": {"C": [0.1, 1, 10]}, "own_count": 3},
    # 8.2 fix classifier
    ("fix_classifier", "most_common_fix"): {"section": "8.2", "full": {}, "count": 1, "t1_count": 1},
    ("fix_classifier", "text_logistic"): {"section": "8.2", "full": {"C": [1, 3, 10, 30], "class_weight": ["none", "balanced"]}, "t1": [{"C": [1, 3, 10, 30], "class_weight": ["none", "balanced"]}], "count": 8, "t1_count": 8},
    ("fix_classifier", "text_ridge"): {"section": "8.2", "full": {"alpha": [0.3, 1, 3]}, "t1": [{"alpha": [0.3, 1, 3]}], "count": 3, "t1_count": 3},
    ("fix_classifier", "text_linear_svm"): {"section": "8.2", "full": {"C": [0.1, 0.3, 1]}, "t1": [{"C": [0.1, 0.3, 1]}], "count": 3, "t1_count": 3},
    ("fix_classifier", "nearest_tickets"): {"section": "8.2", "full": {"k": [1, 3, 5, 10, 20, 40], "weighting": ["uniform", "similarity"]}, "t1": [{"k": [1, 3, 5, 10, 20, 40], "weighting": ["uniform", "similarity"]}], "count": 12, "t1_count": 12},
    ("fix_classifier", "hybrid_text_telemetry"): {"section": "8.2", "full": {"alpha": [0.5, 0.7, 0.9]}, "t1": [{"alpha": [0.5, 0.7, 0.9]}], "count": 3, "t1_count": 3,
                                                  "note": "plan: the 'rest of the 1,933-setting v4 study' (15 similarity measures, 26 classifiers, stacking, prior blends) is Tier 2: built in STEP 3B as the other candidates of this contest"},
    # 8.3 issue type
    ("issue_type", "*"): {"section": "8.3", "count": 4, "t1_count": 4, "note": "plan 8.3: random forest (400 trees, leaf 5, balanced) and logistic regression (C 0.1, 1, 10, balanced); the YAML has these four settings since PREPLAN step 1 (decision 2)"},
    # 8.4 vector database and retrieval
    ("vectordb", "hnsw"): {"section": "8.4", "full": {"m": [8, 16, 32], "ef_construct": [64, 128, 256], "quantization": ["none", "scalar_int8"], "search_ef": [32, 64, 128]},
                           "t1": [{"m": [16, 32], "ef_construct": [128, 256], "quantization": ["none"], "search_ef": [32, 64, 128]}], "count": 54, "t1_count": 12,
                           "plus_defaults": 1, "note": "plan: 'plus the defaults'; T1 'm 16, 32 x ef_construct 128, 256 x none, plus defaults' (search ef is not restricted in T1)"},
    ("vectordb", "qdrant_server"): {"section": "8.4 / gaps table", "count": 1, "t1_count": 1, "note": "plan: the Qdrant server result is 'not measured' (no server in this environment)"},
    ("retrieval", "*"): {"section": "8.4", "candidates": ["random_past_ticket", "tfidf_cosine", "embedding_cosine"], "count": 3, "t1_count": 3},
    # 8.5 duplicates
    ("duplicates", "leader"): {"section": "8.5", "full": {"threshold": [0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975], "window_days": [1, 3, 7], "template_cut": [10, 20, 50],
                                                          "same_group": [True, False], "same_ci": [True, False]},
                               "t1": [{"threshold": [0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975], "window_days": [1, 3, 7], "template_cut": [10, 20, 50], "same_group": [True, False], "same_ci": [True, False]}],
                               "count": 324, "t1_count": 324},
    ("duplicates", "average_link"): {"section": "8.5", "project": True, "full": {"window_days": [3]}, "t1": [], "count": None, "t1_count": 0, "note": "plan names the method and the 3-day window only; thresholds, template cut and flags are the build's (OQ-47 area)"},
    ("duplicates", "knn_graph"): {"section": "8.5", "project": True, "full": {"k": [5, 10]}, "t1": [], "count": None, "t1_count": 0, "note": "plan names k 5, 10 only; thresholds and the other values are the build's"},
    # 9.7 knowledge graph
    ("kg", "most_common_fix"): {"section": "9.7", "full": {}, "count": 1, "t1_count": 1},
    ("kg", "random_fix"): {"section": "9.7", "full": {"draw_seed": [0, 1, 2, 3, 4]}, "t1": [{"draw_seed": [0, 1, 2, 3, 4]}], "count": 5, "t1_count": 5},
    ("kg", "graph_nearest_cases"): {"section": "9.7", "full": {"k": [5, 15, 30], "drop_factor": ["none", "model", "os", "drv", "app", "sym"]}, "t1": [{"k": [5, 15, 30], "drop_factor": ["none", "model", "os", "drv", "app", "sym"]}],
                                    "count": 18, "t1_count": 18, "note": "plan: each factor type switched off in turn (model, OS, drivers, apps, templates, symptoms); templates are not built (AG6 decision 2), 'none' = nothing switched off"},
    ("kg", "graph_patterns"): {"section": "9.7", "full": {"percentile": [80, 90, 95], "min_support": [15, 30, 60], "scoring": ["lift", "lift_log_support", "wilson"]}, "t1": [{"percentile": [80, 90, 95], "min_support": [15, 30, 60], "scoring": ["lift", "lift_log_support", "wilson"]}],
                               "count": 27, "t1_count": 27},
    ("kg", "tfidf_nearest_cases"): {"section": "9.7", "full": {"k": [5, 15, 30]}, "t1": [{"k": [5, 15, 30]}], "count": 3, "t1_count": 3},
    ("kg", "text_classifier"): {"section": "9.7", "full": {}, "count": 1, "t1_count": 1},
    ("kg", "text_plus_graph"): {"section": "9.7", "project": True, "full": {"graph_weight": [0.3, 0.5, 0.7]}, "t1": [], "count": 3, "t1_count": 0},
}

# totals the plan prints
PLAN_TOTALS = {"predictor": {"candidates": 12, "settings": 393, "tier1": 87}, "label_classifier": {"runs": 264, "plus_minilm": 3},
               "lists": {"settings": 18}, "calibration": {"settings": 8}, "lstm": {"settings": 72, "tier1": 8}, "duplicates_leader": {"settings": 324},
               "metric_detectors": {"candidates": 9}, "log_detectors": {"candidates": 5, "plus_rules": 2}, "fusion": {"methods": 10},
               "kg": {"methods": 7}}
