"""Figures built from saved results only (skeleton; AG8 finishes it).

Reads results/<contest>/rows.parquet through ew.evaluation.tables; writes PNG files into a folder given by the caller.
"""

from __future__ import annotations

from pathlib import Path

from ew.evaluation import tables


def fold_scores_figure(contest: str, out_dir: Path, metric: str = "roc_auc", top: int = 10) -> Path:
    """Bar chart of the mean metric of the best `top` settings of a contest."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = tables.metric_by_setting(contest, metric).head(top)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4))
    if len(t):
        ax.barh([f"{c} {s}"[:60] for c, s in zip(t["candidate"], t["setting"])][::-1], t["mean"][::-1])
    ax.set_xlabel(metric)
    fig.tight_layout()
    p = out_dir / f"{contest}_{metric}.png"
    fig.savefig(p, dpi=110)
    plt.close(fig)
    return p
