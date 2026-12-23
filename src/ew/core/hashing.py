"""Hashing utilities for Orion Early Warning.

Provides deterministic SHA-256 digests for files, code trees, data frames, and jobs.
Used by the runner, result store, and cache invalidation.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

_ROOT = Path(__file__).resolve().parents[3]


def sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of the given bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_str(text: str) -> str:
    """Return the SHA-256 hex digest of the given string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Union[Path, str]) -> str:
    """Return the SHA-256 hex digest of a file on disk."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"File not found for hashing: {p}")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    """Serialize an object into a sorted, deterministic JSON string."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def frame_hash(spec_or_data: Any) -> str:
    """Compute a deterministic hash for a frame specification or DataFrame."""
    if hasattr(spec_or_data, "to_parquet"):
        # For pandas / pyarrow tables, hash representation or bytes
        import io
        buf = io.BytesIO()
        spec_or_data.to_parquet(buf, index=True)
        return sha256_bytes(buf.getvalue())
    if isinstance(spec_or_data, (dict, list)):
        return sha256_str(canonical_json(spec_or_data))
    if isinstance(spec_or_data, (Path, str)):
        p = Path(spec_or_data)
        if p.is_file():
            return sha256_file(p)
        return sha256_str(str(spec_or_data))
    return sha256_str(repr(spec_or_data))


def data_hash(spec_or_path: Any) -> str:
    """Compute a deterministic hash for raw/store data source."""
    return frame_hash(spec_or_path)


def code_hash(candidate_file: Union[Path, str], contest_yaml_path: Union[Path, str]) -> str:
    """Compute the combined code hash for a candidate.

    Includes:
    1. The candidate's own source file.
    2. Every file in `src/ew/core/` (*.py).
    3. Every file in `src/ew/contest/` (*.py).
    4. The contest's YAML specification file.
    """
    cand_path = Path(candidate_file).resolve()
    yaml_path = Path(contest_yaml_path).resolve()

    files_to_hash: List[Path] = []
    if cand_path.is_file():
        files_to_hash.append(cand_path)
    if yaml_path.is_file():
        files_to_hash.append(yaml_path)

    core_dir = _ROOT / "src" / "ew" / "core"
    contest_dir = _ROOT / "src" / "ew" / "contest"

    if core_dir.is_dir():
        for p in core_dir.glob("*.py"):
            if "__pycache__" not in p.parts:
                files_to_hash.append(p.resolve())

    if contest_dir.is_dir():
        for p in contest_dir.glob("*.py"):
            if "__pycache__" not in p.parts:
                files_to_hash.append(p.resolve())

    # Sort files deterministically by relative path to project root
    def _rel(p: Path) -> str:
        try:
            return str(p.relative_to(_ROOT))
        except ValueError:
            return str(p)

    unique_files = sorted(set(files_to_hash), key=_rel)

    h = hashlib.sha256()
    for f in unique_files:
        h.update(_rel(f).encode("utf-8"))
        h.update(b"\x00")
        with f.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        h.update(b"\x00")
    return h.hexdigest()


def _without_tiers(obj: Any) -> Any:
    """The same structure with every `tier` flag removed (a Tier says when a job runs, never what it computes)."""
    if isinstance(obj, dict):
        return {k: _without_tiers(v) for k, v in obj.items() if k != "tier"}
    if isinstance(obj, (list, tuple)):
        return [_without_tiers(v) for v in obj]
    return obj


def config_hash(project_cfg: Dict[str, Any], contest_cfg: Dict[str, Any]) -> str:
    """Hash of the settings that decide what a stored row holds (AG8 decision 2b).

    The project settings without the keys named in `config_hash_ignore` of project.yaml (run order, budgets, selection rules: they decide when jobs run and how rows
    are chosen, not what a row holds) and the contest settings without their Tier flags (`make plan` moves settings between Tiers; the job stays the same job).
    """
    ignore = set(project_cfg.get("config_hash_ignore") or ())
    project = {k: v for k, v in project_cfg.items() if k not in ignore and k != "config_hash_ignore"}
    return sha256_str(canonical_json({"project": project, "contest": _without_tiers(contest_cfg)}))


def job_key(
    contest: str,
    candidate: str,
    params: Dict[str, Any],
    fold: str,
    seed: int,
    scale: str,
    frame_hash: str,
    code_hash: str,
    variant: Optional[Dict[str, Any]] = None,
    config_hash: str = "",
) -> str:
    """Compute a unique deterministic key for one job execution. The code, config and frame hash are part of the key: a job run with other code, other settings
    or another frame is another job, so a stored row of the old one is never taken for the new one (it is stale; see ew.contest.current)."""
    payload = {
        "contest": str(contest),
        "candidate": str(candidate),
        "params": params,
        "variant": variant or {},
        "fold": str(fold),
        "seed": int(seed),
        "scale": str(scale).lower(),
        "frame_hash": str(frame_hash),
        "code_hash": str(code_hash),
        "config_hash": str(config_hash),
    }
    return sha256_str(canonical_json(payload))

