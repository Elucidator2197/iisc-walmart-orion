"""Privacy scan (AG8; ported from _archive/scripts/privacy_scan.py and _archive/old_src/orion_ew/common/privacy.py): every shared text file under reports/ and docs/ is checked for
device names, serial numbers, ticket numbers, values of the personal columns of the stores, e-mail addresses, IP and MAC addresses, tokens, cloud project names, the login name and
absolute paths. It counts per kind and per file and never prints or saves a value.

The identifiers are read from the stores into memory only (the sources and columns are in configs/privacy.yaml), and only from weeks that may be read: the weekly files of the locked
weeks (ew.cases.folds.locked_weeks) are not opened before the freeze marker exists. Files under `never_share` (.secrets, configs/local.yaml, data, models, snapshots, the archive) are
never scanned or opened. Everything stays under the project root. Output: reports/privacy_scan.csv (sections identifiers, scanned, findings: section, name, count) and
reports/privacy_scan_files.csv (file, kind, count: only files with findings), both from ew.core.paths. Exit code of the command: 0 = nothing found, 1 = findings.
"""

from __future__ import annotations

import getpass
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import yaml

from ew.cases import folds as FO
from ew.core import config, paths
from ew.report import write as W

HOSTS, SERIALS, NUMBERS, PERSONAL = "hostnames", "serial numbers", "ticket numbers", "personal column values"
EMAILS, NETWORK, TOKENS, CLOUD, LOGIN, PATHS = "e-mail addresses", "IP / MAC addresses", "tokens", "cloud project / dataset names", "login name", "absolute paths"
KINDS = [HOSTS, SERIALS, NUMBERS, PERSONAL, EMAILS, NETWORK, TOKENS, CLOUD, LOGIN, PATHS]
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b", re.I)
# an IPv4 address, but not a version number: not right after "@" (name@1.2.3.4) or a "version / build / v" word
IPV4 = re.compile(r"(?<![@\w.])(?<!version )(?<!build )(?<!firmware )(?<!v)(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b(?!\.\d)(?!@)", re.I)
MAC = re.compile(r"\b[0-9A-F]{2}(?:[:-][0-9A-F]{2}){5}\b", re.I)
WORD = re.compile(r"[a-z0-9][a-z0-9._\\-]{3,}")
TOKEN_CHARS = re.compile(r"[a-z0-9@._\\-]+")


def settings() -> Dict[str, Any]:
    return config.load_section("privacy")


@dataclass
class Identifiers:
    """What must not appear in a shared file, as sets of lower-case strings, and what was loaded to build them (counts only)."""
    hosts: Set[str] = field(default_factory=set)
    serials: Set[str] = field(default_factory=set)
    numbers: Set[str] = field(default_factory=set)
    personal: Set[str] = field(default_factory=set)
    users: Set[str] = field(default_factory=set)
    cloud: Set[str] = field(default_factory=set)
    files_read: int = 0
    files_locked_not_read: int = 0


# ------------------------------------------------------------------------------------------------ identifiers
def _strings(values: Iterable[Any]) -> Set[str]:
    out: Set[str] = set()
    for v in values:
        if v is None:
            continue
        s = str(v).strip().lower()
        if s:
            out.add(s)
    return out


def _column_values(path: Path, column: str) -> Set[str]:
    """The distinct values of one column of one parquet file as lower-case strings (a list column is flattened)."""
    col = pq.read_table(path, columns=[column]).column(0)
    if pa.types.is_list(col.type) or pa.types.is_large_list(col.type):
        col = pc.list_flatten(col)
    return _strings(pc.unique(col).to_pylist())


def _personal(values: Set[str], idc: Dict[str, Any]) -> Set[str]:
    """Distinctive personal values only: long enough, not a text, and with a space, a digit, a dot, a backslash or an @ (a single ordinary word is not distinctive)."""
    lo, hi = int(idc["min_chars"]["personal"]), int(idc["max_personal_chars"])
    return {v for v in values if lo <= len(v) <= hi and (" " in v or "." in v or "\\" in v or "@" in v or any(ch.isdigit() for ch in v))}


def _identifier(values: Set[str], min_chars: int, idc: Dict[str, Any]) -> Set[str]:
    """The values that identify a device or a ticket: long enough, not listed as an ordinary word, and (no digit at all, even with underscores or hyphens) not a plain word."""
    ignore = {w.lower() for w in idc["ignore_words"]}
    need_digit = bool(idc["alphabetic_needs_digit"])
    return {v for v in values if len(v) >= min_chars and v not in ignore and not (need_digit and not any(ch.isdigit() for ch in v))}


def _login_names(extra: Sequence[str] = ()) -> Set[str]:
    """The login name of this machine and, when configs/local.yaml has it, LOCAL_USER_NAME (in memory only; at least three characters)."""
    names = set(extra)
    try:
        names.add(getpass.getuser())
    except Exception:
        pass
    local = paths.get_reports_dir().parent / "configs" / "local.yaml"             # the project root (a temporary root in tests has none)
    if local.is_file():
        try:
            data = yaml.safe_load(local.read_text(encoding="utf-8")) or {}
            names.add(str(data.get("LOCAL_USER_NAME", "")))
        except Exception:
            pass
    return {n.strip().lower() for n in names if len(n.strip()) >= 3}


def load_identifiers(cfg: Optional[Dict[str, Any]] = None, store: Optional[Path] = None, users: Sequence[str] = ()) -> Identifiers:
    """Read the identifiers from the stores (data/store/), without the weekly files of the locked weeks before the freeze."""
    cfg = cfg or settings()
    idc = cfg["identifiers"]
    store = store or paths.get_fleet_store().parent
    locked = set() if FO.frozen() else set(FO.locked_weeks())
    raw: Dict[str, Set[str]] = {HOSTS: set(), SERIALS: set(), NUMBERS: set(), PERSONAL: set()}
    ids = Identifiers(users=_login_names(users), cloud={c.lower() for c in cfg["identifiers"]["cloud_terms"] if c})
    kind_key = {HOSTS: "hosts", SERIALS: "serials", NUMBERS: "numbers", PERSONAL: "personal"}
    for src in cfg["sources"]:
        base = store / src["path"]
        files = sorted(base.glob("*.parquet")) if src.get("weekly") and base.is_dir() else ([base] if base.is_file() else [])
        for f in files:
            if src.get("weekly") and f.stem in locked:
                ids.files_locked_not_read += 1
                continue
            names = set(pq.read_schema(f).names)
            for kind, key in kind_key.items():
                for column in src.get(key, []):
                    if column in names:
                        raw[kind] |= _column_values(f, column)
            ids.files_read += 1
    hosts = set(raw[HOSTS]) | {h.split(".")[0] for h in raw[HOSTS] if "." in h}
    ids.hosts = _identifier(hosts, int(idc["min_chars"]["hosts"]), idc)
    ids.serials = _identifier(raw[SERIALS], int(idc["min_chars"]["serials"]), idc)
    ids.numbers = {v for v in raw[NUMBERS] if v}
    ids.personal = _personal(raw[PERSONAL], idc) - {w.lower() for w in idc["ignore_words"]} - {s.lower() for s in idc["safe_ips"]}
    return ids


# ------------------------------------------------------------------------------------------------ scanning
def scan_text(text: str, ids: Identifiers, cfg: Optional[Dict[str, Any]] = None) -> Dict[str, int]:
    """{kind: count} of identifiers and personal data in one text. Never returns a value."""
    idc = (cfg or settings())["identifiers"]
    low = text.lower()
    words = {w.strip(".-_") for w in WORD.findall(low)}
    grams: Set[str] = set()
    if ids.personal:
        toks = TOKEN_CHARS.findall(low)
        grams = set(toks)
        for n in (2, 3, 4):
            grams |= {" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)}
    safe = set(idc["safe_ips"])
    examples = {e.lower() for e in idc["ticket_examples"]}
    marks = tuple(idc["path_skip_marks"])
    paths_found = [m for m in re.findall(idc["path_pattern"], text) if not any(x in m for x in marks)]
    return {
        HOSTS: len(words & ids.hosts),
        SERIALS: len(words & ids.serials),
        NUMBERS: len({t.lower() for t in re.findall(idc["ticket_pattern"], text, re.I)} - examples) + len(words & ids.numbers),
        PERSONAL: len(grams & ids.personal),
        EMAILS: len(EMAIL.findall(text)),
        NETWORK: len([i for i in IPV4.findall(text) if i not in safe]) + len(MAC.findall(text)),
        TOKENS: sum(len(re.findall(p, text)) for p in idc["token_patterns"]),
        CLOUD: sum(1 for c in ids.cloud if c in low),
        LOGIN: sum(low.count(u) for u in ids.users),
        PATHS: len(paths_found),
    }


def _never_shared(path: Path, root: Path, never: Sequence[str]) -> bool:
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    return any(rel == n or rel.startswith(n.rstrip("/") + "/") for n in never)


def collect_files(targets: Sequence[Path], cfg: Optional[Dict[str, Any]] = None, root: Optional[Path] = None) -> Tuple[List[Path], List[Tuple[str, str]]]:
    """(files to scan, [(file, why it was skipped)]) for folders and files under the project root. A target outside the root or under `never_share` is refused."""
    scan = (cfg or settings())["scan"]
    root = (root or paths.get_reports_dir().parent).resolve()
    suffixes, limit = {s.lower() for s in scan["text_suffixes"]}, float(scan["max_file_mb"]) * 1024 * 1024
    files: List[Path] = []
    skipped: List[Tuple[str, str]] = []
    for t in targets:
        t = Path(t).resolve()
        try:
            rel = t.relative_to(root)
        except ValueError:
            raise ValueError("a path outside the project root is never read (rule 1)") from None
        if rel.parts and _never_shared(t, root, scan["never_share"]):
            raise ValueError(f"{rel.as_posix()} is under never_share in configs/privacy.yaml: it is never scanned")
        for p in sorted(x for x in t.rglob("*") if x.is_file()) if t.is_dir() else ([t] if t.is_file() else []):
            name = p.relative_to(root).as_posix()
            if _never_shared(p, root, scan["never_share"]):               # a folder that holds a never-share folder: that part is passed over, never opened
                skipped.append((name, "never_share"))
            elif p.suffix.lower() not in suffixes:
                skipped.append((name, "not a text file"))
            elif p.stat().st_size > limit:
                skipped.append((name, "larger than max_file_mb"))
            else:
                files.append(p)
    return files, skipped


@dataclass
class Result:
    """What one scan found: totals per kind, findings per file, the files skipped and what was loaded."""
    total: Dict[str, int]
    per_file: Dict[str, Dict[str, int]]
    scanned: Dict[str, int]
    skipped: List[Tuple[str, str]]
    loaded: Dict[str, int]

    @property
    def found(self) -> int:
        return int(sum(self.total.values()))


def scan_files(files: Sequence[Path], ids: Identifiers, cfg: Optional[Dict[str, Any]] = None, root: Optional[Path] = None) -> Tuple[Dict[str, Dict[str, int]], Dict[str, int]]:
    """({file: {kind: count}} for the files with any finding, total per kind)."""
    root = (root or paths.get_reports_dir().parent).resolve()
    per: Dict[str, Dict[str, int]] = {}
    total = {k: 0 for k in KINDS}
    for p in files:
        res = scan_text(p.read_text(encoding="utf-8", errors="replace"), ids, cfg)
        for k, v in res.items():
            total[k] += v
        if any(res.values()):
            per[p.resolve().relative_to(root).as_posix()] = {k: v for k, v in res.items() if v}
    return per, total


def run(targets: Optional[Sequence[Path]] = None, only_paths: bool = False, extra: Sequence[Path] = (), ids: Optional[Identifiers] = None,
        cfg: Optional[Dict[str, Any]] = None, write: bool = True) -> Result:
    """Scan the targets of configs/privacy.yaml (reports/ and docs/) and the extra paths; write reports/privacy_scan.csv and reports/privacy_scan_files.csv."""
    cfg = cfg or settings()
    root = paths.get_reports_dir().parent
    base = [] if only_paths else [root / t for t in (targets or cfg["scan"]["targets"])]
    todo = list(base) + [Path(p) for p in extra]
    files, skipped = collect_files(todo, cfg, root)
    ids = ids or load_identifiers(cfg)
    per, total = scan_files(files, ids, cfg, root)
    scanned = {"files scanned": len(files), **{f"files skipped: {why}": sum(1 for _, w in skipped if w == why) for why in sorted({w for _, w in skipped})}}
    loaded = {"hostnames loaded": len(ids.hosts), "serial numbers loaded": len(ids.serials), "ticket numbers loaded": len(ids.numbers),
              "personal values loaded": len(ids.personal), "login names": len(ids.users), "store files read": ids.files_read,
              "locked-week files not read": ids.files_locked_not_read}
    res = Result(total, per, scanned, skipped, loaded)
    if write:
        write_outputs(res, cfg)
    return res


def write_outputs(res: Result, cfg: Optional[Dict[str, Any]] = None) -> None:
    """reports/privacy_scan.csv (section, name, count) and reports/privacy_scan_files.csv (file, kind, count); counts only."""
    cfg = cfg or settings()
    rows = {"identifiers": list(res.loaded.items()), "scanned": list(res.scanned.items()), "findings": list(res.total.items()) + [("total findings", res.found)]}
    summary = pd.DataFrame([(sec, name, int(n)) for sec in cfg["output"]["summary_sections"] for name, n in rows[sec]], columns=["section", "name", "count"], dtype=str)
    files = pd.DataFrame([(f, k, int(n)) for f, kinds in res.per_file.items() for k, n in kinds.items()], columns=["file", "kind", "count"], dtype=str)
    W.write_if_changed(paths.get_privacy_scan_path(), W.csv_bytes(summary))
    W.write_if_changed(paths.get_privacy_scan_files_path(), W.csv_bytes(files))


def render(res: Result) -> List[str]:
    """The console text: counts per kind and per file (never a value)."""
    lines = [f"privacy scan: {res.scanned.get('files scanned', 0)} files scanned; identifiers loaded: " + ", ".join(f"{k} {v}" for k, v in res.loaded.items())]
    lines += [f"  {k}: {v}" for k, v in res.total.items() if v]
    lines += [f"  file {f}: " + ", ".join(f"{k} {n}" for k, n in kinds.items()) for f, kinds in res.per_file.items()]
    lines.append(f"total findings: {res.found}")
    return lines


def main(extra: Sequence[str] = (), only_paths: bool = False) -> int:
    """`python -m ew privacy-scan [--path P ...] [--only-paths]`: scan, write the two CSV files, print the counts; exit code 1 when anything was found."""
    from ew.core.privacy import scrub_text
    from ew.orchestrate import guard
    guard.require_temp_root("privacy-scan")                          # a test never writes reports/privacy_scan.csv of the real folder
    res = run(only_paths=only_paths, extra=[Path(p) for p in extra])
    print(scrub_text("\n".join(render(res))))
    return 1 if res.found else 0
