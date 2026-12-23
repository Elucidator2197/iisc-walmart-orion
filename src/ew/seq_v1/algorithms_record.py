"""Adds the seq_v1 parts to docs/build_log/ALGORITHMS.csv and ALGORITHMS.md. The earlier rows are kept."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pandas as pd

from ew.core import paths
from ew.seq_v1 import settings as S
from ew.seq_v1 import train as TR

MARK = "<!-- seq_v1 -->"


def record(arch: str) -> Dict[str, Any]:
    return json.loads((TR.sdir() / f"{arch}_record.json").read_text())


def rows() -> List[Dict[str, Any]]:
    import numpy as np
    import torch
    out: List[Dict[str, Any]] = []
    for arch, algo, ex in (("GRU", "gru_seq", "seq_v1_S1_GRU"), ("TCN", "tcn_seq", "seq_v1_S1_TCN")):
        r = record(arch)
        base = {"library": "torch", "library_version": torch.__version__, "seed": "0, 1, 2 (scores averaged)", "experiment_example": ex}
        p = r["params"]
        items = [(k, p[k]) for k in p if k not in ("seed", "threads")]
        items += [("threads", "1 per fit (6 fits in parallel processes)"), ("epochs of every final fit", f"{r['epochs']} (median of the best epochs {[v['best_epoch'] for v in r['stage_a'].values()]} of the early-stopping fits on W22-W29, inner validation W30-W31)"),
                  ("inputs", "43 days x 71 channels (66 count channels on log(1+count), scaled by training-week mean and standard deviation, + 5 'day present' 0/1 channels)"),
                  ("outputs", "8 (one per issue), one network; scores averaged over 3 seeds"), ("out-of-fold scores", "frame's 5 folds by week (two weeks each), same epochs")]
        for k, v in items:
            out.append({"part": "classifier (seq_v1)", "algorithm": algo, **base, "parameter": k, "value": json.dumps(v), "source": "configs/algorithms.yaml + seq_v1 brief"})
    base = {"library": "xgboost + numpy", "library_version": "as the classifier row", "seed": 0, "experiment_example": "seq_v1_S0"}
    for part, algo, k, v in (("S0 inputs (seq_v1)", "summaries", "inputs", "269: per count channel the mean, the maximum, the mean of the last 7 days and the number of days with a count over zero (log(1+count)); the share of present days of each of the 5 tables"),
                             ("S2 inputs (seq_v1)", "stack", "inputs", "the 924 inputs of direct A4 + 8: the sequence network's out-of-fold training scores (training rows) and full-fit validation scores (validation rows)"),
                             ("calibration (seq_v1)", "isotonic", "fit", "per issue on the out-of-fold training scores of W28-W31, frame weights, as the direct and mixed arms")):
        out.append({"part": part, "algorithm": algo, **base, "parameter": k, "value": json.dumps(v), "source": "seq_v1 brief"})
    return out


def write() -> None:
    d = paths.get_build_log_dir()
    old = pd.read_csv(d / "ALGORITHMS.csv", keep_default_na=False)
    old = old[~old["part"].astype(str).str.contains("seq_v1")]
    pd.concat([old, pd.DataFrame(rows())], ignore_index=True).to_csv(d / "ALGORITHMS.csv", index=False)
    g, t = record("GRU")["params"], record("TCN")["params"]
    md = (d / "ALGORITHMS.md").read_text(encoding="utf-8")
    if MARK in md:
        md = md[:md.index(MARK)].rstrip() + "\n"
    md += f"""
{MARK}
## Added by seq_v1 (30 Oct 2026): event-sequence models

| part | algorithm | setting |
|---|---|---|
| sequence classifier | `gru_seq` (`src/ew/algos/classifier/seq_nets.py`, PyTorch, CPU) | 1 GRU layer, hidden {g['hidden']}, dropout {g['dropout']} on the last hidden state, linear layer to 8 outputs; Adam lr {g['lr']}, batch {g['batch_size']}, at most {g['max_epochs']} epochs, early stopping (patience {g['patience']}) on W30-W31; weighted binary cross-entropy with the frame weights; 3 seeds averaged |
| sequence classifier | `tcn_seq` (same file) | 3 dilated 1-D convolutions (kernel {t['kernel']}, dilations {t['dilations']}, {t['channels']} channels, ReLU), global max pool over the days, linear layer to 8 outputs; same training |
| sequence inputs | 43 days x 71 channels | log(1+count) scaled by training-week statistics; missing days 0 + a 'day present' channel per table |
| S0 | XGBoost (step-16 setting) on 269 summaries of the same channels | |
| S2 | XGBoost (step-16 setting) on the 924 inputs of A4 + 8 sequence scores | |
"""
    (d / "ALGORITHMS.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write()
