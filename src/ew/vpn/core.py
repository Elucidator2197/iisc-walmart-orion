"""Shared helpers of the VPN session pulls (job A tickets, B checks, C and D Orion back-fill).

Copied from the code of the 22-25 Oct pulls (_archive/scripts/pull/common.py: GzWriter, sha256 checks, state and manifest writers, disk guard; snow_pull.py: request with
back-off; bq.py: dry run, byte guard, job re-attach) with these changes only: the output folders, state files and manifests belong to one job (one folder each, so a failing job
never touches another); the disk floor and the spare disk come from configs/vpn_pull.yaml; the ServiceNow and BigQuery settings are read from configs/servicenow.yaml and
configs/bigquery.yaml, or from their copies in _archive/configs_old/. Nothing here connects to anything at import time; the credentials are loaded by the functions that
need them, by name (ServiceNow: $ORION_SNOW_HEADERS or the git-ignored secret file named in servicenow.yaml; BigQuery: Google application default credentials).
"""

from __future__ import annotations

import contextlib
import csv
import gzip
import hashlib
import json
import os
import shutil
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import yaml

ROOT = Path(__file__).resolve().parents[3]
CHUNK = 1 << 22
_lock = threading.RLock()


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def settings() -> Dict[str, Any]:
    """The `vpn1` block of configs/vpn_pull.yaml; with ORION_VPN_SESSION=session2 the `session2` block of it is merged over (log folder, status file, BigQuery caps)."""
    with (ROOT / "configs" / "vpn_pull.yaml").open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)["vpn1"]
    name = os.environ.get("ORION_VPN_SESSION")
    return _merge(cfg, cfg[name]) if name and isinstance(cfg.get(name), dict) else cfg


@contextlib.contextmanager
def session_env(name: str):
    """Set ORION_VPN_SESSION to `name` for the block and put the variable back (set to its old value, or removed) on exit, also after an error."""
    old = os.environ.get("ORION_VPN_SESSION")
    os.environ["ORION_VPN_SESSION"] = name
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("ORION_VPN_SESSION", None)
        else:
            os.environ["ORION_VPN_SESSION"] = old


def _external_config(name: str) -> Dict[str, Any]:
    for p in (ROOT / "configs" / f"{name}.yaml", ROOT / "_archive" / "configs_old" / f"{name}.yaml"):
        if p.is_file():
            with p.open(encoding="utf-8") as f:
                return yaml.safe_load(f)
    raise FileNotFoundError(f"configs/{name}.yaml (or its copy in _archive/configs_old/) is needed for the real pull")


def servicenow_cfg() -> Dict[str, Any]:
    return _external_config("servicenow")


def bigquery_cfg() -> Dict[str, Any]:
    return _external_config("bigquery")


def snow_headers() -> Dict[str, str]:
    """ServiceNow request headers: $ORION_SNOW_HEADERS (JSON), else the git-ignored secret file named in servicenow.yaml. Never logged."""
    sn = servicenow_cfg()
    raw = os.environ.get(sn["HEADERS_ENV"])
    if not raw:
        with open(ROOT / sn["HEADERS_SECRET_FILE"], encoding="utf-8") as f:
            raw = f.read()
    return json.loads(raw)


def scrub_error(msg: str) -> str:
    """An error text without the BigQuery project and dataset names, the job id and the credentials path: the error texts of the Google client name the project and are kept in the status file."""
    out = str(msg)
    try:
        bq = bigquery_cfg()
        for k in ("QUERY_PROJECT", "SOURCE_DATASET"):
            for part in str(bq.get(k, "")).replace("`", ".").split("."):
                if len(part) > 3:
                    out = out.replace(part, "<project>" if k == "QUERY_PROJECT" else "<dataset>")
    except Exception:      # noqa: BLE001  the config is not needed to scrub the rest
        pass
    import re
    out = re.sub(r"Job ID: \S+", "Job ID: <id>", out)
    return out


def scrub_obj(x: Any) -> Any:
    """scrub_error on every string of a record (dict keys and values, list items), the other values unchanged. 10e: the text is scrubbed value by value, never the JSON text, because the
    'Job ID: <anything>' rule reads to the next space and ate the closing quote of the string in the JSON."""
    if isinstance(x, str):
        return scrub_error(x)
    if isinstance(x, dict):
        return {scrub_obj(k) if isinstance(k, str) else k: scrub_obj(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [scrub_obj(v) for v in x]
    return x


def manifest_totals(path: Path) -> Dict[str, Any]:
    """Files, rows and GB of a manifest, counting each file once: when the same file has several rows (a partial day pulled again, the old copy moved to _superseded/), only the LAST row
    counts. 10e: the session summary counted the superseded partial-day ticket file as a second file and its rows as well."""
    if not Path(path).exists():
        return {"files": 0, "rows": 0, "gb": 0.0}
    last: Dict[str, Dict[str, str]] = {}
    with open(path, encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f)):
            last[r.get("file") or f"row{i}"] = r
    return {"files": len(last), "rows": sum(int(float(r.get("rows") or 0)) for r in last.values()),
            "gb": round(sum(int(float(r.get("size_bytes") or 0)) for r in last.values()) / 1e9, 3)}


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def days_between(a: str, b: str) -> List[date]:
    """Inclusive list of dates a..b (ISO strings)."""
    x, y = date.fromisoformat(a), date.fromisoformat(b)
    return [x + timedelta(days=i) for i in range((y - x).days + 1)]


def iso_week(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def free_gb(path: Optional[Path] = None) -> float:
    return shutil.disk_usage(str(path or ROOT)).free / 1e9


class Job:
    """One resumable job: its own folder, state file, manifest and log. A failing job writes its error to the status file and the next job still runs."""

    def __init__(self, name: str, out_dir: Path, manifest_fields: List[str], run_tag: Optional[str] = None):
        self.name, self.out = name, Path(out_dir)
        self.cfg = settings()
        self.state_path = self.out / f"_state_{name}.json"
        self.manifest = self.out / f"MANIFEST_{name}.csv"
        self.fields = manifest_fields
        self.run_tag = run_tag or time.strftime("%Y%m%d_%H%M%S")
        self.log_path = ROOT / self.cfg["log_dir"] / f"{name}_{self.run_tag}.log"

    # ------------------------------------------------------------------ log
    def log(self, msg: str) -> None:
        line = f"[{now()}] [{self.name}] {msg}"
        print(line, flush=True)
        with _lock:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")

    # ------------------------------------------------------------------ disk
    def check_disk(self, extra_gb: float = 0.0) -> float:
        floor = float(self.cfg["disk_floor_gb"])
        f = free_gb()
        if f - extra_gb < floor:
            raise SystemExit(f"STOP: {f:.1f} GB free (need {floor} GB + {extra_gb:.1f} GB); nothing more is written")
        return f

    # ------------------------------------------------------------------ state
    def load_state(self) -> Dict[str, Any]:
        with _lock:
            return json.loads(self.state_path.read_text()) if self.state_path.exists() else {}

    def update_state(self, path: str, value: Any) -> None:
        """state['a']['b'] = value for path 'a/b'; written atomically after every change."""
        with _lock:
            s = self.load_state()
            d = s
            keys = path.split("/")
            for k in keys[:-1]:
                d = d.setdefault(k, {})
            d[keys[-1]] = value
            self.out.mkdir(parents=True, exist_ok=True)
            tmp = self.state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(s, indent=1, default=str))
            os.replace(tmp, self.state_path)

    # ------------------------------------------------------------------ manifest
    def manifest_add(self, row: Dict[str, Any]) -> None:
        with _lock:
            self.out.mkdir(parents=True, exist_ok=True)
            new = not self.manifest.exists()
            with open(self.manifest, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, self.fields)
                if new:
                    w.writeheader()
                w.writerow({k: row.get(k, "") for k in self.fields})


def set_status(name: str, record: Dict[str, Any]) -> None:
    """logs/vpn1/status.json: one entry per job, written atomically."""
    cfg = settings()
    p = ROOT / cfg["status_file"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with _lock:
        s = json.loads(p.read_text()) if p.exists() else {}
        s[name] = scrub_obj(json.loads(json.dumps({**record, "updated": now()}, default=str)))
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(s, indent=1, default=str))
        os.replace(tmp, p)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def sha256_gunzip(p: Path) -> str:
    h = hashlib.sha256()
    with gzip.open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


class GzWriter:
    """Streams JSON lines into <final>.partial (gzip) while hashing the plain bytes; close() decompresses the file, compares the hash with the plain stream's, then renames it
    (the same check as the Prompt-3 procedure of the October pulls). Refuses to overwrite a finished file."""

    def __init__(self, final: Path):
        self.final = Path(final)
        self.part = self.final.with_name(self.final.name + ".partial")
        self.final.parent.mkdir(parents=True, exist_ok=True)
        if self.final.exists():
            raise SystemExit(f"{self.final} exists - refusing to overwrite")
        self.f = gzip.open(self.part, "wb", compresslevel=6)
        self.h = hashlib.sha256()
        self.rows = 0

    def write(self, line: str) -> None:
        b = line.encode("utf-8")
        self.f.write(b)
        self.h.update(b)
        self.rows += 1

    def abort(self) -> None:
        try:
            self.f.close()
        finally:
            if self.part.exists():
                self.part.unlink()

    def close(self) -> Dict[str, Any]:
        self.f.close()
        plain = self.h.hexdigest()
        if sha256_gunzip(self.part) != plain:
            self.part.unlink()
            raise SystemExit(f"CHECKSUM MISMATCH for {self.final}; file discarded")
        os.replace(self.part, self.final)
        return {"rows": self.rows, "size_bytes": self.final.stat().st_size, "sha256_gz": sha256_file(self.final), "sha256_plain_before_gzip": plain,
                "verified": "gunzip sha256 == plain sha256"}


def write_json_lines_gz(final: Path, rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Convenience for small files (tests, assembled week files)."""
    w = GzWriter(final)
    try:
        for r in rows:
            w.write(json.dumps(r, default=str) + "\n")
    except BaseException:
        w.abort()
        raise
    return w.close()
