"""Audit of the Issue B contest: every job of the grid (setting x issue x frame variant) has a stored row, every ok row is complete and has its predictions file. Same checks as `make audit` (ew.orchestrate.audit) applied to this contest."""

from __future__ import annotations

import json
from typing import Any, Dict

import pandas as pd

from ew.contest.grid import expand_grid
from ew.contest.store import read_rows
from ew.core import config
from ew.orchestrate import audit as A


def run() -> Dict[str, Any]:
    """{'rows', 'expected_jobs', 'missing', 'bad_rows', 'status_counts'} for results/issue_b."""
    cfg = config.load_contest_config("issue_b")
    rows = read_rows("issue_b")
    fv = cfg["frame_variant"]
    variants = [{"input_set": s, "scaling": sc} for sc in fv["scalings"] for s in fv["input_sets"]]
    want = {(s.candidate_name, json.dumps(s.params, sort_keys=True), json.dumps(v, sort_keys=True)) for s in expand_grid(cfg) if s.tier <= 1 for v in variants}
    have = set()
    for r in rows.itertuples():
        have.add((r.candidate, json.dumps(json.loads(r.params_json)["setting"], sort_keys=True), json.dumps(json.loads(r.variant_json), sort_keys=True)))
    ok = rows[rows["status"] == "ok"]
    okset = {(r.candidate, json.dumps(json.loads(r.params_json)["setting"], sort_keys=True), json.dumps(json.loads(r.variant_json), sort_keys=True)) for r in ok.itertuples()}
    bad = A.check_rows("issue_b", rows)["bad_rows"] if len(rows) else []
    return {"rows": int(len(rows)), "expected_jobs": len(want), "missing": len(want - have), "not_ok": len(want - okset), "bad_rows": len(bad),
            "status_counts": {k: int(v) for k, v in pd.Series(rows["status"]).value_counts().items()} if len(rows) else {}}
