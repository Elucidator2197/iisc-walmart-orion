"""The knowledge-graph contest on the engine (PLAN 9.7): the fix-suggestion methods scored on the case tickets of the validation week that have a known fix.

KGCandidate builds the fold's context once (ew.explain.kg.context) and calls the method of the candidate: most_common_fix, random_fix, graph_nearest_cases,
graph_patterns, tfidf_nearest_cases, text_classifier, text_plus_graph (Tier 2). Each job returns top-1 and top-3 accuracy, macro and micro F1, the confusion
matrix, Recall@k and Precision@k of the retrieved cases (neighbour methods), the reference's top-1 and top-3, and n (tickets scored, training case tickets,
classes). decide_kg() applies the rule of the plan: a method beats always the most common fix only if an exact McNemar test (pooled over the folds) gives
p below 0.05 and its accuracy is higher. Settings: configs/contests/kg.yaml (the TF-IDF settings are those of fix_classifier.yaml).
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.core import config, paths
from ew.evaluation import metrics as M
from ew.evaluation import significance as SG
from ew.explain.kg import context as CX
from ew.explain.kg import most_common, nearest_cases, pattern_fix, random_fix, text_classifier, tfidf_cases


class KGCandidate(Candidate):
    def __init__(self, name: str, family: str, simplicity_rank: int, cfg: Dict[str, Any], names_dir=None, history=None, registry=None, fix_provider=None,
                 fix_candidate_factory=None):
        super().__init__(name=name, family=family, simplicity_rank=simplicity_rank, requires=("sklearn", "networkx"))
        self.cfg, self.k = cfg, cfg["kg"]
        self.names_dir, self.history, self.registry = names_dir, history, registry
        self.fix_provider, self.fix_candidate_factory = fix_provider, fix_candidate_factory
        self._ctx: Dict[Tuple[str, str, int, int], CX.KGData] = {}
        self._fix_cache: Dict[Tuple[str, str], Tuple[pd.DataFrame, pd.DataFrame]] = {}

    def context(self, train: pd.DataFrame, valid: pd.DataFrame) -> CX.KGData:
        key = (str(train.attrs.get("scale", "")), str(train.attrs.get("fold", "")), len(train), len(valid))
        if key not in self._ctx:
            self._ctx[key] = CX.prepare(train, valid, self.k, self.names_dir, self.history, self.registry)
        return self._ctx[key]

    # ---------------------------------------------------------------------------------------- text classifier
    def _fix_side(self, train: pd.DataFrame):
        from ew.classifiers.fix_data import FixProvider
        from ew.classifiers.fix_text import FixCandidate
        scale, fold = str(train.attrs["scale"]), str(train.attrs["fold"])
        if (scale, fold) not in self._fix_cache:
            prov = self.fix_provider or FixProvider()
            self._fix_cache[(scale, fold)] = prov.get(scale, fold)
        fixcfg = config.load_contest_config("fix_classifier")
        w = text_classifier.winner_params(self.k)
        cand = self.fix_candidate_factory(w["candidate"], fixcfg) if self.fix_candidate_factory else FixCandidate(w["candidate"], "text_linear", 0, fixcfg)
        return cand, self._fix_cache[(scale, fold)], w

    def scores(self, train, valid, ctx: CX.KGData, params: Dict[str, Any], seed: int):
        """(class scores, retrieved positions or None, retrieved labels or None, extra resolved info)."""
        n = len(ctx.valid)
        pct = int(self.k["symptom_percentile"])
        if self.name == "most_common_fix":
            return most_common.scores(ctx, n), None, None, {}
        if self.name == "random_fix":
            return random_fix.scores(ctx, n, int(params["draw_seed"])), None, None, {}
        if self.name == "graph_nearest_cases":
            p, order, lab = nearest_cases.scores(ctx, int(params["k"]), params["drop_factor"], pct)
            return p, order, lab, {"symptom_percentile": pct}
        if self.name == "graph_patterns":
            p, best = pattern_fix.scores(ctx, int(params["percentile"]), int(params["min_support"]), params["scoring"])
            return p, None, None, {"matched_valid_tickets": int(np.isfinite(best).sum())}
        if self.name == "tfidf_nearest_cases":
            fixcfg = config.load_contest_config("fix_classifier")["tickets"]
            p, order, lab = tfidf_cases.scores(ctx, int(params["k"]), fixcfg["tfidf"])
            return p, order, lab, {"tfidf": {k: str(v) for k, v in fixcfg["tfidf"].items()}}
        cand, (fix_train, fix_valid), w = self._fix_side(train)
        text = text_classifier.scores(cand, fix_train, ctx.valid["ticket_key"], fix_valid, w["params"], ctx.classes, self.k["merged_class"], seed)
        if self.name == "text_classifier":
            return text, None, None, {"classifier": w}
        g, order, lab = nearest_cases.scores(ctx, int(params["k"]), "none", pct)
        return text_classifier.fuse(g, text, float(params["graph_weight"])), order, lab, {"classifier": w, "graph_weight": params["graph_weight"]}

    def fit_score(self, train, valid, params, seed):
        ctx = self.context(train, valid)
        if len(ctx.valid) == 0:
            raise ValueError("no validation ticket with a known fix in this fold (nothing to score)")
        proba, order, labels, extra = self.scores(train, valid, ctx, params, seed)
        y = ctx.valid["fix_class"].to_numpy()
        m = M.classification_metrics(y, proba, ctx.classes)
        ref = np.tile(ctx.prior(), (len(y), 1))
        rt = M.topk_accuracy(y, ref, ctx.classes)
        m.update({"reference_top1": rt["top1"], "reference_top3": rt["top3"], "n_valid_tickets": int(len(y)), "n_train_case_tickets": int(len(ctx.train_cases)),
                  "n_train_known_fix_tickets": int((ctx.train_cases["fix_class"] != "").sum()), "n_classes": len(ctx.classes)})
        if order is not None:
            hit = labels[order] == y[:, None]
            for k in (1, 3, 5):
                if order.shape[1] >= 1:
                    m[f"recall_at_{k}_cases"] = float(hit[:, :min(k, hit.shape[1])].any(axis=1).mean())
                    m[f"precision_at_{k}_cases"] = float(hit[:, :min(k, hit.shape[1])].mean())
        rank = np.argsort(-proba, axis=1, kind="mergesort")
        classes = np.asarray(ctx.classes)
        preds = pd.DataFrame({"pc_key": ctx.valid["ticket_key"].to_numpy(), "ref_day": pd.to_datetime(ctx.valid["opened_at"]).dt.strftime("%Y-%m-%d").to_numpy(),
                              "label": 1, "score": proba.max(axis=1), "true_class": y, "pred_class": classes[rank[:, 0]],
                              "correct_top1": classes[rank[:, 0]] == y, "correct_top3": [yy in classes[r[:3]] for yy, r in zip(y, rank)]})
        return preds, m, {**params, **extra, "classes": ctx.classes}


def make_kg_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: KGCandidate(c["name"], c["family"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}


def decide_kg(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Top-1 accuracy decides; a method beats always the most common fix only with McNemar p < 0.05 pooled over the folds. n is printed in the file."""
    from ew.predictor import studies
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    if ok.empty:
        return None
    pooled: Dict[str, Dict[str, np.ndarray]] = {}
    for r in ok.itertuples():
        sid = f"{r.candidate}|{json.dumps(json.loads(r.params_json)['setting'], sort_keys=True)}"
        p = pd.read_parquet(paths.get_prediction_path(contest, r.key), columns=["pc_key", "correct_top1", "correct_top3"])
        d = pooled.setdefault(sid, {"keys": [], "t1": [], "t3": []})
        d["keys"] += [f"{r.fold}|{k}" for k in p["pc_key"]]
        d["t1"] += p["correct_top1"].tolist()
        d["t3"] += p["correct_top3"].tolist()
    ref_id = next((s for s in pooled if s.startswith("most_common_fix|")), None)
    ref = pooled.get(ref_id)
    table = selector.setting_table(rows, scale, rules["metric"])
    for e in table:
        sid = f"{e['candidate']}|{json.dumps(e['setting'], sort_keys=True)}"
        d = pooled.get(sid)
        e["n_tickets"] = len(d["t1"]) if d else 0
        e["top3_pooled"] = float(np.mean(d["t3"])) if d else float("nan")
        e["top1_pooled"] = float(np.mean(d["t1"])) if d else float("nan")
        if d and ref and d["keys"] == ref["keys"]:
            mc = SG.mcnemar_exact(d["t1"], ref["t1"])
            e["mcnemar_p"], e["only_method_right"], e["only_reference_right"] = mc["p"], mc["only_a"], mc["only_b"]
            e["beats_reference"] = bool(mc["p"] < 0.05 and mc["accuracy_a"] > mc["accuracy_b"] and e["candidate"] != "most_common_fix")
        else:
            e["mcnemar_p"], e["beats_reference"] = float("nan"), False
    beating = [e for e in table if e["beats_reference"]]
    winner = selector.pick_winner(beating, rules["margin"], rules["switching"])[0] if beating else next((e for e in table if e["candidate"] == "most_common_fix"), table[0])
    return studies.write_outcome(contest, scale, {
        "winner": dict(studies._brief(winner), candidate=winner["candidate"], top1_pooled=winner["top1_pooled"], n_tickets=winner["n_tickets"]),
        "no_method_beats_reference": not beating, "rule": "top-1 accuracy; a method beats the reference only with McNemar p < 0.05 (pooled over the folds)",
        "n_tickets_per_setting": winner["n_tickets"],
        "settings": [dict(studies._brief(e), candidate=e["candidate"], n_tickets=e["n_tickets"], top1_pooled=e["top1_pooled"], top3_pooled=e["top3_pooled"],
                          mcnemar_p=e["mcnemar_p"], beats_reference=e["beats_reference"]) for e in selector.rank(table)]})
