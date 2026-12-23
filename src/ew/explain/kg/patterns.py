"""Patterns (PLAN 9.5): single symptoms and pairs of symptoms that come before tickets more often than usual.

Input: one row per PC of the training weeks (case PCs and healthy PCs of the sampled frame) with the symptoms that are ON. For every symptom and every
pair of symptoms with at least `min_support` PCs: support (PCs with the pattern), cases (of those, case PCs), ticket rate (cases / support), lift
(rate / the overall rate), Wilson lower bound of the rate, lift x log(support), and the usual issue type and fix of the case tickets (with their shares and
the full fix counts). Rates are measured on the sampled frame (50 healthy PCs per case), so they are higher than in the real fleet; lift is a fair comparison
inside the sample. Ranking scores: lift, lift_log_support, wilson. Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

WILSON_Z = 1.96
SCORES = ("lift", "lift_log_support", "wilson")


def wilson_lower(k: np.ndarray, n: np.ndarray, z: float = WILSON_Z) -> np.ndarray:
    """Lower bound of the Wilson interval of a rate k / n."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    p = np.divide(k, n, out=np.zeros_like(k), where=n > 0)
    den = 1 + z * z / np.maximum(n, 1)
    centre = p + z * z / (2 * np.maximum(n, 1))
    half = z * np.sqrt(np.maximum(p * (1 - p) / np.maximum(n, 1) + z * z / (4 * np.maximum(n, 1) ** 2), 0))
    return np.where(n > 0, (centre - half) / den, 0.0)


def mine(flags: pd.DataFrame, is_case: np.ndarray, fix: Sequence[Optional[str]], issue: Sequence[Optional[str]], min_support: int,
         pairs: bool = True) -> pd.DataFrame:
    """The patterns table (see the module text). flags: boolean [n x symptoms]; fix / issue: per row, None where not a case or unknown."""
    s = flags.to_numpy(dtype=bool)
    names = list(flags.columns)
    case = np.asarray(is_case, dtype=bool)
    n, n_case = len(s), int(case.sum())
    base = n_case / n if n else float("nan")
    fix = np.array([f if isinstance(f, str) else "" for f in fix], dtype=object)
    issue = np.array([f if isinstance(f, str) else "" for f in issue], dtype=object)
    fixes = sorted({f for f in fix if f})
    issues = sorted({f for f in issue if f})
    fx = np.column_stack([(fix == f) for f in fixes]).astype(float) if fixes else np.zeros((n, 0))
    ix = np.column_stack([(issue == f) for f in issues]).astype(float) if issues else np.zeros((n, 0))
    members: List[tuple] = [(i,) for i in range(len(names))]
    if pairs:
        members += [(i, j) for i in range(len(names)) for j in range(i + 1, len(names))]
    rows: List[Dict[str, Any]] = []
    for mem in members:
        m = s[:, mem[0]].copy()
        for j in mem[1:]:
            m &= s[:, j]
        support = int(m.sum())
        if support < min_support:
            continue
        cases = int((m & case).sum())
        fcount = (fx[m & case].sum(axis=0) if fixes else np.zeros(0))
        icount = (ix[m & case].sum(axis=0) if issues else np.zeros(0))
        rate = cases / support
        rows.append({"pattern": " & ".join(names[i] for i in mem), "n_symptoms": len(mem), "support": support, "cases": cases, "rate": rate,
                     "lift": rate / base if base else float("nan"), "wilson": float(wilson_lower(np.array([cases]), np.array([support]))[0]),
                     "lift_log_support": (rate / base) * float(np.log(support)) if base else float("nan"),
                     "usual_issue": issues[int(icount.argmax())] if icount.sum() else "", "usual_issue_share": float(icount.max() / icount.sum()) if icount.sum() else float("nan"),
                     "usual_fix": fixes[int(fcount.argmax())] if fcount.sum() else "", "usual_fix_share": float(fcount.max() / fcount.sum()) if fcount.sum() else float("nan"),
                     "fix_counts": json.dumps({f: int(c) for f, c in zip(fixes, fcount) if c}), "issue_counts": json.dumps({f: int(c) for f, c in zip(issues, icount) if c})})
    cols = ["pattern", "n_symptoms", "support", "cases", "rate", "lift", "wilson", "lift_log_support", "usual_issue", "usual_issue_share", "usual_fix",
            "usual_fix_share", "fix_counts", "issue_counts"]
    return pd.DataFrame(rows, columns=cols)


def matched(patterns: pd.DataFrame, on: frozenset) -> pd.DataFrame:
    """The patterns whose symptoms are all ON for a PC."""
    if patterns.empty:
        return patterns
    ok = [all(sym in on for sym in p.split(" & ")) for p in patterns["pattern"]]
    return patterns[np.array(ok, dtype=bool)]
