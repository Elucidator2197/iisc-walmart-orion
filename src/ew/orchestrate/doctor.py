"""`make doctor`: lists the failed and the missing runs. `make run` fills the gaps (a restart skips every stored key and runs the rest).

Failed: stored rows with status failed (the first line of the error). Missing: jobs the recipe expects at a scale (ew.orchestrate.audit.check_jobs) that have no
row. Also the contests recorded as failed in results/_progress.json. Exit code 1 if anything is listed.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from ew.core import config, paths
from ew.orchestrate import audit, progress


def collect(names: Optional[List[str]] = None) -> Dict[str, Any]:
    order = names or [e["contest"] for e in config.load_project_config()["run_order"]]
    prog = progress.read()
    failed, missing, contests_failed, stale = [], [], [], []
    for name in order:
        if prog.get(name, {}).get("state") == "failed":
            contests_failed.append(name)
        if not paths.get_results_dir(name).is_dir():
            continue
        rows = audit.stored_rows(name)
        if rows.empty:
            continue
        expected = audit.expected_keys(name, int(prog.get(name, {}).get("tier", 1)), rows)
        latest = {}
        for r in rows.sort_values("finished").itertuples():
            latest[audit._setting_key(r.candidate, json.loads(r.params_json)["setting"], r.fold, r.seed, r.scale)] = r.status
        for r in rows[rows["status"] == "failed"].itertuples():
            first = (r.reason_or_traceback or "").strip().splitlines()[-1:] or [""]
            key = audit._setting_key(r.candidate, json.loads(r.params_json)["setting"], r.fold, r.seed, r.scale)
            rec = {"contest": name, "candidate": r.candidate, "fold": r.fold, "scale": r.scale, "error": first[0][:200]}
            current = (expected is None or key in expected.get(r.scale, set())) and latest.get(key) == "failed"      # a newer row of the same job (after a code change) supersedes it
            (failed if current else stale).append(rec)
        if len(rows):
            m = audit.check_jobs(name, rows, int(prog.get(name, {}).get("tier", 1)))["missing"]
            missing += [{"contest": name, **x} for x in m]
    return {"failed": failed, "stale_failed": stale, "missing": missing, "contests_failed": contests_failed, "problems": bool(failed or missing or contests_failed)}


def render(rec: Dict[str, Any]) -> str:
    if not rec["problems"]:
        return "doctor: nothing failed, nothing missing" + (f" ({len(rec['stale_failed'])} stale failed row(s) from jobs no longer in the plan)" if rec.get("stale_failed") else "")
    lines = [f"doctor: {len(rec['failed'])} failed job(s), {len(rec['missing'])} missing job(s), {len(rec['contests_failed'])} failed contest(s)"]
    for f in rec["failed"][:40]:
        lines.append(f"  failed  {f['contest']} {f['candidate']} {f['scale']} {f['fold']}: {f['error']}")
    for m in rec["missing"][:40]:
        lines.append(f"  missing {m['contest']} {m['candidate']} {m['scale']} {m['fold']} seed {m['seed']}")
    if rec["contests_failed"]:
        lines.append("  failed contests: " + ", ".join(rec["contests_failed"]))
    if rec.get("stale_failed"):
        lines.append(f"  ({len(rec['stale_failed'])} failed row(s) are superseded by a newer row of the same job or belong to jobs no longer in the plan; they stay stored and are not listed)")
    lines.append("run `make run` to fill the gaps")
    return "\n".join(lines)
