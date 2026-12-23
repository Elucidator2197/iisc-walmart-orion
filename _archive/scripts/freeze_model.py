#!/usr/bin/env python3
"""M0 - freeze the production model before new data lands, so later weeks can be scored without retraining (M5).

Copies the model and everything it needs to artifacts/frozen/<cut-off>/ and writes outputs/thesis/FROZEN_MODEL.md
(hashes, configuration, training cut-off, data snapshot). Refuses to overwrite an existing freeze, and refuses to
replace FROZEN_MODEL.md unless --force.
Run: python3 scripts/freeze_model.py [--force]
"""

import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from orion_ew.common import config as C  # noqa: E402

FILES = [C.MODEL, C.MODEL_CARD, C.TUNED, C.TEXT_MODEL, C.POPULATION, C.FUSION, C.MEMORY, C.PATTERNS, C.KG_CASES]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    doc = C.THESIS_OUT / "FROZEN_MODEL.md"
    force = "--force" in sys.argv[1:]
    if doc.exists() and not force:
        sys.exit(f"{doc.relative_to(C.ROOT)} exists: it describes the frozen model used as the clean future test. "
                 "Use --force to freeze a new one (the old document is kept as FROZEN_MODEL.bak-<time>.md)")
    tel = pd.read_parquet(C.TELEMETRY, columns=["host", "date"])
    cutoff = tel["date"].max().date()
    out = C.ARTIFACTS / "frozen" / str(cutoff)
    if out.exists():
        sys.exit(f"{out} already exists - a model for this cut-off is frozen; delete it by hand to refreeze")
    if doc.exists():
        doc.rename(doc.with_name(f"FROZEN_MODEL.bak-{datetime.now():%Y%m%d-%H%M%S}.md"))
    out.mkdir(parents=True)
    rows = []
    for f in FILES:
        if f.exists():
            shutil.copy2(f, out / f.name)
            rows.append((f.name, f.stat().st_size, sha256(f)))
    card = json.loads(C.MODEL_CARD.read_text())
    train = pd.read_parquet(C.TRAINING_SET, columns=["week", "label_hw", "source"])
    inc = pd.read_parquet(C.INCIDENTS, columns=["opened_at"])
    hw = card["targets"]["hw"]
    lines = [
        "# Frozen model", "",
        f"*Frozen {datetime.now().isoformat(timespec='seconds')} by `scripts/freeze_model.py`. Copies in "
        f"`artifacts/frozen/{cutoff}/`. Score new weeks with this copy only (M5); never retrain it.*", "",
        "## Training cut-off", "",
        f"- Telemetry: {tel['date'].min().date()} .. **{cutoff}** ({len(tel):,} device-days, "
        f"{tel['host'].nunique():,} devices).",
        f"- Tickets known: {inc['opened_at'].min().date()} .. {inc['opened_at'].max().date()}; training positives "
        f"are capped at the last telemetry day ({cutoff}).",
        f"- Training rows per week: " + ", ".join(f"{w} {n:,} ({p} device-health)" for w, n, p in
                                                   train.groupby("week").agg(n=("week", "size"),
                                                                             p=("label_hw", "sum")).itertuples()),
        "", "## Configuration", "",
        f"- Algorithm: {card['algorithm']}, parameters {card['params']}.",
        f"- Window: {card['window']}; profile features: {C.PROFILE}; calibration: {C.CALIBRATION}.",
        f"- Locked-week result at freeze: ROC-AUC {hw['auc']:.4f}, PR-AUC {hw['avg_precision']:.4f} "
        f"({hw['test_week']}).", "",
        "## Files (SHA-256)", "", "| file | bytes | sha256 |", "|---|---:|---|",
        *[f"| {n} | {s:,} | `{h}` |" for n, s, h in rows], ""]
    (C.THESIS_OUT / "FROZEN_MODEL.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"frozen {len(rows)} files -> {out.relative_to(C.ROOT)}; wrote outputs/thesis/FROZEN_MODEL.md")


if __name__ == "__main__":
    main()
