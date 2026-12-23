"""results/_progress.json: one entry per contest (state, mode, times, a short summary), written by the orchestrator and read by `make status`.

States: waiting, running, done, failed, skipped (not built yet or tier not asked for). Writes are atomic and merge into the existing file, so a restart keeps
what was recorded. The engine's own per-job status file (results/_status.json) is separate and shows the job in progress.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict

from ew.core import paths


def read() -> Dict[str, Any]:
    p = paths.get_progress_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def update(contest: str, **fields: Any) -> None:
    data = read()
    data.setdefault(contest, {}).update(fields)
    data[contest]["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    p = paths.get_progress_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    tmp.replace(p)
