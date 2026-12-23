"""Audit of the contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits) contest: every job of the grid (setting x issue x variant of the arms at gap 1) has a stored row, every ok row is complete and has its predictions file. Same checks as
`make audit` (ew.orchestrate.audit) applied to this contest; the out-of-fold and gap-3 jobs are listed apart."""

from __future__ import annotations

import json
from typing import Any, Dict

import pandas as pd

from ew.contest.grid import expand_grid
from ew.contest.store import read_rows
from ew.core import config
from ew.orchestrate import audit as A


def run() -> Dict[str, Any]:
    cfg = config.load_contest_config("frame_v3b")
    rows = read_rows("frame_v3b")
    fv = cfg["frame_variant"]
    variants = [{"arm": a, "scaling": sc, "gap": int(fv["gap_days"])} for a, spec in fv["arms"].items() for sc in spec["scalings"]]
    key = lambda c, s, v, f: (c, json.dumps(s, sort_keys=True), json.dumps(v, sort_keys=True), f)           # noqa: E731
    want = {key(s.candidate_name, s.params, v, "2026-W32_W36") for s in expand_grid(cfg) if s.tier <= 1 for v in variants}
    have, okset = set(), set()
    for r in rows.itertuples():
        k = key(r.candidate, json.loads(r.params_json)["setting"], json.loads(r.variant_json), r.fold)
        have.add(k)
        if r.status == "ok":
            okset.add(k)
    bad = A.check_rows("frame_v3b", rows)["bad_rows"] if len(rows) else []
    oof = rows[rows["fold"].str.startswith("oof")] if len(rows) else rows
    g3 = rows[rows["variant_json"].map(lambda v: json.loads(v).get("gap") == 3)] if len(rows) else rows
    return {"rows": int(len(rows)), "expected_grid_jobs": len(want), "missing": len(want - have), "not_ok": len(want - okset), "bad_rows": len(bad),
            "oof_rows": int(len(oof)), "gap3_rows": int(len(g3)), "status_counts": {k: int(v) for k, v in pd.Series(rows["status"]).value_counts().items()} if len(rows) else {}}
