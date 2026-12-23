"""allpc_compare_v1 C7: the classifier grids of the brief, sampled at random (seed 0, nested), with the cost caps listed in CAPS (written to the report). The built XGBoost setting is always candidate 0 of its family."""
import itertools
import numpy as np

XGB = dict(learning_rate=[0.01, 0.03, 0.1], max_depth=[2, 3, 4, 6, 8], n_estimators=[100, 200, 400, 800, "es"], min_child_weight=[1, 5, 20], subsample=[0.6, 0.8, 1.0], colsample_bytree=[0.3, 0.5, 0.8, 1.0],
           reg_lambda=[0, 1, 10])
LGBM = dict(num_leaves=[7, 15, 31, 63, 127], learning_rate=[0.01, 0.03, 0.1], min_child_samples=[10, 50, 200], colsample_bytree=[0.3, 0.5, 0.8], subsample=[0.6, 0.8, 1.0], reg_lambda=[0, 1, 10])
CAT = dict(depth=[4, 6, 8], learning_rate=[0.03, 0.1], l2_leaf_reg=[1, 3, 10], iterations=[300, 800])
RF = dict(n_estimators=[100, 200, 300], max_depth=[6, 10, 16, None], min_samples_leaf=[1, 5, 20, 50], max_features=["sqrt", 0.05, 0.1], class_weight=["balanced_subsample", "none"])
LR = dict(C=[1e-4, 1e-3, 1e-2, 0.1, 1.0, 10.0], penalty=["l1", "l2", "enet0.2", "enet0.5", "enet0.8"], class_weight=["balanced", "none"])
MLP = dict(hidden=[[64], [128], [128, 64]], alpha=[1e-5, 1e-4, 1e-3, 1e-2], learning_rate=[1e-3, 3e-4, 1e-4])
GRIDS = {"xgb": XGB, "lgbm": LGBM, "cat": CAT, "rf": RF, "lr": LR, "mlp": MLP}
BUILT = {"xgb": dict(learning_rate=0.03, max_depth=3, n_estimators=200, min_child_weight=1, subsample=0.8, colsample_bytree=1.0, reg_lambda=1)}
CAPS = {"xgb": "depth x trees <= 1600 ('es' counts as 800 trees)", "lgbm": "n_estimators capped at 800 with early stopping", "cat": "no depth 8 with 800 iterations",
        "rf": "trees {100,200,300} instead of {200,500,1000}; features {sqrt,0.05,0.1} (0.3 dropped); depth, leaf, class weight as in the brief",
        "lr": "saga (l1 / elastic net) 150 iterations, tolerance 1e-3; lbfgs for l2 (300 iterations)", "mlp": "hidden {(64),(128),(128,64)} (the two larger nets dropped), 40 epochs with early stopping; positives oversampled to 20%"}


def ok(fam, p):
    if fam == "xgb":
        t = 800 if p["n_estimators"] == "es" else p["n_estimators"]
        return p["max_depth"] * t <= 1600
    if fam == "cat":
        return not (p["depth"] == 8 and p["iterations"] == 800)
    return True


def sample(fam, n, seed=0):
    g = GRIDS[fam]
    keys = list(g)
    allc = [dict(zip(keys, v)) for v in itertools.product(*[g[k] for k in keys])]
    allc = [c for c in allc if ok(fam, c)]
    rng = np.random.RandomState(seed)
    order = rng.permutation(len(allc))
    out = []
    if fam in BUILT:
        b = dict(BUILT[fam])
        out.append(b)
    for j in order:
        c = allc[j]
        if fam == "xgb" and c["n_estimators"] == "es":
            c = {**c, "es": True, "n_estimators": 800}
        elif fam == "xgb":
            c = dict(c)
        if fam == "lgbm":
            c = {**c, "n_estimators": 800, "es": True}
        if len(out) >= n:
            break
        if c not in out:
            out.append(c)
    return out, len(allc)
