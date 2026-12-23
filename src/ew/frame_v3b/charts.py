"""Charts of M1 (fleet flag curve) and M2 (per-issue watchlists), drawn from the CSV tables of the measures stage (nothing is recomputed).

M1: one panel per algorithm and ranking (probability, value); x = share of the fleet flagged (log), y = share of the validation tickets caught; one line per arm and the two reference rules.
M2: one panel per issue; x = share of the fleet flagged (log), y = share of that issue's tickets caught; one line per arm (the arm's best algorithm) and the rule 'own last 3'.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from ew.frame_v3b import settings as ST

ARMS = ["A1", "A2", "A3", "A4", "A3_noNEW"]
ARM_LABEL = {"A1": "A1 profile", "A2": "A2 history", "A3": "A3 readings + profile", "A4": "A4 = A3 + history", "A3_noNEW": "A3 without NEW"}
COLOR = {"A1": "#2a78d6", "A2": "#eb6834", "A3": "#1baf7a", "A4": "#6250d6", "A3_noNEW": "#e87ba4"}
INK, MUTED, GRID, RULE = "#0b0b0b", "#52514e", "#e4e3df", "#8a8985"
ALGO = [("logistic regression", "Logistic regression"), ("random forest", "Random forest"), ("XGBoost", "XGBoost")]


def _style(ax) -> None:
    ax.set_xscale("log")
    ax.grid(True, color=GRID, linewidth=0.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)


def chart_m1(out_dir) -> None:
    m = pd.read_csv(out_dir / "m1_fleet_flag_curve.csv")
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.2), sharex=True, sharey=True, facecolor="white")
    for r, (rk, rt) in enumerate((("probability", "ranked by calibrated probability"), ("value", "ranked by probability x mean hours"))):
        for c, (algo, title) in enumerate(ALGO):
            ax = axes[r, c]
            _style(ax)
            for arm in ARMS:
                d = m[(m["method"] == f"{arm} {algo}") & (m["ranking"] == rk)].sort_values("flag_share_pct")
                ax.plot(d["flag_share_pct"], 100 * d["share_of_tickets"], color=COLOR[arm], lw=2, marker="o", ms=4.5, mec="white", mew=1, label=ARM_LABEL[arm])
            b = m[m["method"].str.startswith("rule b")].sort_values("flag_share_pct")
            ax.plot(b["flag_share_pct"], 100 * b["share_of_tickets"], color=RULE, lw=1.6, ls="--", label="rule b: own last 3 tickets")
            e = m[m["method"].str.startswith("rule c")].sort_values("flag_share_pct")
            ax.plot(e["flag_share_pct"], 100 * e["share_of_tickets"], color=RULE, lw=1.2, ls=":", label="rule c: random issue (expected)")
            ax.set_title(f"{title}, {rt}", fontsize=9, color=INK, loc="left")
            ax.set_xticks([0.1, 0.25, 0.5, 1, 2, 5, 10])
            ax.set_xticklabels(["0.1", "0.25", "0.5", "1", "2", "5", "10"])
            if c == 0:
                ax.set_ylabel("share of validation tickets caught (%)", fontsize=8, color=MUTED)
            if r == 1:
                ax.set_xlabel("share of the fleet flagged each Saturday (%)", fontsize=8, color=MUTED)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=8.5)
    fig.suptitle("M1: fleet flag curve, validation weeks W32-W36 (one issue per PC)", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    fig.savefig(out_dir / "m1_fleet_flag_curve.png", dpi=140)
    plt.close(fig)


def chart_m2(out_dir) -> None:
    m = pd.read_csv(out_dir / "m2_watchlists_per_issue.csv")
    m3 = pd.read_csv(out_dir / "m3_rules_watchlists_per_issue.csv")
    best = pd.read_csv(out_dir / "selection_best_settings.csv")
    arm_algo = {}
    for arm in ARMS:
        b = best[best["arm"] == arm].sort_values(["cal_top3_named", "cal_top1_named"], ascending=False).iloc[0]
        arm_algo[arm] = {"logistic_regression": "logistic regression", "random_forest": "random forest", "xgboost": "XGBoost"}[b["algo"]]
    issues = list(m["issue"].unique())
    fig, axes = plt.subplots(2, 4, figsize=(15, 7.4), sharex=True, facecolor="white")
    for ax, issue in zip(axes.ravel(), issues):
        _style(ax)
        n = int(m[m["issue"] == issue]["tickets"].iloc[0])
        for arm in ARMS:
            d = m[(m["method"] == f"{arm} {arm_algo[arm]}") & (m["issue"] == issue)].sort_values("flag_share_pct")
            ax.plot(d["flag_share_pct"], 100 * d["share_of_tickets"], color=COLOR[arm], lw=2, marker="o", ms=4.5, mec="white", mew=1, label=f"{ARM_LABEL[arm]} ({arm_algo[arm]})")
        d = m3[(m3["method"] == "rule b (own last 3)") & (m3["issue"] == issue)].sort_values("flag_share_pct")
        ax.plot(d["flag_share_pct"], 100 * d["share_of_tickets"], color=RULE, lw=1.6, ls="--", label="rule b: own last 3 tickets")
        ax.set_title(f"{issue} ({n} tickets{', under 30: flag' if n < 30 else ''})", fontsize=9, color=INK, loc="left")
        ax.set_xticks([0.1, 0.5, 1, 5])
        ax.set_xticklabels(["0.1", "0.5", "1", "5"])
    for ax in axes[:, 0]:
        ax.set_ylabel("share of the issue's tickets caught (%)", fontsize=8, color=MUTED)
    for ax in axes[1]:
        ax.set_xlabel("share of the fleet on the watchlist (%)", fontsize=8, color=MUTED)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8.5)
    fig.suptitle("M2: per-issue watchlists, validation weeks W32-W36 (best algorithm of each arm)", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    fig.savefig(out_dir / "m2_watchlists_per_issue.png", dpi=140)
    plt.close(fig)


def run() -> None:
    d = ST.report_dir()
    chart_m1(d)
    chart_m2(d)
    ST.log("charts written: m1_fleet_flag_curve.png, m2_watchlists_per_issue.png")
