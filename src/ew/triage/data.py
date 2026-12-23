"""Data of the ticket-triage contest (PLAN 8.6): for each ticket the text score (Signal A) and the telemetry risk, both out of fold, and the label "hardware fix".

Population: the tickets behind the rows of frame R1 that carry a ticket (`label_any` 1 and a `ticket_key`: the PC is monitored, the frame has its 135 inputs) whose fix class is
a hardware fix (1) or a software fix (0) (ew.classifiers.label_data.label_of; any other fix has no label). For the fold of week V: validation = those tickets of week V;
training = those of the weeks before V without the rows the frame purges for V (ew.cases.folds.fold_masks).

Where the two scores come from (nothing is read from a file the contests did not write; a missing source is an error that names it, never a silent default):
  text score (a)       the winner of the label_classifier contest at the same scale (results/label_classifier/winner[_scale].json: family and settings). A validation ticket is scored by
                       a model fitted on the label contest's own training tickets of the weeks before V (ew.classifiers.label_data.LabelProvider.sample); a training ticket by a model
                       fitted on the same tickets without the ticket's group (`n_groups` groups, from a salted hash of the ticket key), so no ticket is scored by a model that saw it.
                       A model that gives only a margin goes through a sigmoid.
  telemetry risk (b)   the winner of the predictor contest at the same scale (family and settings): fitted on the frame's training rows of the fold; a validation ticket is scored by that
                       model, a training ticket by a model fitted without the ticket's PC group (ew.detectors.base.oof_group, the groups the detector scores use).
Both fits happen when the fold is first asked for, and the table of the fold is kept in data/features/triage_scores/<scale>/ under a name that holds the hash of its sources
(frame, both winners, settings, the code of this package), so the 16 settings of a fold share it and any change makes a new table. Smoke scale reads the dev frame (the 1% slice
holds few tickets) with at most `smoke_max_valid_tickets` validation tickets.
A table can be given to the provider (tests); then it only splits it by week. Settings: the `tickets` block of configs/contests/ticket_triage.yaml.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.classifiers import label_data as LD
from ew.classifiers import label_text as LT
from ew.classifiers import tickets as T
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.detectors.base import OOF_GROUPS, oof_groups
from ew.predictor import families

TABLE_COLUMNS = ["pc_key", "frame_pc_key", "ref_day", "week", "label", "text", "telemetry"]
FitPredict = Callable[[pd.DataFrame, pd.DataFrame], np.ndarray]


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def read_winner(contest: str, scale: str) -> Dict[str, Any]:
    """The `setting` block of a contest's winner file at a scale, or an error that names the file and what writes it."""
    p = paths.get_winner_path(contest, scale)
    if not p.is_file():
        raise FileNotFoundError(f"ticket_triage reads the winner of the {contest} contest at scale '{scale}': {p} is missing; run the {contest} contest at that scale first "
                                f"(the text score and the telemetry risk are made with its winning setting)")
    return json.loads(p.read_text(encoding="utf-8"))["setting"]


def group_of(keys: Any, n_groups: int, salt: str) -> np.ndarray:
    """Group 0..n_groups-1 of each key from a salted hash (the same key is always in the same group)."""
    return np.array([min(n_groups - 1, int(FR.salted_u(str(k), salt) * n_groups)) for k in keys], dtype=int)


def grouped_scores(fit_predict: FitPredict, fit_rows: pd.DataFrame, fit_group: np.ndarray, score_rows: pd.DataFrame, score_group: np.ndarray, n_groups: int) -> np.ndarray:
    """Out-of-fold scores: the rows of group g are scored by a model fitted on the fit rows of the other groups. A group with no score row costs no fit."""
    out = np.full(len(score_rows), np.nan)
    for g in range(n_groups):
        m = score_group == g
        if m.any():
            out[m] = fit_predict(fit_rows[fit_group != g].reset_index(drop=True), score_rows[m].reset_index(drop=True))
    return out


# ------------------------------------------------------------------------------------------------ the two score makers
def text_scorer(family: str, params: Dict[str, Any], seed: int, label_cfg: Dict[str, Any], store=None) -> FitPredict:
    """fit_predict(train tickets, tickets to score) -> P(hardware fix): the label-classifier family fitted as the label contest fits it (ew.classifiers.label_text)."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    cand = LT.LabelTextCandidate(family, 1, label_cfg, store)

    def fit_predict(train: pd.DataFrame, score: pd.DataFrame) -> np.ndarray:
        y = train["label"].to_numpy(int)
        if len(np.unique(y)) < 2:
            raise ValueError("the text model needs training tickets of both fix kinds")
        if family == "minilm_logistic":
            model = LogisticRegression(max_iter=3000, **LT.split_params(params)[1]).fit(cand._embed(train), y)
            x = cand._embed(score)
        else:
            tf, clf = LT.split_params(params)
            model = Pipeline([("tfidf", TfidfVectorizer(**{"max_features": int(label_cfg["text"]["tfidf_max_features"]), **tf})),
                              ("clf", LT.make_classifier(family, clf, seed))]).fit(T.model_text(train).to_numpy(), y)
            x = T.model_text(score).to_numpy()
        raw, thr = LT.scores_of(model, x)
        return raw if thr == 0.5 else sigmoid(raw)

    return fit_predict


def telemetry_scorer(family: str, params: Dict[str, Any], seed: int, thresholds: Dict[str, Any], frame_path: Optional[str] = None) -> FitPredict:
    """fit_predict(training frame rows, frame rows to score) -> the predictor's risk: the predictor family fitted as the predictor contest fits it (ew.predictor.families)."""
    cand = families.FamilyCandidate(family, 1, thresholds)

    def fit_predict(train: pd.DataFrame, score: pd.DataFrame) -> np.ndarray:
        counts = np.bincount(train["label"].to_numpy(int), minlength=2)
        if (counts > 0).sum() < 2 or counts.min() < 3:
            raise ValueError(f"the telemetry model needs at least 3 training rows of each class (got {int(counts[0])} healthy, {int(counts[1])} cases)")
        for d in (train, score):                                      # the profile codes are joined from the frame's side file by the path in attrs
            if frame_path:
                d.attrs["frame_path"] = frame_path
        tr, sc = cand.prepare(train, score, params, seed)
        profile = bool(params.get("profile_codes"))
        model = families.build_model(family, params, seed).fit(families.matrix(tr, profile), tr["label"].to_numpy(int))
        return model.predict_proba(families.matrix(sc, profile))[:, 1]

    return fit_predict


# ------------------------------------------------------------------------------------------------ the provider
class TriageProvider(P.FrameProvider):
    def __init__(self, cfg: Optional[Dict[str, Any]] = None, table: Optional[pd.DataFrame] = None, frame: Optional[pd.DataFrame] = None,
                 tickets: Optional[pd.DataFrame] = None, text_fn: Optional[FitPredict] = None, telemetry_fn: Optional[FitPredict] = None,
                 label_sample: Optional[Callable[[str], pd.DataFrame]] = None, cache_dir: Optional[Path] = None):
        """table: ready triage table (tests). frame/tickets/text_fn/telemetry_fn/label_sample: injected pieces (tests); each defaults to the real source."""
        super().__init__()
        self.cfg = cfg or config.load_contest_config("ticket_triage")
        self.tcfg = self.cfg["tickets"]
        self._table, self._frame_in, self._tickets, self._text_fn, self._tel_fn = table, frame, tickets, text_fn, telemetry_fn
        self._label_sample, self._cache_dir = label_sample, cache_dir
        self._made: Dict[Tuple[str, str, str], pd.DataFrame] = {}

    # -------------------------------------------------------------------------------------- sources
    def _scale_for_frame(self, scale: str) -> str:
        return "dev" if scale == "smoke" else scale

    def frame_rows(self, scale: str, variant: Optional[Dict[str, Any]]) -> pd.DataFrame:
        """The frame of the scale (smoke: the dev frame) without the profile columns (they live in a side file, joined by the telemetry model when it asks for them)."""
        if self._frame_in is not None:
            return self._frame_in
        f = self._frame(self._scale_for_frame(scale), variant)
        return f.drop(columns=[c for c in F.PROFILE_COLS if c in f.columns])

    def frame_path(self, scale: str, variant: Optional[Dict[str, Any]]) -> Optional[str]:
        return None if self._frame_in is not None else str(self.location(FR.settings_from_variant(variant), self._scale_for_frame(scale)))

    def ticket_info(self) -> pd.DataFrame:
        """One row per labelled ticket (hardware or software fix) of the ticket weeks: ticket_key, number, text fields, y (1 hardware, 0 software)."""
        if self._tickets is None:
            t = T.load_ticket_table(int(self.tcfg["first_week"]), int(self.tcfg["last_week"]), ["short_description", "description", "resolution"])
            t["label"] = LD.label_of(t["resolution"])
            self._tickets = t[t["label"] >= 0].reset_index(drop=True)
        return self._tickets

    def label_training(self, scale: str) -> pd.DataFrame:
        """The label contest's own labelled tickets (its tuning sample) at this scale: the text model's training pool."""
        if self._label_sample is not None:
            return self._label_sample(scale)
        return LD.LabelProvider().sample(scale)

    def winners(self, scale: str) -> Dict[str, Dict[str, Any]]:
        return {c: read_winner(c, scale) for c in (self.tcfg["text_contest"], self.tcfg["telemetry_contest"])}

    def code_identity(self) -> str:
        here = Path(__file__).resolve().parent
        return sha256_str(sha256_file(here / "data.py") + sha256_file(here / "fusions.py"))

    # -------------------------------------------------------------------------------------- the table of a fold
    def triage_rows(self, f: pd.DataFrame, fold: str) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """(training frame rows, training tickets, validation tickets) of the fold; the tickets are the frame rows that carry a ticket, joined to its text and label."""
        tr_mask, va_mask = FO.fold_masks(f, fold)
        has = (f["label_any"].to_numpy() == 1) & (f["ticket_key"].fillna("").astype(str).to_numpy() != "")
        info = self.ticket_info()[["ticket_key", "number", "short_description", "description", "label"]].rename(columns={"label": "y_hw"})
        role = np.where(tr_mask, "train", np.where(va_mask, "valid", ""))
        tix = f.assign(_role=role)[has].rename(columns={"label": "frame_label"}).merge(info, on="ticket_key", how="inner")
        tix = tix.assign(label=tix["y_hw"].astype(int))
        return f[tr_mask].reset_index(drop=True), tix[tix["_role"] == "train"].reset_index(drop=True), tix[tix["_role"] == "valid"].reset_index(drop=True)

    def make_table(self, scale: str, fold: str, variant: Optional[Dict[str, Any]]) -> pd.DataFrame:
        FO.assert_readable([fold])
        f = self.frame_rows(scale, variant)
        ftr, tix_tr, tix_va = self.triage_rows(f, fold)
        cap = self.tcfg.get("smoke_max_valid_tickets")
        if scale == "smoke" and cap and len(tix_va) > int(cap):
            keep = np.argsort([FR.salted_u(k, "triage-smoke") for k in tix_va["ticket_key"]], kind="mergesort")[:int(cap)]
            tix_va = tix_va.iloc[np.sort(keep)].reset_index(drop=True)
        n, seed = int(self.tcfg["n_groups"]), int(self.tcfg["seed"])
        win = self.winners(scale)
        tw, pw = win[self.tcfg["text_contest"]], win[self.tcfg["telemetry_contest"]]
        text_fn = self._text_fn or text_scorer(tw["family"], tw["params"], seed, config.load_contest_config(self.tcfg["text_contest"]))
        tel_fn = self._tel_fn or telemetry_scorer(pw["family"], pw["params"], seed, config.load_contest_config(self.tcfg["telemetry_contest"])["thresholds"],
                                                  self.frame_path(scale, variant))
        pool = self.label_training(scale)
        pool = pool[pool["week"] < fold].reset_index(drop=True)
        salt = str(self.tcfg["group_salt"])
        parts = []
        for part, tix in (("train", tix_tr), ("valid", tix_va)):
            if len(tix) == 0:
                continue
            if part == "train":
                a = grouped_scores(text_fn, pool, group_of(pool["ticket_key"], n, salt), tix, group_of(tix["ticket_key"], n, salt), n)
                b = grouped_scores(tel_fn, ftr, oof_groups(ftr["pc_key"]), tix, oof_groups(tix["pc_key"]), OOF_GROUPS)
            else:
                a, b = text_fn(pool, tix), tel_fn(ftr, tix)
            parts.append(pd.DataFrame({"pc_key": tix["ticket_key"].to_numpy(), "frame_pc_key": tix["pc_key"].to_numpy(), "ref_day": pd.to_datetime(tix["ref_day"]).to_numpy(),
                                       "week": tix["week"].to_numpy(), "label": tix["label"].to_numpy(int), "text": a, "telemetry": b, "part": part}))
        return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=TABLE_COLUMNS + ["part"])

    def table_name(self, scale: str, fold: str, variant: Optional[Dict[str, Any]]) -> str:
        return sha256_str(canonical_json({"frame": self.frame_hash(scale, variant), "fold": fold}))[:16]

    def table(self, scale: str, fold: str, variant: Optional[Dict[str, Any]]) -> pd.DataFrame:
        key = (scale, fold, canonical_json(variant or {}))
        if key not in self._made:
            cache = (self._cache_dir or paths.get_features_dir() / "triage_scores") / scale / f"{fold}_{self.table_name(scale, fold, variant)}.parquet"
            if cache.is_file():
                self._made[key] = pd.read_parquet(cache)
            else:
                t = self.make_table(scale, fold, variant)
                cache.parent.mkdir(parents=True, exist_ok=True)
                t.to_parquet(cache, index=False)
                self._made[key] = t
        return self._made[key]

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        if self._table is not None:
            t = self._table
            train, valid = t[t["week"] < fold].reset_index(drop=True), t[t["week"] == fold].reset_index(drop=True)
        else:
            t = self.table(scale, fold, variant)
            train, valid = t[t["part"] == "train"].reset_index(drop=True), t[t["part"] == "valid"].reset_index(drop=True)
        for part in (train, valid):
            part.attrs["fold"] = fold
        return train, valid

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        if self._table is not None:
            return sha256_str(canonical_json({"table": int(len(self._table)), "sum": float(self._table["text"].sum() + self._table["telemetry"].sum())}))
        parts: Dict[str, Any] = {"triage": self.tcfg, "code": self.code_identity()}
        try:
            parts["frame"] = FR.frame_hash(P.scale_settings(FR.settings_from_variant(variant), self._scale_for_frame(scale)), self._scale_for_frame(scale)) if self._frame_in is None else "injected"
        except Exception as exc:                                    # a frame not built yet: the hash says so (the job then fails in get() with the real message)
            parts["frame"] = f"unavailable: {type(exc).__name__}"
        parts["winners"] = {c: (json.loads(paths.get_winner_path(c, scale).read_text(encoding="utf-8")).get("setting") if paths.get_winner_path(c, scale).is_file() else "missing")
                            for c in (self.tcfg["text_contest"], self.tcfg["telemetry_contest"])}
        build = paths.get_ticket_store() / "_build.json"
        parts["ticket_store"] = sha256_file(build) if build.is_file() else "missing"
        return sha256_str(canonical_json(parts))

