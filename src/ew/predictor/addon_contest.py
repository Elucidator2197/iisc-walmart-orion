"""The add-on contest: B's winning setting with and without each add-on group (PLAN 4.4), by the add-on rule.

For each group two settings run on the SAME rows (the rows where the group has data, training and validation alike):
with_group false (the 135 inputs) and with_group true (the 135 inputs plus the group). A group is kept only if it gains
at least +0.02 mean ROC-AUC and is better on at least 3 of 4 folds. Groups are built by ew.cases.addons (window summaries of
the extra tables with no look-ahead) and cached under data/features/addons/. The profile codes come from the side file.
pool_top<k>: per fold, a forest on the training rows ranks the pool of all groups by importance and the top k columns are added.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import addons as AD
from ew.cases import features as F
from ew.contest import selector
from ew.contest.candidate import Candidate, Skip
from ew.contest.grid import expand_grid
from ew.core import paths
from ew.predictor import families, profile as PR, studies

KEY = ["pc_key", "ref_day"]


def _cache_path(frame_path: Path, group: str) -> Path:
    return paths.get_addon_cache_dir() / f"{frame_path.stem}__{group}.parquet"


def group_frame(frame_path: Path, group: str, span: int) -> pd.DataFrame:
    """Keys plus the group's columns for every row of a frame file (built once, cached)."""
    cp = _cache_path(frame_path, group)
    if cp.is_file():
        return pd.read_parquet(cp)
    fr = pd.read_parquet(frame_path, columns=KEY + ["end_day"])
    X, names = AD.build_group(fr, span, group)
    out = pd.concat([fr[KEY].reset_index(drop=True), pd.DataFrame(X, columns=names)], axis=1)
    out["ref_day"] = pd.to_datetime(out["ref_day"])
    cp.parent.mkdir(parents=True, exist_ok=True)
    tmp = cp.with_name(cp.name + ".tmp")
    out.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(cp)
    return out


def attach_group(df: pd.DataFrame, group: str, span: int, pool_groups: Optional[List[str]] = None) -> Tuple[np.ndarray, List[str]]:
    """The group's matrix aligned with the rows of df (NaN where a row has no data)."""
    fp = Path(df.attrs["frame_path"])
    if group == "profile_codes":
        side = pd.read_parquet(PR.ensure_side_file(fp))
        side["ref_day"] = pd.to_datetime(side["ref_day"])
        m = df[KEY].assign(ref_day=pd.to_datetime(df["ref_day"])).merge(side, on=KEY, how="left")
        return m[PR.COLS].to_numpy(float), list(PR.COLS)
    names_groups = pool_groups if group.startswith("pool_top") else [group]
    parts, names = [], []
    keys = df[KEY].assign(ref_day=pd.to_datetime(df["ref_day"]))
    for g in names_groups:
        gf = group_frame(fp, g, span)
        m = keys.merge(gf, on=KEY, how="left")
        cols = [c for c in gf.columns if c not in KEY]
        parts.append(m[cols].to_numpy(float))
        names += cols
    return np.column_stack(parts), names


class AddonCandidate(Candidate):
    """Setting: {group, with_group, model}. Fits the model on the rows where the group has data."""

    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any]):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=("sklearn",))
        self.cfg = cfg

    def fit_score(self, train, valid, params, seed):
        a = self.cfg["addons"]
        spec = self.cfg["study"]["models"][params.get("model", "reference")]
        mparams = dict(spec["params"])
        g, use = params["group"], bool(params["with_group"])
        pool = [x for x in AD.group_names() if x not in set(a["pool_excluded_groups"])]
        X_tr, names = attach_group(train, g, int(a["span"]), pool)
        X_va, _ = attach_group(valid, g, int(a["span"]), pool)
        if g == "profile_codes" or g.startswith("pool_top"):
            has_tr, has_va = np.ones(len(train), bool), np.ones(len(valid), bool)
        else:
            has_tr, has_va = AD.has_data(X_tr, names), AD.has_data(X_va, names)
        if has_tr.sum() < int(a["min_training_rows"]) or has_va.sum() == 0:
            raise Skip(f"group {g}: {int(has_tr.sum())} training rows and {int(has_va.sum())} validation rows with data; cannot be judged")
        tr, va = train[has_tr].reset_index(drop=True), valid[has_va].reset_index(drop=True)
        X_tr, X_va = X_tr[has_tr], X_va[has_va]
        tr.attrs.update(train.attrs); va.attrs.update(valid.attrs)
        base_tr, base_va = tr[F.FEATURE_COLS].to_numpy(float), va[F.FEATURE_COLS].to_numpy(float)
        y_tr = tr["label"].to_numpy(int)
        extra: Dict[str, Any] = {}
        if use and g.startswith("pool_top"):
            k = int(g.replace("pool_top", ""))
            sel = self._rank_pool(base_tr, X_tr, y_tr, k, seed)
            X_tr, X_va = X_tr[:, sel], X_va[:, sel]
            extra["pool_selected"] = [names[i] for i in sel]
        x_tr = np.column_stack([base_tr, X_tr]) if use else base_tr
        x_va = np.column_stack([base_va, X_va]) if use else base_va
        model = families.build_model(spec["family"], mparams, seed)
        model.fit(x_tr, y_tr)
        preds, metrics = families.score_with_metrics(model, tr, va, x_tr, x_va, self.cfg["thresholds"], seed)
        metrics.update({"rows_with_data": int(has_tr.sum() + has_va.sum()), "group_inputs": int(X_tr.shape[1]) if use else 0,
                        "training_rows_with_data": int(has_tr.sum()), "validation_rows_with_data": int(has_va.sum()), **extra})
        return preds, metrics, families.plain_params(model)

    def _rank_pool(self, base: np.ndarray, pool: np.ndarray, y: np.ndarray, k: int, seed: int) -> np.ndarray:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.impute import SimpleImputer
        z = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([base, pool]))
        rf = RandomForestClassifier(n_jobs=-1, random_state=seed, **self.cfg["addons"]["pool_rank_model"]).fit(z, y)
        imp = rf.feature_importances_[base.shape[1]:]
        return np.argsort(-imp, kind="mergesort")[:k]


def make_addon_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: AddonCandidate(c["name"], int(c.get("simplicity_rank", 1)), cfg) for c in cfg["candidates"]}


def decide_addons(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """The add-on rule for every group: with_group true against false on the same rows."""
    from ew.core import config
    not_served = dict(config.load_contest_config("addons")["addons"].get("not_served") or {})       # groups whose data fail the label-neutrality check (STEP 3C 10e): reported, never kept
    table = selector.setting_table(rows, scale, rules["metric"])
    by = {}
    for e in table:
        by.setdefault(e["setting"]["group"], {})[bool(e["setting"]["with_group"])] = e
    out = {}
    for g, pair in sorted(by.items()):
        if True not in pair or False not in pair:
            out[g] = {"decision": "cannot be judged (one of the two settings has no ok rows)"}
            continue
        ok, gain, better = selector.evaluate_addon_rule(pair[False], pair[True], rules["addon"]["min_gain"], rules["addon"]["folds_better"])
        out[g] = {"kept": bool(ok), "gain": gain, "better_folds": better, "base_mean": pair[False]["mean_metric"],
                  "with_group_mean": pair[True]["mean_metric"], "fold_gains": {f: pair[True]["fold_scores"].get(f, np.nan) - pair[False]["fold_scores"].get(f, np.nan)
                                                                              for f in pair[False]["fold_scores"]}}
    for g, why in not_served.items():
        if g in out:
            out[g] = {**out[g], "kept": False, "not_served": why}
    return studies.write_outcome(contest, scale, {"groups": out, "kept": [g for g, v in out.items() if v.get("kept")], "not_served": sorted(not_served),
                                                  "rule": rules["addon"], "default_changed": False})


def run_addons(runner, scale: str = "dev", tier: int = 1, stage: int = 1, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    settings = [s for s in expand_grid(runner.contest_cfg) if s.tier <= tier]
    stats = runner.run_jobs(settings, scale, stage, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    decide_addons(runner.contest, rows, scale, runner.rules)
    return stats
