#!/usr/bin/env python3
"""B7 - Copy the code, docs and run guide to a clean folder that can be shared (nothing is deleted or moved).

Copied: src/ (the package), research/, app/ (dashboard), configs/, scripts/, docs (without docs/old), README,
requirements, run scripts, .gitignore. Never copied: the top-level data/, artifacts/, outputs/, demo/, logs/, models/,
runs/, reports/, archive/, notebooks/, .secrets/, caches, any data file (.parquet, .jsonl, .joblib,
.pkl, .npy, .csv, .gz) and any file over 2 MB. After copying, every text file is scanned for things that must not be
shared (salt file, private keys, tokens, hostnames of the form seen in the data) and the scan result is written to
EXPORT_CHECK.md in the export.
Usage: python3 scripts/export_clean_repo.py [--dest ../orion_clean_export]
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import privacy as P  # noqa: E402   configs/privacy.yaml: never-share list + the privacy scan
INCLUDE = ["src", "research", "app", "configs", "scripts", "docs", "README.md", "requirements.txt", "run_pipeline.py",
           "run_tuning.py", ".gitignore", "THESIS_STATUS.md", "THESIS_BUILD_GAPS.md"]
SKIP_DIRS = {"__pycache__", "old"}   # anywhere in the path
SKIP_TOP = {".secrets", "data", "artifacts", "outputs", "demo", "logs", ".venv", "models", "runs", "reports", "archive",
            "notebooks"}   # top-level folders only (src/orion_ew/data/ is code)
SKIP_EXT = {".parquet", ".jsonl", ".joblib", ".pkl", ".npy", ".csv", ".gz", ".log", ".pyc", ".sqlite"}
MAX_BYTES = 2_000_000
PATTERNS = {"private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
            "token-like secret": re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
            "GCP service account": re.compile(r"\"type\":\s*\"service_account\""),
            "e-mail address": re.compile(r"\b[\w.+-]+@(?!example\.)[\w-]+\.[\w.]+\b")}


def files():
    for item in INCLUDE:
        p = ROOT / item
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in p.rglob("*"):
                rel = f.relative_to(ROOT).parts
                if f.is_file() and not (set(rel[:-1]) & SKIP_DIRS) and rel[0] not in SKIP_TOP \
                        and not P.never_share("/".join(rel)) \
                        and f.suffix not in SKIP_EXT \
                        and f.stat().st_size <= MAX_BYTES:
                    yield f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=str(ROOT.parent / "orion_clean_export"))
    args = ap.parse_args()
    dest = Path(args.dest).resolve()
    if dest == ROOT or ROOT in dest.parents:
        raise SystemExit("choose a destination outside the repository")
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty; choose a new folder (nothing is overwritten or deleted)")
    copied, hits = [], []
    for f in files():
        out = dest / f.relative_to(ROOT)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)
        copied.append(f.relative_to(ROOT))
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name, rx in PATTERNS.items():
            for m in rx.finditer(text):
                hits.append((str(f.relative_to(ROOT)), name, text.count("\n", 0, m.start()) + 1))
    size = sum((dest / c).stat().st_size for c in copied)
    per, total = P.scan_files([dest / c for c in copied], dest)    # identifiers + personal-column values
    lines = ["# Export check", "", f"{len(copied)} files copied ({size / 1e6:.1f} MB) from the repository.", "",
             "Not copied: data/, artifacts/, outputs/, demo/, logs/, .secrets/, docs/old/, data files "
             f"({', '.join(sorted(SKIP_EXT))}) and files over {MAX_BYTES // 1_000_000} MB.", "",
             f"## Scan for secrets and personal data: {len(hits)} finding(s)", ""]
    lines += [f"- `{f}` line {ln}: {name} (check by hand)" for f, name, ln in hits] or ["- none"]
    lines += ["", f"## Privacy scan (scripts/privacy_scan.py rules): {sum(total.values())} finding(s)", "",
              *[f"- {k}: {v}" for k, v in total.items()], "",
              *[f"- `{f}`: {r}" for f, r in per.items()]]
    (dest / "EXPORT_CHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"exported {len(copied)} files ({size / 1e6:.1f} MB) to {dest}; scan findings: {len(hits)} "
          "(see EXPORT_CHECK.md)")


if __name__ == "__main__":
    main()
