"""Data of the fix-classifier contest (PLAN 8.2) and of the knowledge-graph fix methods (PLAN 9.7).

For the fold of week V:
  validation = the R1 case tickets of week V (one row per ticket: its first label-1 row, with the 135 inputs of that row) that have a known fix;
  training   = the device-health tickets (labels v5) with a known fix that were resolved before the Monday of V (the fix is known by then), with their
               text; those that are also R1 case tickets of the fold's training rows carry the 135 inputs of their first training row (the telemetry
               side of the hybrid candidate). `nn_eligible` marks the tickets with an embedding in the nearest-ticket pool: linked device-health tickets.
Classes with fewer than `tickets.min_class_cases` training tickets are merged into `tickets.merged_class` (done by the candidates from the
training tickets alone). Settings: the `tickets` block of configs/contests/fix_classifier.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.classifiers import tickets as T
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str

TEXT_COLS = ["short_description", "description", "resolved_at", "closed_at"]


class FixProvider(P.FrameProvider):
    """Frame provider whose tables are ticket tables (see the module text). Tests may pass a ready ticket table."""

    def __init__(self, cfg: Optional[Dict[str, Any]] = None, pool: Optional[pd.DataFrame] = None):
        super().__init__()
        self.cfg = cfg or config.load_contest_config("fix_classifier")
        self.tcfg = self.cfg["tickets"]
        self._pool = pool

    # ------------------------------------------------------------------------------------------ the ticket pool
    def pool(self) -> pd.DataFrame:
        if self._pool is None:
            first, last = int(self.tcfg["first_week"]), int(self.tcfg["last_week"])
            meta = FR.load_tickets(first, last)
            meta = meta[meta["dh_v5"] & T.known_fix(meta["resolution"], self.tcfg["unknown_fix"])]
            keep = set(meta["number"])
            tdir = paths.get_ticket_store()
            parts = []
            for w in T.week_labels(first, last):
                f = tdir / f"{w}.parquet"
                if f.exists():
                    x = pd.read_parquet(f, columns=["number"] + TEXT_COLS)
                    x["number"] = x["number"].astype(str)
                    parts.append(x[x["number"].isin(keep)])
            text = pd.concat(parts, ignore_index=True).drop_duplicates("number")
            t = meta.merge(text, on="number", how="left")
            t["fixed_at"] = pd.to_datetime(t["resolved_at"], errors="coerce").fillna(pd.to_datetime(t["closed_at"], errors="coerce"))
            t["ticket_key"] = [T.ticket_key(n) for n in t["number"]]
            t["nn_eligible"] = t["pc_key"].notna()
            self._pool = t.drop(columns=["resolved_at", "closed_at"]).reset_index(drop=True)
        return self._pool

    # ------------------------------------------------------------------------------------------ one fold
    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        FO.assert_readable([fold])
        smoke = scale == "smoke"
        f = self._frame("dev" if smoke else scale, variant)        # the 1% PC slice holds no known-fix case ticket in a fold: smoke reads the dev frame (OQ-47)
        tr_mask, va_mask = FO.fold_masks(f, fold)
        cases_tr = f[tr_mask & (f["label"] == 1)].sort_values("ref_day").drop_duplicates("ticket_key")
        cases_va = f[va_mask & (f["label"] == 1)].sort_values("ref_day").drop_duplicates("ticket_key")
        pool = self.pool()
        monday = FO.monday_of(fold)
        train = pool[pool["fixed_at"] < monday].reset_index(drop=True)
        cap = self.tcfg.get("smoke_max_train_tickets") if smoke else self.tcfg.get("max_train_tickets")
        if cap and len(train) > int(cap):
            must = train["nn_eligible"].to_numpy() | train["ticket_key"].isin(set(cases_tr["ticket_key"])).to_numpy()      # the nearest-ticket and telemetry pools stay whole
            rest = np.flatnonzero(~must)
            rng = np.random.RandomState(int(self.tcfg["seed"]))
            take = rng.choice(rest, max(0, min(len(rest), int(cap) - int(must.sum()))), replace=False)
            train = train.iloc[np.sort(np.r_[np.flatnonzero(must), take])].reset_index(drop=True)
        inputs = ["ticket_key", "pc_key", "ref_day", "week"] + F.FEATURE_COLS
        train = train.merge(cases_tr[inputs].rename(columns={"pc_key": "case_pc_key", "ref_day": "case_ref_day", "week": "case_week"}), on="ticket_key", how="left")
        train["has_telemetry"] = train["case_pc_key"].notna()
        train["label"] = train["has_telemetry"].astype(int)
        valid = cases_va[inputs].merge(pool.drop(columns=["pc_key", "week"], errors="ignore"), on="ticket_key", how="inner")
        valid = valid[T.known_fix(valid["resolution"], self.tcfg["unknown_fix"])].reset_index(drop=True)
        if smoke and self.tcfg.get("smoke_max_valid_tickets"):
            valid = valid.iloc[np.argsort([FR.salted_u(k, "fix-smoke") for k in valid["ticket_key"]], kind="mergesort")[:int(self.tcfg["smoke_max_valid_tickets"])]].reset_index(drop=True)
        valid["has_telemetry"] = True
        valid["label"] = 1
        for part in (train, valid):
            part.attrs["fold"] = fold
        return train, valid

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        build = paths.get_ticket_store() / "_build.json"
        return sha256_str(canonical_json({"frame": super().frame_hash(scale, variant), "tickets": self.tcfg,
                                          "ticket_store": sha256_file(build) if build.is_file() else "missing"}))
