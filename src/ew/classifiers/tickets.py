"""Ticket text and labels from the ticket store, for the classifiers and the explain code (PLAN 8, 9).

load_ticket_table() reads the weekly ticket files (W05 to W39 only; the locked weeks stay unreadable), keeps the tickets opened before the
tickets cut-off, and returns one row per ticket with the columns asked for. model_text() is the only text a model may read (title +
description; work notes, close notes and close codes are label-only fields and never model inputs). embedding_text() is the text of the
vector database (short description, ". ", the first 300 characters of the description). known_fix() says whether the fix class of a ticket is
known. r1_case_tickets() lists the distinct tickets behind the label-1 rows of frame R1. Settings: configs/labels.yaml (core), configs/frame.yaml
(r1.tickets_cutoff), and the `tickets` block of configs/contests/fix_classifier.yaml.
"""

from __future__ import annotations

from typing import Iterable, List, Optional

import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.core import config, paths
from ew.core.privacy import key as salted_key

_LABELS = config.load_section("labels")["core"]
MODEL_TEXT_FIELDS: List[str] = list(_LABELS["MODEL_TEXT_FIELDS"])
LABEL_ONLY_FIELDS: List[str] = list(_LABELS["LABEL_ONLY_FIELDS"])
TICKET_KEY_PREFIX = "tk"                       # the prefix of the salted ticket key carried by the frame (ew.cases.frame)


def ticket_key(number: str) -> str:
    return salted_key(str(number), TICKET_KEY_PREFIX)


def week_labels(first_week: int, last_week: int) -> List[str]:
    return [f"2026-W{w:02d}" for w in range(first_week, last_week + 1)]


def load_ticket_table(first_week: int, last_week: int, columns: Iterable[str], cutoff: Optional[pd.Timestamp] = None) -> pd.DataFrame:
    """One row per ticket of the given weeks: number, opened_at and the requested ticket-store columns, plus the salted ticket_key."""
    weeks = week_labels(first_week, last_week)
    FO.assert_readable(weeks)
    cutoff = cutoff if cutoff is not None else FR.tickets_cutoff()
    cols = ["number", "opened_at_ts"] + [c for c in columns if c not in ("number", "opened_at_ts")]
    tdir = paths.get_ticket_store()
    parts = [pd.read_parquet(tdir / f"{w}.parquet", columns=cols) for w in weeks if (tdir / f"{w}.parquet").exists()]
    if not parts:
        return pd.DataFrame(columns=["number", "opened_at", "ticket_key"] + [c for c in cols[2:]])
    t = pd.concat(parts, ignore_index=True)
    t["number"] = t["number"].astype(str)
    t["opened_at"] = pd.to_datetime(t.pop("opened_at_ts"))
    t = t[t["opened_at"] < cutoff].drop_duplicates("number").reset_index(drop=True)
    t["ticket_key"] = [ticket_key(n) for n in t["number"]]
    return t


def model_text(df: pd.DataFrame) -> pd.Series:
    """Title + description: the only fields a text model may read."""
    if set(MODEL_TEXT_FIELDS) & set(LABEL_ONLY_FIELDS):
        raise ValueError(f"label-only fields cannot be model inputs: {set(MODEL_TEXT_FIELDS) & set(LABEL_ONLY_FIELDS)}")
    out = df[MODEL_TEXT_FIELDS[0]].fillna("").astype(str)
    for f in MODEL_TEXT_FIELDS[1:]:
        out = out + " " + df[f].fillna("").astype(str)
    return out


def embedding_text(df: pd.DataFrame, chars: int = 300, joiner: str = ". ") -> pd.Series:
    """Short description + joiner + the first `chars` characters of the description."""
    return (df["short_description"].fillna("").astype(str) + joiner + df["description"].fillna("").astype(str).str[:chars]).str.strip()


def template_of(df: pd.DataFrame) -> pd.Series:
    """Ticket title with digits removed: catalogue tickets share a template, so splits can hold whole templates out."""
    return df["short_description"].fillna("").astype(str).str.lower().str.replace(r"\d+", "#", regex=True).str.strip()


def known_fix(resolution: pd.Series, unknown: Iterable[str]) -> np.ndarray:
    return ~resolution.astype(str).isin(set(unknown)).to_numpy()


def r1_case_tickets(frame: pd.DataFrame) -> pd.DataFrame:
    """Distinct tickets behind the label-1 rows of a frame: ticket_key, first row's week, number of rows."""
    c = frame[frame["label"] == 1]
    g = c.groupby("ticket_key").agg(rows=("label", "size"), first_ref_day=("ref_day", "min"), week=("week", "min")).reset_index()
    return g
