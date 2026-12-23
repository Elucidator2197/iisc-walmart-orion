"""Step 0 / D: coverage chart. One row per current-data source, one column per ISO week.

Colour = rows in that week relative to the source's own busiest week (one blue ramp, light -> dark).
Weeks with no rows inside a source's own first..last range are drawn grey-hatched; outside that range they stay blank.
Reads WEEKLY_OVERVIEW.csv (written by d1_weekly.py). Writes WEEKLY_COVERAGE.png. Source names only; no identifiers.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402

SURFACE, INK, MUTED, GRID = "#fcfcfb", "#1a1a19", "#6b6a66", "#e6e5e1"
RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#2a78d6", "#1c5cab", "#184f95", "#0d366b"]


def short(s):
    s = s.replace("data__raw__orion__", "orion/").replace("data__store__fleet__extra__", "fleet-extra/").replace("data__store__fleet__", "fleet/")
    s = s.replace("data__store__tickets__", "tickets/").replace("data__raw__snow__", "snow/").replace("data__raw__phase1__", "phase1/")
    s = s.replace("data__incoming__", "incoming/").replace("data__raw__orion___pulls__", "pulls/")
    for suf in (".jsonl_gz", ".parquet", ".csv", ".json", ".csv_gz"):
        s = s.replace(suf, "")
    return s[:52]


def main():
    rows = list(csv.reader(open(os.path.join(STEP0, "WEEKLY_OVERVIEW.csv"))))
    hdr, data = rows[0], rows[1:]
    weeks = [r[0] for r in data]
    srcs = []
    for j, h in enumerate(hdr[1:], 1):
        if h.endswith("|rows"):
            srcs.append((h[:-5], j))
    mat = np.full((len(srcs), len(weeks)), np.nan)
    missing = np.zeros_like(mat, dtype=bool)
    for i, (s, j) in enumerate(srcs):
        v = np.array([float(r[j]) for r in data])
        nz = np.nonzero(v > 0)[0]
        if len(nz) == 0:
            continue
        lo, hi = nz[0], nz[-1]
        mx = v.max()
        for k in range(lo, hi + 1):
            if v[k] > 0:
                mat[i, k] = v[k] / mx
            else:
                missing[i, k] = True
    order = sorted(range(len(srcs)), key=lambda i: (srcs[i][0].split("__")[1] if "__" in srcs[i][0] else "", srcs[i][0]))
    mat, missing = mat[order], missing[order]
    labels = [short(srcs[i][0]) for i in order]
    fig, ax = plt.subplots(figsize=(15, max(6, 0.2 * len(labels) + 2)), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    cmap = LinearSegmentedColormap.from_list("blue", RAMP)
    cmap.set_bad(SURFACE)
    ax.imshow(np.ma.masked_invalid(mat), aspect="auto", cmap=cmap, vmin=0, vmax=1, interpolation="nearest")
    ys, xs = np.nonzero(missing)
    for y, x in zip(ys, xs):
        ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1, 1, fill=True, facecolor="#d9d8d3", hatch="////", edgecolor="#b5b4ae", linewidth=0))
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=6.5, color=INK)
    step = max(1, len(weeks) // 22)
    ax.set_xticks(range(0, len(weeks), step))
    ax.set_xticklabels([weeks[i] for i in range(0, len(weeks), step)], rotation=60, fontsize=7, color=MUTED, ha="right")
    ax.set_xticks(np.arange(-0.5, len(weeks), 1), minor=True)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Weekly coverage of each current data source (ISO weeks)", loc="left", fontsize=11, color=INK, pad=12)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 1))
    cb = fig.colorbar(sm, ax=ax, fraction=0.012, pad=0.01)
    cb.set_label("rows in week / source's busiest week", fontsize=7, color=MUTED)
    cb.ax.tick_params(labelsize=6, colors=MUTED)
    cb.outline.set_visible(False)
    fig.text(0.01, 0.005, "Blank = outside the source's own first..last range. Grey hatch = a week with no rows inside that range. "
             "Dates are the source's primary date column; Orion sources use full-data weekly counts.", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(os.path.join(STEP0, "WEEKLY_COVERAGE.png"), dpi=130, facecolor=SURFACE)
    print("sources", len(labels), "weeks", len(weeks), "hatched cells", int(missing.sum()))


if __name__ == "__main__":
    main()
