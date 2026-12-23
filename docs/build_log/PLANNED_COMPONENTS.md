# Planned components and parameters (all contests, from the contest YAMLs via expand_grid; nothing run)

Source of truth: configs/contests/<contest>.yaml. Full per-setting list: docs/parameters/settings.csv; prose: docs/PARAMETERS.md. T1/T2 = settings in Tier 1 / Tier 2. a_plus_b real settings are built at run time from the predictor winner (the YAML holds placeholders).

## gap  (kind study, dev scale): 1 candidates, 18 settings, T1 6 / T2 12

- **gap_forest** (6 T1 / 12 T2): gap_days ∈ {1, 3, 14, 2, 5, 7, 10, 21, …(+1)}; design ∈ {"r1", "all_saturday"}; model ∈ {"reference"}

## window  (kind study, dev scale): 1 candidates, 42 settings, T1 5 / T2 37

- **window_forest** (5 T1 / 37 T2): window_days ∈ {30, 45, 60, 90, 180, 120, 14, 21, …(+3)}; min_days ∈ {7, 14, 3, 5, 10, 21}; model ∈ {"reference", "extra_trees"}

## metric_detectors  (kind detectors): 16 candidates, 790 settings, T1 39 / T2 751

- **iforest** (2 T1 / 49 T2): n_estimators ∈ {100, 300, 500, 50, 200, 750, 1000}; max_samples ∈ {256, 0.5, "auto", 64, 128, 512, 1024, 0.25, …(+2)}; max_features ∈ {1.0, 0.5, 0.1, 0.25, 0.75, 0.9}; bootstrap ∈ {true}
- **pca** (2 T1 / 15 T2): mode ∈ {"n_components", "variance"}; value ∈ {5, 10, 20, 0.8, 0.9, 0.95, 2, 3, …(+9)}
- **unusual_count** (3 T1 / 7 T2): percentile ∈ {80, 90, 95, 50, 60, 70, 75, 85, …(+2)}
- **cusum** (3 T1 / 213 T2): base_days ∈ {7, 14, 5, 10, 21, 28}; k ∈ {0.25, 0.5, 1.0, 0.1, 0.75, 1.5}; h ∈ {3, 4, 5, 2, 6, 8}
- **zscore** (6 T1 / 29 T2): k ∈ {2, 3, 4, 1.5, 2.5, 3.5, 5}; combine ∈ {"max", "mean_top3", "mean_top5", "mean", "median"}
- **ewma** (6 T1 / 58 T2): lambda ∈ {0.1, 0.2, 0.3, 0.05, 0.15, 0.25, 0.4, 0.5}; limit ∈ {2.5, 3.0, 2.0, 3.5, 4.0}; base_days ∈ {5, 10, 14, 21}
- **lof** (0 T1 / 23 T2): n_neighbors ∈ {20, 35, 50, 5, 10, 15, 75, 100}; metric ∈ {"manhattan", "cosine", "chebyshev"}
- **ocsvm** (0 T1 / 63 T2): nu ∈ {0.01, 0.05, 0.001, 0.005, 0.02, 0.1, 0.2, 0.3, …(+1)}; gamma ∈ {"scale", 0.01, "auto", 0.0001, 0.001, 0.03, 0.1}
- **autoencoder** (0 T1 / 47 T2): bottleneck ∈ {4, 8, 16, 2, 32}; hidden ∈ {64, 32, 16, 128, 256}; epochs ∈ {20, 50, 5, 10, 100}; depth ∈ {2, 3, 4, 5}; dropout ∈ {0.05, 0.1, 0.2, 0.3, 0.5}
- **elliptic_envelope** (3 T1 / 4 T2): support_fraction ∈ {null, 0.8, 0.95, 0.6, 0.7, 0.9, 0.99}
- **knn_distance** (3 T1 / 20 T2): n_neighbors ∈ {5, 20, 3, 10, 35, 50, 100}; aggregate ∈ {"kth", "mean"}; metric ∈ {"euclidean", "manhattan", "cosine", "chebyshev"}
- **hbos** (3 T1 / 43 T2): n_bins ∈ {10, 20, 50, 5, 30, 100}; alpha ∈ {0.1, 0.01, 0.05, 0.2, 0.3, 0.5}; tol ∈ {0.5, 0.05, 0.1, 0.25, 0.75, 0.9}
- **copod** (1 T1 / 0 T2): 
- **ecod** (1 T1 / 0 T2): 
- **half_space_trees** (3 T1 / 152 T2): n_trees ∈ {25, 50, 100, 10, 250, 500}; height ∈ {15, 8, 10, 5, 12}; window ∈ {250, 5000, 1000, 10000, 20000}; size_limit ∈ {0.1, 0.02, 0.05, 0.2, 0.3, 0.5}
- **deep_svdd** (3 T1 / 28 T2): hidden ∈ {[64, 32], [128, 64], [32, 16], [64, 32, 16], [128, 64, 32]}; epochs ∈ {20, 5, 10, 50, 100}; dropout ∈ {0.2, 0.0, 0.05, 0.1, 0.3, 0.5}; use_ae ∈ {false, true}

## log_detectors  (kind detectors): 11 candidates, 399 settings, T1 26 / T2 373

- **simple_rule_volume** (1 T1 / 0 T2): rule ∈ {"volume"}
- **simple_rule_any_critical** (1 T1 / 0 T2): rule ∈ {"any_critical"}
- **count_pca** (3 T1 / 6 T2): n_components ∈ {5, 10, 20, 2, 3, 8, 15, 30, …(+1)}
- **count_iforest** (1 T1 / 14 T2): n_estimators ∈ {100, 300, 500, 50, 200, 750, 1000}; max_samples ∈ {"auto", 64, 128, 256, 512}; max_features ∈ {0.5, 1.0}
- **count_lof** (3 T1 / 17 T2): n_neighbors ∈ {20, 35, 50, 5, 10, 15, 75, 100}; metric ∈ {"manhattan", "cosine", "chebyshev"}
- **count_tfidf_pca** (3 T1 / 57 T2): n_components ∈ {5, 10, 20, 2, 3, 30}; sublinear_tf ∈ {true, false}; min_df ∈ {1, 2, 5, 10, 20}
- **count_tfidf_iforest** (3 T1 / 30 T2): n_estimators ∈ {300, 50, 100, 200, 500, 1000}; max_samples ∈ {"auto", 256, 128}; sublinear_tf ∈ {true, false}; min_df ∈ {1}
- **count_tfidf_lof** (3 T1 / 33 T2): n_neighbors ∈ {20, 35, 5, 10, 50, 100}; metric ∈ {"cosine", "euclidean", "manhattan"}; sublinear_tf ∈ {true, false}; min_df ∈ {1}
- **count_rarity** (2 T1 / 8 T2): weight ∈ {"presence", "log_count"}; smoothing ∈ {1.0, 0.1, 0.5, 5.0, 20.0}
- **rate_zscore** (3 T1 / 67 T2): k ∈ {3, 2, 1.5, 2.5, 3.5, 4, 5}; base_days ∈ {7, 5, 10, 14, 21}; series ∈ {"total", "critical"}
- **rate_cusum** (3 T1 / 141 T2): k ∈ {0.5, 1.0, 0.1, 0.25, 0.75, 1.5}; h ∈ {4, 5, 2, 3, 6, 8}; base_days ∈ {7, 14}; series ∈ {"total", "critical"}

## seq_detectors  (kind detectors, Tier 2 only): 2 candidates, 200 settings, T1 12 / T2 188

- **markov** (4 T1 / 86 T2): order ∈ {1, 2, 3, 4}; smoothing ∈ {0.5, 1.0, 0.1, 0.25, 2.0}; drain_sim ∈ {0.4, 0.5, 0.6, 0.3, 0.7}; drain_depth ∈ {3, 4, 5, 6}
- **lstm** (8 T1 / 102 T2): embedding ∈ {16, 32, 8, 64, 128}; hidden ∈ {32, 64, 128, 16, 256}; context ∈ {10, 20, 50, 5, 100}; epochs ∈ {3, 10, 1, 5, 20}; score ∈ {"mean_surprise", "share_outside_top5"}; drain_sim ∈ {0.5, 0.3, 0.4, 0.6, 0.7}; drain_depth ∈ {4, 3, 5, 6}

## fusion  (kind fusion, dev scale): 11 candidates, 588 settings, T1 35 / T2 553

- **average** (2 T1 / 1 T2): inputs ∈ {"top1", "top3", "top5"}
- **maximum** (2 T1 / 1 T2): inputs ∈ {"top1", "top3", "top5"}
- **geometric_mean** (2 T1 / 1 T2): inputs ∈ {"top1", "top3", "top5"}
- **noisy_or** (2 T1 / 1 T2): inputs ∈ {"top1", "top3", "top5"}
- **rank_average** (2 T1 / 1 T2): inputs ∈ {"top1", "top3", "top5"}
- **weighted_rank_average** (2 T1 / 13 T2): inputs ∈ {"top1", "top3", "top5"}; weight_step ∈ {0.02, 0.05, 0.25, 0.5}
- **calibrated_average** (4 T1 / 11 T2): inputs ∈ {"top1", "top3", "top5"}; calibrator ∈ {"platt", "isotonic", "logit", "beta", "histogram"}
- **logistic** (16 T1 / 92 T2): inputs ∈ {"top1", "top3", "top5"}; C ∈ {0.01, 0.1, 1, 10, 0.001, 0.003, 0.03, 0.3, …(+3)}; interaction ∈ {false, true}; penalty ∈ {"l1"}
- **gradient_boosting** (0 T1 / 338 T2): inputs ∈ {"top1", "top3", "top5"}; max_depth ∈ {2, 3, 1, 4, 5}; n_estimators ∈ {100, 200, 25, 50, 400, 800}; learning_rate ∈ {0.05, 0.1, 0.01, 0.03, 0.2}; subsample ∈ {0.5, 0.6, 0.7, 0.8, 0.9, 1.0}; min_samples_leaf ∈ {1, 5, 10, 20, 50}
- **stacking** (0 T1 / 7 T2): inputs ∈ {"top3"}; cv ∈ {3, 5, 10}; Cs ∈ {[0.01, 0.1, 1.0, 10.0], [0.001, 0.01, 0.1, 1.0, 10.0, 100.0]}
- **mlp** (3 T1 / 87 T2): inputs ∈ {"top3", "top1", "top5"}; hidden ∈ {[8], [16, 8], [4], [16], [8, 4], [32, 16]}; alpha ∈ {0.001, 0.01, 1e-05, 0.0001, 0.1}; interaction ∈ {false}

## predictor  (kind predictor, dev scale): 26 candidates, 2410 settings, T1 130 / T2 2280

- **dummy_prior** (1 T1 / 3 T2): strategy ∈ {"prior", "most_frequent", "stratified", "uniform"}; profile_codes ∈ {false}
- **gaussian_nb** (4 T1 / 7 T2): var_smoothing ∈ {1e-09, 1e-08, 1e-07, 1e-06, 1e-12, 1e-11, 1e-10, 1e-05, …(+3)}; profile_codes ∈ {false}
- **logistic_regression** (12 T1 / 80 T2): C ∈ {0.03, 0.1, 0.3, 1, 3, 10, 30, 100, …(+5)}; penalty ∈ {"l1", "l2", "elasticnet"}; class_weight ∈ {"balanced", null}; profile_codes ∈ {false}; l1_ratio ∈ {0.1, 0.3, 0.5, 0.7, 0.9}
- **linear_svm** (4 T1 / 32 T2): C ∈ {0.03, 0.1, 0.3, 1, 3, 10, 30, 100, …(+5)}; class_weight ∈ {"balanced", null}; profile_codes ∈ {false}; loss ∈ {"hinge", "squared_hinge"}; penalty ∈ {"l1"}
- **sgd** (8 T1 / 157 T2): loss ∈ {"log_loss", "hinge", "modified_huber", "squared_hinge", "perceptron", "squared_error"}; alpha ∈ {1e-05, 0.0001, 0.001, 0.01, 1e-06, 3e-06, 3e-05, 0.0003, …(+3)}; penalty ∈ {"l2", "l1", "elasticnet"}; class_weight ∈ {"balanced", null}; profile_codes ∈ {false}; l1_ratio ∈ {0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95}
- **knn** (4 T1 / 68 T2): n_neighbors ∈ {5, 15, 25, 45, 3, 7, 9, 11, …(+5)}; weights ∈ {"uniform", "distance"}; metric ∈ {"euclidean", "manhattan", "cosine", "minkowski"}; profile_codes ∈ {false}; train_sample ∈ {50000}; p ∈ {1.5, 2, 3, 4, 5}
- **decision_tree** (6 T1 / 144 T2): max_depth ∈ {5, 10, 20, null, 3, 4, 6, 8, …(+2)}; min_samples_leaf ∈ {1, 5, 20, 2, 3, 10, 30, 50}; criterion ∈ {"gini", "entropy", "log_loss"}; class_weight ∈ {"balanced", null}; profile_codes ∈ {false}; max_features ∈ {"sqrt", "log2", 0.3}; ccp_alpha ∈ {1e-06, 1e-05, 0.0001, 0.001, 0.01, 0.03}
- **random_forest** (12 T1 / 140 T2): n_estimators ∈ {200, 400, 100, 300, 600, 800, 1000}; max_depth ∈ {10, 20, null, 3, 5, 8, 12, 15, …(+1)}; min_samples_leaf ∈ {1, 5, 2, 3, 10, 20, 30, 50}; max_features ∈ {"sqrt", 0.3, "log2", 0.1, 0.2, 0.4, 0.5}; class_weight ∈ {"balanced", "balanced_subsample", null}; profile_codes ∈ {false}; criterion ∈ {"entropy", "log_loss"}; max_samples ∈ {0.2, 0.3, 0.5, 0.7, 0.9}
- **extra_trees** (4 T1 / 131 T2): n_estimators ∈ {200, 400, 100, 300, 600, 800, 1000}; max_depth ∈ {10, 20, null, 3, 5, 8, 12, 15, …(+1)}; min_samples_leaf ∈ {1, 5, 2, 3, 10, 20, 30, 50}; class_weight ∈ {"balanced", "balanced_subsample"}; profile_codes ∈ {false}; max_features ∈ {"sqrt", "log2", 0.1, 0.2, 0.3, 0.5}; criterion ∈ {"entropy", "log_loss"}; bootstrap ∈ {true}; max_samples ∈ {0.2, 0.3, 0.5, 0.7, 0.9}
- **hist_gradient_boosting** (8 T1 / 105 T2): learning_rate ∈ {0.03, 0.1, 0.3, 0.01, 0.02, 0.05, 0.2}; max_iter ∈ {200, 400, 100, 300, 600, 1000, 1500}; max_depth ∈ {null, 6, 12, 3, 4, 8, 10}; l2_regularization ∈ {0.0, 1.0, 0.1, 10.0, 100.0}; profile_codes ∈ {false}; max_leaf_nodes ∈ {15, 31, 63, 127, 255}; min_samples_leaf ∈ {5, 10, 20, 50, 100, 200}; class_weight ∈ {"balanced"}
- **lightgbm** (8 T1 / 165 T2): learning_rate ∈ {0.03, 0.1, 0.01, 0.02, 0.05, 0.2, 0.3}; n_estimators ∈ {200, 400, 100, 300, 600, 1000, 1500}; num_leaves ∈ {15, 31, 63, 7, 127, 255}; min_child_samples ∈ {20, 50, 5, 10, 100, 200}; class_weight ∈ {"balanced", null}; profile_codes ∈ {false}; subsample_freq ∈ {1}; subsample ∈ {0.5, 0.6, 0.7, 0.8, 0.9, 1.0}; colsample_bytree ∈ {0.3, 0.5, 0.7, 0.9, 1.0}; reg_alpha ∈ {0.0, 0.01, 0.1, 1.0, 10.0, 100.0}; reg_lambda ∈ {0.0, 0.1, 1.0, 10.0, 100.0}; scale_pos_weight ∈ {1, 2, 5, 10, 20, 50}
- **xgboost** (16 T1 / 145 T2): learning_rate ∈ {0.03, 0.1, 0.01, 0.02, 0.05, 0.2, 0.3}; n_estimators ∈ {200, 400, 100, 300, 600, 1000, 1500}; max_depth ∈ {3, 6, 9, 4, 5, 8, 10, 12}; min_child_weight ∈ {1, 5, 2, 3, 10}; subsample ∈ {0.8, 1.0, 0.5, 0.6, 0.7, 0.9}; profile_codes ∈ {false}; colsample_bytree ∈ {0.3, 0.5, 0.7, 0.9, 1.0}; reg_alpha ∈ {0.0, 0.01, 0.1, 1.0, 10.0, 100.0}; reg_lambda ∈ {0.0, 1.0, 5.0, 10.0, 50.0}; gamma ∈ {0.01, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0}; scale_pos_weight ∈ {1, 2, 5, 10, 20, 50}
- **rbf_svm** (3 T1 / 90 T2): C ∈ {0.1, 1, 10, 0.01, 0.03, 0.3, 3, 30, …(+1)}; gamma ∈ {"scale", "auto", 0.0001, 0.001, 0.01}; class_weight ∈ {"balanced", null}; train_sample ∈ {20000, 5000, 10000, 50000}; profile_codes ∈ {false}
- **lda** (3 T1 / 14 T2): solver ∈ {"svd", "lsqr", "eigen"}; shrinkage ∈ {null, "auto", 0.5, 0.05, 0.1, 0.2, 0.3, 0.7, …(+1)}; profile_codes ∈ {false}; tol ∈ {1e-06, 1e-05, 0.001, 0.01}
- **qda** (3 T1 / 8 T2): reg_param ∈ {0.0, 0.1, 0.5, 0.01, 0.02, 0.05, 0.2, 0.3, …(+3)}; profile_codes ∈ {false}
- **bernoulli_nb** (3 T1 / 45 T2): alpha ∈ {1.0, 0.1, 0.001, 0.01, 0.03, 0.3, 3.0, 10.0}; binarize ∈ {0.0, 0.5, 0.1, 0.25, 1.0, 1.5}; profile_codes ∈ {false}
- **complement_nb** (3 T1 / 13 T2): alpha ∈ {1.0, 0.1, 0.001, 0.01, 0.03, 0.3, 3.0, 10.0}; norm ∈ {false, true}; profile_codes ∈ {false}
- **ridge_classifier** (3 T1 / 18 T2): alpha ∈ {1.0, 10.0, 100.0, 0.001, 0.01, 0.1, 0.3, 3, …(+4)}; class_weight ∈ {"balanced", null}; profile_codes ∈ {false}
- **adaboost** (3 T1 / 208 T2): n_estimators ∈ {100, 200, 25, 50, 400, 800, 1000}; learning_rate ∈ {1.0, 0.5, 0.3, 0.01, 0.03, 0.1}; base_depth ∈ {1, 2, 3, 4, 5, 8}; profile_codes ∈ {false}
- **bagging** (3 T1 / 38 T2): n_estimators ∈ {100, 200, 50, 400, 800}; base_depth ∈ {null, 10, 20, 3, 5, 15}; max_samples ∈ {1.0, 0.5, 0.7, 0.3, 0.9}; max_features ∈ {1.0, 0.5, 0.3, 0.1, 0.7}; bootstrap ∈ {true}; profile_codes ∈ {false}
- **balanced_random_forest** (3 T1 / 364 T2): n_estimators ∈ {300, 400, 100, 200, 800, 1000}; max_depth ∈ {null, 20, 10, 3, 5, 15}; min_samples_leaf ∈ {5, 1, 2, 10, 20, 50}; max_features ∈ {"sqrt", 0.3}; sampling_strategy ∈ {"auto", 0.1, 0.25, 0.5, 0.75, 1.0}; replacement ∈ {false, true}; profile_codes ∈ {false}
- **easy_ensemble** (3 T1 / 87 T2): n_estimators ∈ {10, 20, 5, 40, 80}; ada_estimators ∈ {50, 100, 10, 25, 200, 400}; sampling_strategy ∈ {"auto", 0.5, 1.0}; replacement ∈ {false}; profile_codes ∈ {false}
- **catboost** (4 T1 / 126 T2): learning_rate ∈ {0.05, 0.1, 0.03, 0.01, 0.02, 0.2, 0.3}; iterations ∈ {500, 300, 1000, 100, 600, 1500}; depth ∈ {6, 4, 8, 3, 5, 7, 9, 10, …(+1)}; l2_leaf_reg ∈ {3, 1, 10, 30, 100}; profile_codes ∈ {false}; auto_class_weights ∈ {"Balanced", "SqrtBalanced"}; rsm ∈ {0.1, 0.3, 0.5, 0.7, 0.9, 1.0}; bootstrap_type ∈ {"Bernoulli"}; subsample ∈ {0.3, 0.5, 0.7, 0.8, 0.9, 1.0}
- **mlp** (3 T1 / 76 T2): hidden ∈ {[64], [128, 64], [128, 64, 32], [32], [128], [256], [32, 32], [64, 32], …(+3)}; alpha ∈ {0.0001, 1e-06, 1e-05, 0.001, 0.01, 0.1}; learning_rate_init ∈ {0.001, 0.0001, 0.0003, 0.003, 0.01, 0.03}; profile_codes ∈ {false}; activation ∈ {"tanh"}; batch_size ∈ {64, 128, 256, 512, 1024, 2048}
- **voting_ensemble** (3 T1 / 4 T2): members ∈ {[{"family": "random_forest", "params"..., [{"family": "random_forest", "params"..., [{"family": "random_forest", "params"..., [{"family": "random_forest", "params"...}; weights ∈ {null, [2, 1, 1, 1], [1, 1, 2, 1], [1, 1, 1, 2]}; profile_codes ∈ {false}
- **stacking_ensemble** (3 T1 / 12 T2): members ∈ {[{"family": "random_forest", "params"..., [{"family": "random_forest", "params"..., [{"family": "random_forest", "params"..., [{"family": "random_forest", "params"...}; final_C ∈ {1.0, 0.01, 0.1, 10.0}; profile_codes ∈ {false}

## addons  (kind addons, dev scale): 1 candidates, 54 settings, T1 10 / T2 44

- **addon_forest** (10 T1 / 44 T2): group ∈ {"orion_storage_predictions", "orion_stability_predictions", "orion_slowness_predictions", "remediation", "disk_latency", "gpu", "category_scores", "ledger_app_perf", …(+19)}; with_group ∈ {false, true}; model ∈ {"reference"}

## learning_curve  (kind study): 1 candidates, 12 settings, T1 6 / T2 6

- **curve_forest** (6 T1 / 6 T2): train_weeks ∈ {5, 9, 13, 17, 25, null, 3, 7, …(+4)}; model ∈ {"reference"}

## a_plus_b  (kind a_plus_b, dev scale): 26 candidates, 26 settings, T1 0 / T2 26

- **dummy_prior** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **gaussian_nb** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **logistic_regression** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **linear_svm** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **sgd** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **knn** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **decision_tree** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **random_forest** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **extra_trees** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **hist_gradient_boosting** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **lightgbm** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **xgboost** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **rbf_svm** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **lda** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **qda** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **bernoulli_nb** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **complement_nb** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **ridge_classifier** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **adaboost** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **bagging** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **balanced_random_forest** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **easy_ensemble** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **catboost** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **mlp** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **voting_ensemble** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}
- **stacking_ensemble** (0 T1 / 1 T2): score_set ∈ {"none"}; part ∈ {"test"}

## calibration  (kind calibration): 9 candidates, 41 settings, T1 11 / T2 30

- **none** (1 T1 / 0 T2): method ∈ {"none"}
- **platt** (1 T1 / 6 T2): method ∈ {"platt"}; C ∈ {0.001, 0.01, 0.1, 1, 10, 100}
- **logit** (1 T1 / 6 T2): method ∈ {"logit"}; C ∈ {0.001, 0.01, 0.1, 1, 10, 100}
- **beta** (1 T1 / 6 T2): method ∈ {"beta"}; C ∈ {0.001, 0.01, 0.1, 1, 10, 100}
- **histogram** (1 T1 / 6 T2): method ∈ {"histogram"}; bins ∈ {5, 8, 15, 20, 30, 50}
- **isotonic** (1 T1 / 0 T2): method ∈ {"isotonic"}
- **cv_sigmoid** (1 T1 / 2 T2): method ∈ {"cv_sigmoid"}; inner_folds ∈ {3, 10}
- **cv_isotonic** (1 T1 / 2 T2): method ∈ {"cv_isotonic"}; inner_folds ∈ {3, 10}
- **temperature** (3 T1 / 2 T2): method ∈ {"temperature"}; bounds ∈ {[0.05, 20.0], [0.2, 5.0], [0.5, 2.0], [0.01, 50.0], [0.1, 10.0]}

## lists  (kind lists): 42 candidates, 42 settings, T1 18 / T2 24

- **list_daily_50_7d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {50}; horizon ∈ {7}
- **list_daily_50_14d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {50}; horizon ∈ {14}
- **list_daily_50_30d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {50}; horizon ∈ {30}
- **list_daily_100_7d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {100}; horizon ∈ {7}
- **list_daily_100_14d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {100}; horizon ∈ {14}
- **list_daily_100_30d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {100}; horizon ∈ {30}
- **list_daily_500_7d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {500}; horizon ∈ {7}
- **list_daily_500_14d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {500}; horizon ∈ {14}
- **list_daily_500_30d** (1 T1 / 0 T2): cadence ∈ {"daily"}; size ∈ {500}; horizon ∈ {30}
- **list_weekly_50_7d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {50}; horizon ∈ {7}
- **list_weekly_50_14d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {50}; horizon ∈ {14}
- **list_weekly_50_30d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {50}; horizon ∈ {30}
- **list_weekly_100_7d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {100}; horizon ∈ {7}
- **list_weekly_100_14d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {100}; horizon ∈ {14}
- **list_weekly_100_30d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {100}; horizon ∈ {30}
- **list_weekly_500_7d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {500}; horizon ∈ {7}
- **list_weekly_500_14d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {500}; horizon ∈ {14}
- **list_weekly_500_30d** (1 T1 / 0 T2): cadence ∈ {"weekly"}; size ∈ {500}; horizon ∈ {30}
- **list_daily_10_7d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {10}; horizon ∈ {7}
- **list_daily_10_14d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {10}; horizon ∈ {14}
- **list_daily_10_30d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {10}; horizon ∈ {30}
- **list_daily_25_7d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {25}; horizon ∈ {7}
- **list_daily_25_14d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {25}; horizon ∈ {14}
- **list_daily_25_30d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {25}; horizon ∈ {30}
- **list_daily_200_7d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {200}; horizon ∈ {7}
- **list_daily_200_14d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {200}; horizon ∈ {14}
- **list_daily_200_30d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {200}; horizon ∈ {30}
- **list_daily_1000_7d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {1000}; horizon ∈ {7}
- **list_daily_1000_14d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {1000}; horizon ∈ {14}
- **list_daily_1000_30d** (0 T1 / 1 T2): cadence ∈ {"daily"}; size ∈ {1000}; horizon ∈ {30}
- **list_weekly_10_7d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {10}; horizon ∈ {7}
- **list_weekly_10_14d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {10}; horizon ∈ {14}
- **list_weekly_10_30d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {10}; horizon ∈ {30}
- **list_weekly_25_7d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {25}; horizon ∈ {7}
- **list_weekly_25_14d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {25}; horizon ∈ {14}
- **list_weekly_25_30d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {25}; horizon ∈ {30}
- **list_weekly_200_7d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {200}; horizon ∈ {7}
- **list_weekly_200_14d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {200}; horizon ∈ {14}
- **list_weekly_200_30d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {200}; horizon ∈ {30}
- **list_weekly_1000_7d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {1000}; horizon ∈ {7}
- **list_weekly_1000_14d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {1000}; horizon ∈ {14}
- **list_weekly_1000_30d** (0 T1 / 1 T2): cadence ∈ {"weekly"}; size ∈ {1000}; horizon ∈ {30}

## macs  (kind macs): 3 candidates, 3 settings, T1 3 / T2 0

- **random_forest** (1 T1 / 0 T2): n_estimators ∈ {400}; max_depth ∈ {null}; min_samples_leaf ∈ {5}; max_features ∈ {"sqrt"}; class_weight ∈ {"balanced"}; profile_codes ∈ {false}
- **extra_trees** (1 T1 / 0 T2): n_estimators ∈ {400}; max_depth ∈ {null}; min_samples_leaf ∈ {5}; class_weight ∈ {"balanced"}; profile_codes ∈ {false}
- **xgboost** (1 T1 / 0 T2): learning_rate ∈ {0.03}; n_estimators ∈ {200}; max_depth ∈ {3}; min_child_weight ∈ {1}; subsample ∈ {0.8}; profile_codes ∈ {false}

## extras  (kind extras, Tier 2 only): 1 candidates, 21 settings, T1 0 / T2 21

- **extras** (0 T1 / 21 T2): kind ∈ {"survival_cox", "survival_rsf", "cnn", "gru", "tsfresh", "per_group"}; penalizer ∈ {2.0}; model ∈ {"reference"}; n_estimators ∈ {200}; min_samples_leaf ∈ {20}; train_sample ∈ {50000, 20000}; channels ∈ {16, 32, 64}; kernel ∈ {3, 7}; hidden ∈ {16, 32, 64}; layers ∈ {1, 2}; fdr_level ∈ {0.01, 0.05, 0.1}; feature_set ∈ {"efficient"}; by ∈ {"chassis_type", "manufacturer", "device_role_type", "country"}

## label_classifier  (kind generic): 9 candidates, 1110 settings, T1 270 / T2 840

- **ridge** (24 T1 / 85 T2): alpha ∈ {0.3, 1.0, 3.0, 0.01, 0.03, 0.1, 10.0, 30.0}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **multinomial_nb** (32 T1 / 77 T2): alpha ∈ {0.01, 0.1, 0.3, 1.0, 0.001, 0.003, 3.0, 10.0}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **complement_nb** (24 T1 / 77 T2): alpha ∈ {0.1, 0.3, 1.0, 0.001, 0.01, 3.0, 10.0}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **logistic_regression** (80 T1 / 125 T2): C ∈ {0.3, 1, 3, 10, 30, 0.01, 0.03, 0.1, …(+2)}; class_weight ∈ {"none", "balanced"}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **linear_svm** (32 T1 / 77 T2): C ∈ {0.1, 0.3, 1, 3, 0.01, 0.03, 10, 30}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **sgd** (48 T1 / 237 T2): loss ∈ {"log_loss", "modified_huber", "hinge", "squared_hinge"}; alpha ∈ {1e-05, 0.0001, 0.001, 1e-06, 3e-06, 3e-05, 0.0003, 0.003, …(+1)}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **passive_aggressive** (24 T1 / 77 T2): C ∈ {0.01, 0.03, 0.1, 0.001, 0.003, 0.3, 1.0}; ngram_range ∈ {[1, 1], [1, 2], [1, 3], [2, 2], [2, 3]}; min_df ∈ {1, 3, 2, 5, 10}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **minilm_logistic** (3 T1 / 6 T2): C ∈ {0.1, 1, 10, 0.01, 0.03, 0.3, 3, 30, …(+1)}
- **lightgbm** (3 T1 / 79 T2): ngram_range ∈ {[1, 2], [1, 1], [1, 3]}; min_df ∈ {3, 1, 5, 10}; sublinear_tf ∈ {true}; n_estimators ∈ {200, 400, 100, 800}; learning_rate ∈ {0.1, 0.05, 0.03, 0.2}; num_leaves ∈ {31, 63, 15, 127}; max_features ∈ {10000, 100000}; min_child_samples ∈ {5, 50, 100}; colsample_bytree ∈ {0.3, 0.6}

## fix_classifier  (kind generic): 9 candidates, 283 settings, T1 39 / T2 244

- **most_common_fix** (1 T1 / 0 T2): 
- **text_logistic** (8 T1 / 33 T2): C ∈ {1, 3, 10, 30, 0.01, 0.03, 0.1, 0.3, …(+2)}; class_weight ∈ {"none", "balanced"}; ngram_range ∈ {[1, 1], [1, 2], [1, 3]}; min_df ∈ {1, 3, 5}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **text_ridge** (3 T1 / 27 T2): alpha ∈ {0.3, 1, 3, 0.01, 0.03, 0.1, 10.0, 30.0, …(+1)}; ngram_range ∈ {[1, 1], [1, 2], [1, 3]}; min_df ∈ {1, 3, 5}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **text_linear_svm** (3 T1 / 26 T2): C ∈ {0.1, 0.3, 1, 0.01, 0.03, 3, 10, 30}; ngram_range ∈ {[1, 1], [1, 2], [1, 3]}; min_df ∈ {1, 3, 5}; sublinear_tf ∈ {true, false}; max_features ∈ {10000, 100000, 200000}
- **nearest_tickets** (12 T1 / 10 T2): k ∈ {1, 3, 5, 10, 20, 40, 2, 7, …(+3)}; weighting ∈ {"uniform", "similarity"}
- **hybrid_text_telemetry** (3 T1 / 19 T2): alpha ∈ {0.5, 0.7, 0.9, 0.1, 0.2, 0.3, 0.4, 0.6, …(+2)}; weighting ∈ {"similarity"}; k ∈ {3, 5, 20, 50}
- **text_sgd** (3 T1 / 57 T2): loss ∈ {"modified_huber", "log_loss", "hinge"}; alpha ∈ {0.0001, 1e-06, 1e-05, 3e-05, 0.0003, 0.001, 0.01}; class_weight ∈ {"none", "balanced"}; ngram_range ∈ {[1, 1], [1, 2], [1, 3]}; min_df ∈ {1, 3, 5}; sublinear_tf ∈ {true, false}
- **text_complement_nb** (3 T1 / 24 T2): alpha ∈ {0.1, 0.3, 1.0, 0.001, 0.003, 0.01, 0.03, 3.0, …(+1)}; ngram_range ∈ {[1, 1], [1, 2], [1, 3]}; min_df ∈ {1, 3, 5}; sublinear_tf ∈ {true, false}
- **text_lightgbm** (3 T1 / 48 T2): n_estimators ∈ {200, 400, 100, 800}; learning_rate ∈ {0.1, 0.05, 0.03, 0.2}; num_leaves ∈ {31, 63, 15}; min_child_samples ∈ {5, 50, 100}

## issue_type  (kind generic): 2 candidates, 4 settings, T1 4 / T2 0

- **issue_forest** (1 T1 / 0 T2): model ∈ {"random_forest"}
- **issue_logistic** (3 T1 / 0 T2): model ∈ {"logistic_regression", "logistic_regression_c0_1", "logistic_regression_c10"}

## vectordb  (kind generic): 2 candidates, 56 settings, T1 14 / T2 42

- **hnsw** (13 T1 / 42 T2): m ∈ {8, 16, 32}; ef_construct ∈ {64, 128, 256, 200}; quantization ∈ {"none", "scalar_int8"}; search_ef ∈ {32, 64, 128, null}
- **qdrant_server** (1 T1 / 0 T2): server ∈ {"qdrant"}; m ∈ {16}; ef_construct ∈ {128}; quantization ∈ {"none"}; search_ef ∈ {64}

## retrieval  (kind generic): 3 candidates, 49 settings, T1 3 / T2 46

- **random_past_ticket** (1 T1 / 0 T2): method ∈ {"random"}
- **tfidf_cosine** (1 T1 / 33 T2): method ∈ {"tfidf"}; ngram_range ∈ {[1, 1], [1, 2], [1, 3]}; min_df ∈ {1, 2, 5}; sublinear_tf ∈ {true, false}; max_features ∈ {50000, 100000}; top_k ∈ {10, 20, 50}; min_similarity ∈ {0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, …(+2)}
- **embedding_cosine** (1 T1 / 13 T2): method ∈ {"embeddings"}; top_k ∈ {10, 20, 50}; min_similarity ∈ {0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, …(+2)}

## duplicates  (kind generic): 3 candidates, 495 settings, T1 324 / T2 171

- **leader** (324 T1 / 72 T2): threshold ∈ {0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, …(+3)}; window_days ∈ {1, 3, 7}; template_cut ∈ {10, 20, 50}; same_group ∈ {true, false}; same_ci ∈ {true, false}
- **average_link** (0 T1 / 11 T2): threshold ∈ {0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, …(+3)}; window_days ∈ {3}; template_cut ∈ {20}; same_group ∈ {true}; same_ci ∈ {true}
- **knn_graph** (0 T1 / 88 T2): k ∈ {5, 10, 3, 7, 15, 20, 30, 50}; threshold ∈ {0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, …(+3)}; window_days ∈ {3}; template_cut ∈ {20}; same_group ∈ {true}; same_ci ∈ {true}

## kg  (kind kg): 7 candidates, 186 settings, T1 55 / T2 131

- **most_common_fix** (1 T1 / 0 T2): 
- **random_fix** (5 T1 / 0 T2): draw_seed ∈ {0, 1, 2, 3, 4}
- **graph_nearest_cases** (18 T1 / 30 T2): k ∈ {5, 15, 30, 3, 7, 10, 20, 50}; drop_factor ∈ {"none", "model", "os", "drv", "app", "sym"}
- **graph_patterns** (27 T1 / 81 T2): percentile ∈ {80, 90, 95, 70, 75, 85, 97.5}; min_support ∈ {15, 30, 60, 5, 10, 20, 45, 100}; scoring ∈ {"lift", "lift_log_support", "wilson"}
- **tfidf_nearest_cases** (3 T1 / 5 T2): k ∈ {5, 15, 30, 3, 7, 10, 20, 50}
- **text_classifier** (1 T1 / 0 T2): 
- **text_plus_graph** (0 T1 / 15 T2): graph_weight ∈ {0.3, 0.5, 0.7, 0.1, 0.2, 0.4, 0.6, 0.8, …(+1)}; k ∈ {15, 5, 30}

## variants  (kind variants): 3 candidates, 3 settings, T1 3 / T2 0

- **B** (1 T1 / 0 T2): variant ∈ {"B"}
- **A+B** (1 T1 / 0 T2): variant ∈ {"A+B"}
- **A** (1 T1 / 0 T2): variant ∈ {"A"}


Total (a_plus_b counted as its YAML placeholders): T1 1013, T2 5819.