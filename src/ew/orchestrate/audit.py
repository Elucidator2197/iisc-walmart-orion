"""`make audit` (python -m ew audit): the check that nothing went unsaved. Writes results/_audit.json and the caller exits non-zero if anything is missing.

For every contest of run_order and every scale that has rows:
  1. jobs: the settings the recipe runs at that scale (ew.orchestrate.steps.expected_settings) x folds x seeds are compared with the stored rows; every job with no
     row (any status) is listed. Scales whose settings cannot be known from the YAML alone (finalists, settings built at run time) are listed as `not checked`.
  2. rows: every ok row has every column of the AG2 schema filled (no null, no empty JSON) and a predictions file with the prediction columns.
  3. winners: every winner file traces to stored rows of its scale (the winning candidate and setting are among the ok rows; a full-scale winner is not marked
     not_for_freeze), and no winner exists for a scale without ok rows.
And, once for the project: every data and case step wrote its counts CSV (the frame counts next to every frame, the data-gate checks, the cleaning log, the L0 counts).
Settings: configs/project.yaml (run_order, tiers), the contest YAMLs.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest.store import JSON_COLUMNS, PREDICTION_COLUMNS, REQUIRED_COLUMNS
from ew.core import config, paths
from ew.orchestrate import progress, steps


def _setting_key(name: str, setting: Dict[str, Any], fold: str, seed: int, scale: str) -> str:
    return json.dumps([name, setting, fold, int(seed), scale], sort_keys=True, default=str)


def stored_rows(contest: str) -> pd.DataFrame:
    from ew.contest.store import read_rows
    return read_rows(contest)


def expected_keys(contest: str, tier: int, rows: pd.DataFrame) -> Optional[Dict[str, set]]:
    """{scale: set of job keys} the recipes expect at each scale that has rows; None for a scale whose settings are not known from the YAML (callers then treat every
    stored row as current)."""
    cfg = config.load_contest_config(contest)
    out: Dict[str, set] = {}
    for scale in sorted(rows["scale"].unique()) if len(rows) else []:
        exp = steps.expected_settings(contest, scale, tier)
        if exp is None:
            return None
        fs = steps.folds_and_seeds(cfg, scale)
        out[scale] = {_setting_key(s.candidate_name, s.params, f, sd, scale) for s in exp for f in fs["folds"] for sd in fs["seeds"]}
    return out


def latest_status(rows: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """{job identity: {status, scale, seconds}} of the newest row of every job (a job is its candidate, setting, fold, seed and scale; a code change gives it a new row
    key, and the newest row speaks for the job)."""
    out: Dict[str, Dict[str, Any]] = {}
    for r in rows.sort_values("finished").itertuples():
        out[_setting_key(r.candidate, json.loads(r.params_json)["setting"], r.fold, r.seed, r.scale)] = {"status": r.status, "scale": r.scale, "seconds": r.seconds}
    return out


def check_jobs(contest: str, rows: pd.DataFrame, tier: int) -> Dict[str, Any]:
    out: Dict[str, Any] = {"missing": [], "not_checked": [], "scales": {}}
    cfg = config.load_contest_config(contest)
    have = {_setting_key(r.candidate, json.loads(r.params_json)["setting"], r.fold, r.seed, r.scale) for r in rows.itertuples()}
    for scale in sorted(rows["scale"].unique()) if len(rows) else []:
        exp = steps.expected_settings(contest, scale, tier)
        if exp is None:
            out["not_checked"].append(scale)
            continue
        fs = steps.folds_and_seeds(cfg, scale)
        n = 0
        for s in exp:
            for f in fs["folds"]:
                for sd in fs["seeds"]:
                    n += 1
                    if _setting_key(s.candidate_name, s.params, f, sd, scale) not in have:
                        out["missing"].append({"scale": scale, "candidate": s.candidate_name, "setting": s.params, "fold": f, "seed": sd})
        out["scales"][scale] = {"expected_jobs": n}
    return out


def check_rows(contest: str, rows: pd.DataFrame) -> Dict[str, Any]:
    bad: List[Dict[str, Any]] = []
    for r in rows[rows["status"] == "ok"].itertuples(index=False):
        d = r._asdict()
        empty = [c for c in REQUIRED_COLUMNS if c not in d or d[c] is None or (isinstance(d[c], float) and d[c] != d[c] and c not in ("seconds", "peak_mb"))
                 or (c in JSON_COLUMNS and d[c] in ("", None))]
        pred = paths.get_prediction_path(contest, d["key"])
        if empty:
            bad.append({"key": d["key"], "problem": f"empty column(s): {', '.join(empty)}"})
        elif not pred.is_file():
            bad.append({"key": d["key"], "problem": "no predictions file"})
        else:
            cols = set(pd.read_parquet(pred).columns)
            lack = [c for c in PREDICTION_COLUMNS if c not in cols]
            if lack:
                bad.append({"key": d["key"], "problem": f"predictions lack {lack}"})
    return {"bad_rows": bad}


def _pairs_in(body: Any) -> List[Dict[str, Any]]:
    """(candidate, setting) pairs a winner file names: under 'winner' (or at top level) with a 'setting' and a 'candidate'."""
    out = []
    if isinstance(body, dict):
        w = body.get("winner", body)
        if isinstance(w, dict) and "setting" in w and ("candidate" in w or "setting" in body):
            out.append({"candidate": w.get("candidate") or (w["setting"] or {}).get("candidate"), "setting": w["setting"]})
    return out


def check_winners(contest: str, rows: pd.DataFrame) -> Dict[str, Any]:
    problems: List[Dict[str, Any]] = []
    base = paths.get_results_dir(contest)
    for f in sorted(base.glob("winner*.json")):
        scale = "full" if f.name == "winner.json" else f.stem.replace("winner_", "")
        body = json.loads(f.read_text(encoding="utf-8"))
        ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")] if len(rows) else rows
        if not len(ok):
            if body.get("status") != "not measured" and body.get("winner", True) is not None:
                problems.append({"file": f.name, "problem": f"no ok rows at scale {scale}"})
            continue
        if scale == "full" and body.get("not_for_freeze"):
            problems.append({"file": f.name, "problem": "full-scale winner marked not_for_freeze"})
        have = {(r.candidate, json.dumps(json.loads(r.params_json)["setting"], sort_keys=True, default=str)) for r in ok.itertuples()}
        for p in _pairs_in(body):
            s = p["setting"].get("params", p["setting"]) if isinstance(p["setting"], dict) and "params" in p["setting"] else p["setting"]
            if p["candidate"] and (p["candidate"], json.dumps(s, sort_keys=True, default=str)) not in have:
                problems.append({"file": f.name, "problem": f"winner {p['candidate']} is not among the stored {scale} rows"})
    return {"winner_problems": problems}


def check_counts() -> Dict[str, Any]:
    """Every data and case step wrote its counts CSV."""
    missing: List[str] = []
    cases = paths.get_cases_dir()
    for j in sorted(cases.glob("frame_R1*.json")) + sorted(cases.glob("frame_*.json")):
        if j.name in ("frame_hashes.json", "frame_comparison_R1.json"):
            continue
        tag = j.stem.replace("frame_", "")
        for stem in ("rows_per_week", "saturday_counts", "v6_sampling_counts", "purge_counts", "dropped_low_coverage"):
            if not (cases / f"frame_{stem}_{tag}.csv").is_file():
                missing.append(f"{cases.name}/frame_{stem}_{tag}.csv")
    for rel in ("data/_build/cleaning_log.csv", "data/_build/data_gate.json"):
        if not (paths.get_root() / rel).is_file():
            missing.append(rel)
    if not list((paths.get_build_log_dir() / "L0_counts").glob("*.csv")):
        missing.append("docs/build_log/L0_counts/*.csv")
    return {"counts_missing": sorted(set(missing))}


def run(only: Optional[List[str]] = None) -> Dict[str, Any]:
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    prog = progress.read()
    contests: Dict[str, Any] = {}
    ok = True
    for name in order:
        if only and name not in only:
            continue
        if not paths.get_results_dir(name).is_dir():
            continue
        rows = stored_rows(name)
        if rows.empty:
            continue
        tier = int(prog.get(name, {}).get("tier", 1))
        r = {"rows": int(len(rows)), "tier": tier, **check_jobs(name, rows, tier), **check_rows(name, rows), **check_winners(name, rows)}
        contests[name] = r
        ok = ok and not (r["missing"] or r["bad_rows"] or r["winner_problems"])
    counts = check_counts()
    ok = ok and not counts["counts_missing"]
    rec = {"ok": bool(ok), "contests": contests, **counts, "checked": sorted(contests)}
    p = paths.get_audit_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    tmp.replace(p)
    return rec


def render(rec: Dict[str, Any]) -> str:
    lines = [f"audit: {'OK' if rec['ok'] else 'FAILED'} ({len(rec['checked'])} contests checked) -> results/_audit.json"]
    for name, r in rec["contests"].items():
        flags = []
        if r["missing"]:
            flags.append(f"{len(r['missing'])} job(s) with no row")
        if r["bad_rows"]:
            flags.append(f"{len(r['bad_rows'])} incomplete ok row(s)")
        if r["winner_problems"]:
            flags.append(f"{len(r['winner_problems'])} winner problem(s)")
        lines.append(f"  {name:18s} rows {r['rows']:5d}  " + ("; ".join(flags) if flags else "complete") + (f"  (not checked: {', '.join(r['not_checked'])})" if r["not_checked"] else ""))
    if rec["counts_missing"]:
        lines.append("  counts CSV missing: " + ", ".join(rec["counts_missing"]))
    return "\n".join(lines)
