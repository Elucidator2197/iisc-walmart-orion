"""Writing and checking what the freeze leaves behind: model files, their manifests, MANIFEST.sha256 and the freeze marker (PLAN 7.7).

models/<variant>/model.joblib       the fitted model (never overwritten: an existing file stops the freeze)
models/<variant>/manifest.json      sha256 of the model file and what it was fitted on (ew.serving.predict refuses a file whose hash differs)
models/freeze_record.json           the record of the freeze (written by ew.freeze.command)
models/MANIFEST.sha256              one line per file of the scale: "<sha256>  <path inside models/>" (written last, once)
data/cases/freeze.marker            written only after all of the above exists; its presence unlocks W40 to W43 (ew.cases.folds.assert_readable)
`verify` recomputes every hash of the manifest. Every write is atomic (temporary file, then rename); an existing file is never replaced.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List

from ew.core import hashing, paths

MANIFEST_NAME = "MANIFEST.sha256"
_CODE_FILES = ("src/ew/freeze/*.py", "src/ew/serving/frozen.py", "configs/freeze.yaml")


def code_hash() -> str:
    """One hash of the code and settings of the freeze: its package, the frozen-model classes and configs/freeze.yaml."""
    root = paths.get_root()
    files = sorted({p for pattern in _CODE_FILES for p in root.glob(pattern) if "__pycache__" not in p.parts})
    return hashing.sha256_str("\n".join(f"{p.relative_to(root).as_posix()}:{hashing.sha256_file(p)}" for p in files))


def atomic_write_new(target: Path, data: bytes) -> None:
    """Write a new file atomically; an existing file is never replaced."""
    if target.exists():
        raise FileExistsError(f"{target.name} exists in {target.parent.name}/: stored files are never overwritten")
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    with tmp.open("wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(str(tmp), str(target))


def save_model(variant: str, obj: Any, scale: str, compress: int) -> Path:
    """models/<variant>/model.joblib (atomic, never overwritten)."""
    import joblib
    target = paths.get_model_path(variant, scale)
    if target.exists():
        raise FileExistsError(f"the model file of {variant} exists: stored files are never overwritten")
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    joblib.dump(obj, tmp, compress=int(compress))
    os.replace(str(tmp), str(target))
    return target


def write_model_manifest(variant: str, scale: str, body: Dict[str, Any]) -> Path:
    """models/<variant>/manifest.json: sha256 and size of the model file, plus `body` (what it was fitted on)."""
    model = paths.get_model_path(variant, scale)
    full = {"variant": variant, "file": model.name, "sha256": hashing.sha256_file(model), "bytes": int(model.stat().st_size), **body}
    target = paths.get_model_manifest_path(variant, scale)
    atomic_write_new(target, json.dumps(full, indent=2, default=str).encode("utf-8"))
    return target


def files_of(scale: str) -> List[Path]:
    """The files the manifest lists: every file under the scale's models folder, except the manifest itself, temporary files and the folders of other scales."""
    base = paths.get_models_dir(scale)
    out = []
    for p in sorted(base.rglob("*")) if base.is_dir() else []:
        rel = p.relative_to(base)
        if p.is_file() and p.name != MANIFEST_NAME and not p.name.endswith(".tmp") and not rel.parts[0].startswith("_"):
            out.append(p)
    return out


def write_models_manifest(scale: str) -> Path:
    """models/MANIFEST.sha256 (written once, after every other file of the freeze)."""
    base = paths.get_models_dir(scale)
    lines = [f"{hashing.sha256_file(p)}  {p.relative_to(base).as_posix()}" for p in files_of(scale)]
    target = paths.get_models_manifest_path(scale)
    atomic_write_new(target, ("\n".join(lines) + "\n").encode("utf-8"))
    return target


def verify(scale: str) -> List[str]:
    """Problems found when the manifest is checked against the files: a missing manifest, a missing file, a hash that differs, or a file the manifest does not list."""
    m = paths.get_models_manifest_path(scale)
    if not m.is_file():
        return [f"{MANIFEST_NAME} does not exist"]
    base, problems, listed = paths.get_models_dir(scale), [], set()
    for line in m.read_text(encoding="utf-8").splitlines():
        digest, _, rel = line.partition("  ")
        listed.add(rel)
        p = base / rel
        if not p.is_file():
            problems.append(f"{rel} is listed but missing")
        elif hashing.sha256_file(p) != digest:
            problems.append(f"{rel} does not match its hash")
    problems += [f"{p.relative_to(base).as_posix()} is not listed" for p in files_of(scale) if p.relative_to(base).as_posix() not in listed]
    return problems


def write_marker(body: Dict[str, Any]) -> Path:
    """data/cases/freeze.marker, created exclusively: it exists only after the models and their manifest were written, and it is never replaced."""
    target = paths.get_freeze_marker()
    atomic_write_new(target, json.dumps(body, indent=2, default=str).encode("utf-8"))
    return target
