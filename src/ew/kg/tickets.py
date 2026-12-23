"""The P tickets of kg_v1: ids (salted), PC, times, the 8 issue flags, the structured resolution fields, and (in memory only) the text used by the embedder.

Population P (results/issue_b_refresh/population/P.parquet) tickets opened before 7 Sep 2026 are matched to the weekly ticket files W05-W36 through the project's key function. A ticket is a
PAST ticket for an alert day d only when it is resolved before d; nothing resolved on or after 7 Sep 2026 is ever a past ticket or embedded. The free text (short description, description, close notes) is
read inside `load` for the embedder and the incident-group words and is never written to disk, to the reports or to the docs.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.frame_v3b import settings as FS
from ew.kg import settings as S

FIELDS = ["close_code", "resolution", "u_resolution_type", "category", "subcategory", "assignment_group", "cause", "u_workaround", "close_notes", "u_possible_root_cause", "state"]
TEXT = ["short_description", "description", "close_notes"]
UNKNOWN_FIX = "Unresolved / other"
MERGED_FIX = "Other fix"
MIN_CLASS = 15


def tdir():
    return S.sub("tickets")


def clean(s: pd.Series) -> pd.Series:
    x = s.astype("object")
    return x.where(x.notna() & (x.astype(str).str.strip() != "") & (x.astype(str) != "nan"), None)


def load(with_text: bool = False) -> Tuple[pd.DataFrame, Optional[List[str]]]:
    """Tickets of P opened before 7 Sep 2026: tk, pc, opened, resolved, t0..t7, any_target, res_hours + the structured fields (assignment group, resolution class, ...). Same order as the texts."""
    P = FS.load_population()
    P = P[pd.to_datetime(P["opened"]) < S.END_VAL].copy()
    want = set(P["tk"])
    ts = paths.get_ticket_store()
    cols = ["number"] + [c for c in FIELDS if c not in TEXT or c == "close_notes"] + [c for c in TEXT if c not in FIELDS]
    cols = list(dict.fromkeys(cols))
    parts = []
    for w in range(5, 37):
        d = pd.read_parquet(ts / f"2026-W{w:02d}.parquet", columns=cols)
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        d = d[d["tk"].isin(want)].drop(columns=["number"])
        parts.append(d)
    S_ = pd.concat(parts, ignore_index=True).drop_duplicates("tk")
    out = P.merge(S_, on="tk", how="left")
    out["opened"] = pd.to_datetime(out["opened"])
    out["resolved"] = pd.to_datetime(out["resolved"])
    texts = None
    if with_text:
        parts_t = []
        for c in TEXT:
            parts_t.append(clean(out[c]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip())
        texts = [" . ".join(x for x in tup if x) for tup in zip(*parts_t)]
    keep = ["tk", "pc", "opened", "resolved", "res_hours", "any_target", "any_excluded"] + [f"t{i}" for i in range(S.K)] + ["close_code", "resolution", "u_resolution_type", "category", "subcategory", "assignment_group", "state"]
    out["has_close_notes"] = clean(out["close_notes"]).notna()
    out["has_cause"] = clean(out["cause"]).notna()
    out["has_workaround"] = clean(out["u_workaround"]).notna()
    out["has_root_cause"] = clean(out["u_possible_root_cause"]).notna()
    out = out[keep + ["has_close_notes", "has_cause", "has_workaround", "has_root_cause"]].reset_index(drop=True)
    for c in ("close_code", "resolution", "u_resolution_type", "category", "subcategory", "assignment_group"):
        out[c] = clean(out[c])
    return out, texts


def fix_label(t: pd.DataFrame) -> pd.Series:
    """The raw fix label: the store's `resolution` class; the unknown class ('Unresolved / other') and empty are None."""
    r = t["resolution"]
    return r.where(r.notna() & (r != UNKNOWN_FIX), None)


def classes(t: pd.DataFrame, train_mask: np.ndarray) -> List[str]:
    """Fix classes with at least MIN_CLASS known training tickets of the 8 issues (the others become MERGED_FIX when they occur)."""
    f = fix_label(t)[train_mask & t["any_target"].to_numpy()]
    vc = f.value_counts()
    keep = sorted(vc[vc >= MIN_CLASS].index)
    return keep


def fix_class(t: pd.DataFrame, keep: List[str]) -> pd.Series:
    f = fix_label(t)
    return f.where(f.isna() | f.isin(keep), MERGED_FIX)


def week_of(ts: pd.Series) -> np.ndarray:
    return pd.to_datetime(ts).dt.isocalendar().week.to_numpy().astype(int)
