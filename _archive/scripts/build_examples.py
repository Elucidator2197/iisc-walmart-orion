#!/usr/bin/env python3
"""Examples stage: build the v5 examples (configs/splits.yaml) and write them to data/examples/<week>.parquet.

  python3 scripts/build_examples.py [--out runs/<date>_examples]

Uses src/orion_ew/features/v5_dataset.build(include_test=True) with the label version the pipeline reads
(configs/labels.yaml LABEL_VERSION, env ORION_LABEL_VERSION): training rows W35-W39 (data and labels up to the cut-off),
locked-test rows W40-W41 (seen / unseen, known_problem flag) and fresh-PC test rows. The training rows are leak-checked
(splits.check_no_leak); stats go to --out/examples.json. Building test rows does not score them: the locked test is
opened once, by the locked-test stage (splits.open_locked_test).
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_examples"))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    frame, st = V5.build(include_test=True, log=print)
    SP.check_no_leak(frame[frame["role"] == "train"].drop(columns=[c for c in ("seen", "known_problem")
                                                                    if c in frame]), "build_examples")
    d = SP.outputs().get("examples", C.DATA / "examples")     # variant folder (v5.1: data/examples_v5.1)
    d.mkdir(parents=True, exist_ok=True)
    for w, part in frame.groupby("week"):
        part.reset_index(drop=True).to_parquet(d / f"{w}.parquet", index=False, compression="zstd")
    summary = {"label_version": ST.label_version(), "rows": int(len(frame)), "build": st,
               "per_week_role": frame.groupby(["week", "role"]).agg(rows=("host", "size"),
                                                                    device_health=("label_hw", "sum")).reset_index()
                                   .to_dict("records")}
    (out / "examples.json").write_text(json.dumps(summary, indent=1, default=str))
    print(f"{len(frame):,} examples -> {d}; label version {summary['label_version']}")


if __name__ == "__main__":
    main()
