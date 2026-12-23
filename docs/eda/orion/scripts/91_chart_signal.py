"""Step 91: signal bars per issue (top 5 columns by |Cohen's d|, readings only) from 9_top5_per_issue.csv.
Run: .venv/bin/python3 docs/eda/orion/scripts/91_chart_signal.py"""
import sys
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

T = pd.read_csv(OUT + "9_top5_per_issue.csv")
T = T[T["set"].str.startswith("readings")]
issues = sorted(T["issue"].unique())
fig, axs = plt.subplots(4, 2, figsize=(13, 12))
for ax, i in zip(axs.ravel(), issues):
    g = T[T["issue"] == i].sort_values("abs_d")
    lab = [f"{c} ({s})" for c, s in zip(g["column"], g["summary"])]
    ax.barh(lab, g["cohens_d"], color=["#c44e52" if v < 0 else "#4c78a8" for v in g["cohens_d"]])
    ax.axvline(0.2, color="#888", lw=.7, ls=":"); ax.axvline(-0.2, color="#888", lw=.7, ls=":")
    ax.set_title(i, fontsize=9); ax.tick_params(axis="y", labelsize=7); ax.tick_params(axis="x", labelsize=7); ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Cohen's d (issue PCs minus healthy PCs)", fontsize=7)
fig.suptitle("Top 5 columns per issue by |d| (readings only; dotted lines = +-0.2). Not a model, nothing tuned.", fontsize=10)
fig.tight_layout(); fig.savefig(OUT + "charts/signal_top5_per_issue.png", dpi=130); plt.close(fig)
log("91_chart_signal done")
