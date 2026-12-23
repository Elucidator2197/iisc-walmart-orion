"""Report of Issue B round 1: every table as a CSV under reports/issue_b/, the charts as PNG, and the numbers the build document quotes. Validation block only: nothing here touches W37-W41."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ew.core import paths  # noqa: E402
from ew.issue_b import frame as FR  # noqa: E402
from ew.issue_b import measures as ME  # noqa: E402
from ew.issue_b import population  # noqa: E402


def out_dir():
    """reports/issue_b/."""
    p = paths.get_reports_dir() / "issue_b"
    p.mkdir(parents=True, exist_ok=True)
    return p


def label_of(group: str) -> Tuple[str, str]:
    """(algorithm, short setting text) of a setting group key."""
    g = json.loads(group)
    s = ", ".join(f"{k}={v}" for k, v in g["setting"].items() if k not in ("class_weight", "penalty", "max_features", "subsample", "min_child_weight"))
    return g["candidate"], f"{s} | {g['variant']['input_set']} | {g['variant']['scaling']}"


def run_measures(log=print) -> Dict[str, Any]:
    """Compute every table; returns a dict of the main numbers."""
    c = ME.settings()
    n_boot, seed = int(c["bootstrap_resamples"]), int(c["reference_seed"])
    targets, _ = population.issues()
    p = population.load()
    rows_v = FR.load_block("validation", "core", "raw")[["pc_key", "ref_day", "weight", "label"] + [f"t{i}" for i in range(len(targets))]]
    t, cnt = ME.validation_tickets(p, rows_v)
    t_all_cols = [f"t{i}" for i in range(len(targets))]
    d = out_dir()
    log(f"validation tickets: {cnt}")
    # reference rules
    order = ME.train_order(p)
    refs = ME.reference_scores(p, t, order)
    table = []
    for name, rank in refs.items():
        table.append({"kind": "reference rule", "algorithm": name, "setting": "", **ME.summarize(name, rank, t, n_boot, seed)})
    # model setting groups
    jobs = ME.stored_jobs()
    groups = []
    for g, gg in jobs.groupby("group"):
        if gg["issue"].nunique() < len(targets):
            continue
        S = ME.score_matrix(gg, rows_v, targets)
        rank = ME.rank_from_scores(S, t["row"].to_numpy())
        alg, text = label_of(g)
        auc = {r.issue: r.metrics["roc_auc"] for r in gg.itertuples()}
        brier = {r.issue: r.metrics["brier_weighted"] for r in gg.itertuples()}
        s = ME.summarize(g, rank, t, n_boot, seed)
        s.update({"kind": "model", "algorithm": alg, "setting": text, "mean_roc_auc_over_issues": float(np.mean(list(auc.values()))), "mean_brier_weighted_over_issues": float(np.mean(list(brier.values())))})
        table.append(s)
        groups.append((g, gg, S, rank))
    T = pd.DataFrame(table)
    T = T.sort_values(["kind", "top3_right_issue_rate"], ascending=[True, False]).reset_index(drop=True)
    ranked = pd.concat([T[T["kind"] == "model"].sort_values("top3_right_issue_rate", ascending=False), T[T["kind"] == "reference rule"]], ignore_index=True)
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    ranked.to_csv(d / "settings_ranked_with_reference_rules.csv", index=False)
    pd.DataFrame([cnt]).to_csv(d / "validation_tickets_counts.csv", index=False)
    # best setting per algorithm
    best = ranked[ranked["kind"] == "model"].sort_values("top3_right_issue_rate", ascending=False).drop_duplicates("algorithm")
    best_all = pd.concat([best, ranked[ranked["kind"] == "reference rule"]], ignore_index=True)
    best_all[["algorithm", "setting", "tickets", "top3_right_issue_rate", "top3_ci_low", "top3_ci_high", "top1_right_issue_rate", "top1_ci_low", "top1_ci_high", "hours_saved", "hours_total", "hours_saved_share",
              "hours_share_ci_low", "hours_share_ci_high", "mean_roc_auc_over_issues", "mean_brier_weighted_over_issues"]].to_csv(d / "best_setting_per_algorithm_vs_reference_rules.csv", index=False)
    # per issue: best setting per issue against the reference rules, and the overall best setting's per-issue rates
    pos = {targets[i]: int(rows_v[f"t{i}"].sum()) for i in range(len(targets))}
    tk = {targets[i]: int(t[f"t{i}"].sum()) for i in range(len(targets))}
    pi = []
    for issue in targets:
        col = f"top3_{issue}"
        m = ranked[ranked["kind"] == "model"]
        b = m.sort_values(col, ascending=False).iloc[0]
        r = {"issue": issue, "validation_tickets": tk[issue], "validation_positive_rows": pos[issue], "flag_under_30_validation_positives": pos[issue] < int(c["min_positives"]),
             "best_setting_for_issue": f"{b['algorithm']} {b['setting']}", "best_setting_top3": b[col]}
        for rr in ranked[ranked["kind"] == "reference rule"].itertuples():
            r[f"{rr.algorithm}_top3"] = ranked.loc[ranked["algorithm"] == rr.algorithm, col].iloc[0]
        top = ranked[ranked["kind"] == "model"].iloc[0]
        r["overall_best_setting_top3"] = top[col]
        pi.append(r)
    pd.DataFrame(pi).to_csv(d / "per_issue_best_setting_vs_reference_rules.csv", index=False)
    # AUC and Brier per issue with intervals for the best setting of each algorithm
    ab = []
    for alg_row in best.itertuples():
        g, gg, S, rank = next(x for x in groups if x[0] == alg_row.name)
        for r in gg.itertuples():
            pr = pd.read_parquet(paths.get_prediction_path("issue_b", r.key))
            vv = rows_v.set_index([rows_v["pc_key"], pd.to_datetime(rows_v["ref_day"]).astype(str)])
            w = vv["weight"].reindex(pd.MultiIndex.from_arrays([pr["pc_key"], pr["ref_day"].astype(str)])).to_numpy()
            y, s = pr["label"].to_numpy(int), pr["score"].to_numpy()
            a = ME.auc_brier_ci(y, s, pr["pc_key"].to_numpy(), w, n_boot, seed)
            ab.append({"algorithm": alg_row.algorithm, "setting": alg_row.setting, "issue": r.issue, "validation_positives": int(y.sum()), "flag_under_30": bool(y.sum() < int(c["min_positives"])), **a,
                       "brier": r.metrics["brier"], "brier_weighted": r.metrics["brier_weighted"]})
        log(f"auc intervals: {alg_row.algorithm}")
    pd.DataFrame(ab).to_csv(d / "auc_brier_per_issue_best_settings.csv", index=False)
    charts(ranked, pd.DataFrame(pi), best_all, d)
    return {"counts": cnt, "ranked": ranked, "best": best_all, "per_issue": pd.DataFrame(pi), "auc": pd.DataFrame(ab), "order": [targets[i] for i in order]}


def charts(ranked: pd.DataFrame, per_issue: pd.DataFrame, best_all: pd.DataFrame, d) -> None:
    """The three charts: settings ranked with the reference rules, per issue best setting against the rules, hours saved."""
    m = ranked[ranked["kind"] == "model"].head(30)
    refs = ranked[ranked["kind"] == "reference rule"]
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(range(len(m))[::-1], m["top3_right_issue_rate"], color="#4c78a8", xerr=[m["top3_right_issue_rate"] - m["top3_ci_low"], m["top3_ci_high"] - m["top3_right_issue_rate"]], ecolor="#999")
    ax.set_yticks(range(len(m))[::-1])
    short = {"random_forest": "RF", "xgboost": "XGB", "logistic_regression": "LR"}
    rep = [("max_depth", "d"), ("min_samples_leaf", "leaf"), ("n_estimators", "trees"), ("learning_rate", "lr"), ("core_events", "ce"), ("None", "-")]

    def compact(a, t):
        for x, y in rep:
            t = t.replace(x, y)
        return f"{short.get(a, a)} {t}"
    ax.set_yticklabels([compact(a, s_) for a, s_ in zip(m["algorithm"], m["setting"])], fontsize=6)
    for r, col in zip(refs.itertuples(), ["#c44e52", "#e8832a", "#7f7f7f"]):
        ax.axvline(r.top3_right_issue_rate, ls="--", lw=1.4, color=col, label=f"{r.algorithm.replace('reference_', '')} ({r.top3_right_issue_rate:.3f})")
    ax.set_xlabel("top-3 right-issue rate (validation tickets, 95% interval by PCs)")
    ax.set_title("Best 30 settings against the three reference rules")
    ax.legend(fontsize=7, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(d / "chart_settings_ranked.png", dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(per_issue))
    cols = ["overall_best_setting_top3", "reference_a_train_top3_top3", "reference_b_own_last3_top3", "reference_c_random3_top3"]
    names = ["overall best setting", "rule a: train top 3", "rule b: own last 3", "rule c: random 3"]
    for j, (cc, nm) in enumerate(zip(cols, names)):
        ax.bar(x + (j - 1.5) * 0.2, per_issue[cc], 0.2, label=nm)
    ax.set_xticks(x)
    ax.set_xticklabels([s.replace(" / ", "/\n") for s in per_issue["issue"]], fontsize=7)
    ax.set_ylabel("top-3 hit rate of that issue's tickets")
    ax.set_title("Per issue: the overall best setting against the reference rules (validation)")
    ax.legend(fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(d / "chart_per_issue_best_vs_rules.png", dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(range(len(best_all)), best_all["hours_saved_share"] * 100, color=["#4c78a8" if k == "model" else "#bbb" for k in best_all["kind"]])
    ax.set_xticks(range(len(best_all)))
    ax.set_xticklabels([a.replace("reference_", "").replace("_", "\n") for a in best_all["algorithm"]], fontsize=7)
    ax.set_ylabel("hours saved, % of all resolution hours of validation tickets")
    ax.set_title("Hours saved (hit tickets): best setting per algorithm and the reference rules")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(d / "chart_hours_saved.png", dpi=130)
    plt.close(fig)


def redraw() -> None:
    """Redraw the three charts from the saved tables."""
    d = out_dir()
    ranked = pd.read_csv(d / "settings_ranked_with_reference_rules.csv")
    best = pd.read_csv(d / "best_setting_per_algorithm_vs_reference_rules.csv")
    best["kind"] = np.where(best["algorithm"].str.startswith("reference"), "reference rule", "model")
    charts(ranked, pd.read_csv(d / "per_issue_best_setting_vs_reference_rules.csv"), best, d)


def md(df: pd.DataFrame) -> List[str]:
    """A pipe table."""
    return ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)] + ["| " + " | ".join("" if (isinstance(v, float) and v != v) else (f"{v:.3f}" if isinstance(v, float) else str(v)) for v in r) + " |" for r in df.itertuples(index=False)]
