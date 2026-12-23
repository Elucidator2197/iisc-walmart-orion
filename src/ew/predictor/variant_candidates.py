"""The data and the candidates of the variants contest (PLAN 7.6): B, A+B and A, scored from the SAVED predictions of their winners. Nothing is trained.

VariantsProvider.get(scale, fold) returns (empty table, the frame rows of the fold with label, weight, known-problem flag and ticket day); its frame hash names the
counted rows of the three source winners, so a source that is run again makes the variants rows stale. VariantCandidate.fit_score finds the counted row of the
source winner for the fold and the seed, reads its saved predictions, and scores them with the measures of the source contest (ew.evaluation.metrics.fold_metrics, on the
rows that have a score), so the ROC-AUC equals the one the source row stored; the row says which source row it read and whether the two agree. A winner that does not
exist (A+B when no score set passed its test), a fold it did not run or a seed it did not run is stored as a skipped job with the reason (it is not a failure).
Settings: configs/contests/variants.yaml.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import frame as FR
from ew.cases import provider as P
from ew.contest import results
from ew.contest.candidate import Candidate, Skip
from ew.contest.provider import DataProvider
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_str
from ew.evaluation import metrics as M

ATTR_COLS = ["pc_key", "ref_day", "week", "weight", "known_problem", "ticket_opened", "label"]


def source_winner(contest: str, scale: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """(the winner file of a source contest at a scale, or None) and the reason when there is none."""
    p = paths.get_winner_path(contest, scale)
    if not p.is_file():
        return None, f"the winner file of {contest} at scale {scale} does not exist: run the {contest} contest first"
    body = json.loads(p.read_text(encoding="utf-8"))
    if "part1" in body and not body.get("adopted"):
        return body, ("not adopted: no score set passed the add-on rule in the test of the A+B contest (results/a_plus_b winner file says adopted: false), "
                      "so there is no A+B winner and B stays")
    if results.chosen_setting(contest, body) is None:
        return body, f"the winner file of {contest} names no setting (A+B adopted but its finalist rerun has no winner yet, or the file is an outcome without a setting)"
    return body, ""


class VariantsProvider(DataProvider):
    """The fold tables of the variants contest; the train table is empty on purpose (nothing is trained)."""

    def __init__(self, cfg: Optional[Dict[str, Any]] = None):
        self.cfg = cfg or config.load_contest_config("variants")
        self.sources: Dict[str, str] = dict(self.cfg["variants"]["sources"])
        self._hash: Dict[str, str] = {}
        self._frame: Dict[str, pd.DataFrame] = {}

    def _attrs(self, scale: str) -> pd.DataFrame:
        if scale not in self._frame:
            f = pd.read_parquet(P.frame_location(FR.FrameSettings(), scale), columns=ATTR_COLS)
            f["ref_day"] = pd.to_datetime(f["ref_day"])
            self._frame = {scale: f}
        return self._frame[scale]

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        a = self._attrs(scale)
        valid = a[a["week"] == fold].reset_index(drop=True)
        valid.attrs["scale"] = scale
        train = valid.iloc[0:0].copy()
        train.attrs["scale"] = scale
        return train, valid

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        if scale not in self._hash:
            parts: Dict[str, Any] = {}
            for name, contest in self.sources.items():
                body, why = source_winner(contest, scale)
                rows = results.chosen_rows(contest, scale, body) if (body is not None and not why) else pd.DataFrame()
                parts[name] = {"source": contest, "reason": why,
                               "keys": sorted(rows["key"]) if len(rows) else [], "frame_hashes": sorted(set(rows["frame_hash"])) if len(rows) else []}
            base = FR.frame_hash(P.scale_settings(FR.FrameSettings(), scale), scale)
            self._hash[scale] = sha256_str(canonical_json({"scale": scale, "frame": base, "sources": parts}))
        return self._hash[scale]

    def data_hash(self) -> str:
        return FR.data_identity()


class VariantCandidate(Candidate):
    """One variant (B, A+B or A): the saved predictions of its source winner, scored."""

    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any]):
        super().__init__(name=name, family=name, simplicity_rank=simplicity_rank, requires=())
        self.source = cfg["variants"]["sources"][name]
        self.thresholds = cfg["thresholds"]
        self._chosen: Dict[str, Any] = {}

    def _source_rows(self, scale: str):
        if scale not in self._chosen:
            body, why = source_winner(self.source, scale)
            rows = pd.DataFrame()
            if not why and body is not None:
                rows = results.chosen_rows(self.source, scale, body)
                if rows.empty:
                    why = f"the winner of {self.source} has no counted row at scale {scale} (its rows are stale or missing): run the {self.source} contest again"
            self._chosen[scale] = (body, rows, why)
        return self._chosen[scale]

    def fit_score(self, train, valid, params, seed):
        scale, fold = str(valid.attrs.get("scale", "")), str(valid["week"].iloc[0])
        body, src, why = self._source_rows(scale)
        if why:
            raise Skip(f"{self.name}: {why}")
        mine = src[(src["fold"] == fold) & (src["seed"] == seed)]
        if mine.empty:
            have = sorted({int(s) for s in src[src["fold"] == fold]["seed"]})
            raise Skip(f"{self.name}: the winner of {self.source} has no counted row for {fold} and seed {seed}"
                       + (f" (it ran seeds {have} on this fold)" if have else " (it did not run this fold)"))
        row = mine.iloc[0]
        p = pd.read_parquet(paths.get_prediction_path(self.source, row["key"]))
        p["ref_day"] = pd.to_datetime(p["ref_day"])
        merged = valid.merge(p[["pc_key", "ref_day", "score"]], on=["pc_key", "ref_day"], how="left", validate="one_to_one")
        if merged["score"].isna().all() and len(merged):
            raise ValueError(f"the saved predictions of {self.source} (row {row['key'][:12]}) share no row with the frame rows of {fold}")
        score = merged["score"].to_numpy(float)
        ok = ~np.isnan(score)
        sub = merged[ok].reset_index(drop=True)
        m: Dict[str, Any] = M.fold_metrics(sub, score[ok], self.thresholds)
        stored = json.loads(row["metrics_json"]).get("roc_auc")
        m["rows_scored"], m["rows_missing"] = int(ok.sum()), int((~ok).sum())
        m.update({"source_contest": self.source, "source_row_key": str(row["key"]), "source_roc_auc": stored,
                  "matches_source": bool(stored is not None and (abs(float(stored) - m["roc_auc"]) < 1e-9 or (stored != stored and m["roc_auc"] != m["roc_auc"])))})
        preds = pd.DataFrame({"pc_key": merged["pc_key"].to_numpy(), "ref_day": merged["ref_day"].astype(str).to_numpy(),
                              "label": merged["label"].to_numpy(int), "score": score})
        resolved = {"variant": self.name, "source_contest": self.source, "source_candidate": str(row["candidate"]),
                    "source_setting": json.loads(row["params_json"])["setting"], "source_seed": int(seed), "source_row_key": str(row["key"]), "source_scale": scale}
        return preds, m, resolved


def make_variant_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    return {c["name"]: VariantCandidate(c["name"], int(c["simplicity_rank"]), cfg) for c in cfg["candidates"]}
