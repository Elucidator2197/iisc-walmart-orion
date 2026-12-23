"""The report of the rounds: reports/rounds/<round>/ (report.md, tables/*.csv, figures/*.png) and a section in docs/RESULTS.md. Built by `make report` from the stored rows
and the survivors files only; nothing is typed by hand. Every table of R0 to R2 carries the label "screening: <training weeks>, <folds>, <scale>".

R0   the learning curve (score against training weeks, the rule, the chosen K), the reference reproduction against 0.7832, the window and gap tables.
R1, R2   per contest and family: every setting with its parameters, score, rank in its family and decision (advanced or dropped, why); counts (in the grid, run, advanced);
         per family a chart of score against each main hyperparameter, advanced against dropped.
between rounds   for the settings that moved on, the score in each round side by side and the rank correlation of consecutive rounds (does a cheaper round rank like the fuller one?).
R3, R4   the settings of the selecting rounds, the winners, and the number of settings run in each round next to each winner.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                              # noqa: E402
import numpy as np                                                          # noqa: E402
import pandas as pd                                                         # noqa: E402

from ew.contest import selector                                             # noqa: E402
from ew.contest.store import read_rows                                      # noqa: E402
from ew.core import config, paths                                           # noqa: E402
from ew.rounds import context, plan as PL, spec as S                        # noqa: E402

ROUNDS = ("R0", "R1", "R2", "R3", "R4")
ADV, DRP = "#2a7f62", "#b5483a"


def round_dir(rid: str) -> Path:
    return paths.get_reports_dir() / "rounds" / rid


def _write_csv(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def label_of(rows: pd.DataFrame, rid: str) -> str:
    """'screening: 8 most recent weeks, fold W38, dev' read from the stored rows of the round."""
    if rows is None or rows.empty:
        return f"{rid}: no rows"
    k = {json.loads(p).get("train_weeks") for p in rows["params_json"]}
    k = next(iter(k)) if len(k) == 1 else sorted(x for x in k if x)
    folds = sorted(set(rows["fold"]))
    scales = sorted(set(rows["scale"]))
    weeks = "all weeks" if not k else (f"{k} most recent weeks" if isinstance(k, int) else f"{k} most recent weeks")
    ftxt = "4 folds" if len(folds) == 4 else "fold " + ", ".join(f[-3:] for f in folds)
    return f"{'screening' if rid in S.screening_rounds() else 'selecting'}: {weeks}, {ftxt}, {'/'.join(scales)}"


def round_rows(contest: str, rid: str) -> pd.DataFrame:
    if rid in S.screening_rounds():
        with context.activate(S.for_round(rid, k=1)):
            rows = read_rows(contest)
        return rows[rows["params_json"].map(lambda p: json.loads(p).get("round") == rid)].reset_index(drop=True) if len(rows) else rows
    rows = read_rows(contest)
    if rows.empty:
        return rows
    from ew.rounds.runner import has_dev_scale
    want = "dev" if (rid == "R3" and has_dev_scale(contest)) else "full"
    return rows[(rows["scale"] == want) & (rows["status"] == "ok")].reset_index(drop=True)


def survivors(contest: str, rid: str) -> Optional[Dict[str, Any]]:
    name = {"R1": "survivors_R1.json", "R2": "survivors_R2.json", "R3": "finalists_R3.json"}.get(rid)
    p = paths.get_results_dir(contest) / name if name else None
    return json.loads(p.read_text()) if p is not None and p.is_file() else None


def setting_scores(rows: pd.DataFrame, contest: str) -> Dict[str, Dict[str, Any]]:
    metric = selector.rules_from_config(config.load_project_config(), config.load_contest_config(contest))["metric"]
    out: Dict[str, Dict[str, Any]] = {}
    for scale in sorted(set(rows["scale"])) if len(rows) else []:
        for e in selector.setting_table(rows, scale, metric):
            out.setdefault(e["setting_id"], {**e, "scale": scale})
    return out


def flat_params(setting: Dict[str, Any]) -> str:
    return json.dumps(setting, sort_keys=True, default=str)


# ---------------------------------------------------------------------------------------------- R1 / R2
def screening_tables(rid: str, contests: List[str]) -> Tuple[pd.DataFrame, pd.DataFrame, List[Path]]:
    files: List[Path] = []
    allset, counts = [], []
    for c in contests:
        body = survivors(c, rid)
        if body is None:
            continue
        rows = round_rows(c, rid)
        lab = label_of(rows, rid)
        keys = rows.groupby(rows.apply(lambda r: S.setting_id(r["candidate"], json.loads(r["params_json"])["setting"]), axis=1))["key"].agg(lambda s: ";".join(sorted(s))) if len(rows) else {}
        recs = []
        for e in body["settings"]:
            recs.append({"label": lab, "contest": c, "round": rid, "candidate": e["candidate"], "family": e["family"], "setting": flat_params(e["setting"]), "reference": e["reference"],
                         "score": e["score"], "rank_in_family": e.get("rank_in_family"), "rank_overall": e.get("rank_overall"), "decision": e["decision"], "reason": e["reason"],
                         "fold_scores": json.dumps(e.get("fold_scores", {}), sort_keys=True), "row_keys": keys.get(e["setting_id"], "") if len(rows) else ""})
        df = pd.DataFrame(recs)
        files.append(_write_csv(df.drop(columns=["row_keys"]), round_dir(rid) / "tables" / f"settings_{c}.csv"))
        files.append(_write_csv(df[["contest", "candidate", "setting", "row_keys"]], round_dir(rid) / "tables" / f"rows_behind_{c}.csv"))
        allset.append(df)
        for fam, v in body["families"].items():
            counts.append({"label": lab, "contest": c, "family": fam, "in_grid": sum(1 for s in PL.grid_settings(c) if s.family == fam) if rid == "R1" else None,
                           "entered": v["entered"], "run_with_a_score": v["scored"], "advanced": v["advanced"], "dropped": v["entered"] - v["advanced"], "best_score": v["best"]})
    cdf = pd.DataFrame(counts)
    if len(cdf):
        files.append(_write_csv(cdf, round_dir(rid) / "tables" / "counts.csv"))
    return (pd.concat(allset, ignore_index=True) if allset else pd.DataFrame()), cdf, files


def family_figures(rid: str, settings: pd.DataFrame) -> List[Path]:
    """Per contest and family: one panel per main hyperparameter (a parameter with at least 3 distinct values), score on the vertical axis, advanced against dropped."""
    out: List[Path] = []
    if settings.empty:
        return out
    scored = settings[settings["score"].notna()]
    for (c, fam), g in scored.groupby(["contest", "family"]):
        params = pd.DataFrame([json.loads(s) for s in g["setting"]])
        cols = [k for k in params.columns if params[k].map(lambda v: isinstance(v, (int, float, str, bool, type(None)))).all() and params[k].astype(str).nunique() >= 3][:6]
        if not cols:
            continue
        n = len(cols)
        fig, axes = plt.subplots(1, n, figsize=(3.2 * n + 0.6, 3.1), squeeze=False)
        for ax, col in zip(axes[0], cols):
            x = params[col]
            numeric = pd.to_numeric(x, errors="coerce")
            use_num = numeric.notna().all()
            xs = numeric.to_numpy(float) if use_num else pd.Categorical(x.astype(str)).codes
            for dec, colr in (("dropped", DRP), ("advanced", ADV)):
                m = (g["decision"].to_numpy() == dec)
                ax.scatter(np.asarray(xs)[m], g["score"].to_numpy()[m], s=14, c=colr, alpha=0.8, label=dec, linewidths=0)
            if not use_num:
                cats = list(pd.Categorical(x.astype(str)).categories)
                ax.set_xticks(range(len(cats)))
                ax.set_xticklabels([c[:8] for c in cats], rotation=60, fontsize=6)
            if use_num and numeric.abs().max() / max(numeric[numeric > 0].min() if (numeric > 0).any() else 1, 1e-12) > 50 and (numeric > 0).all():
                ax.set_xscale("log")
            ax.set_xlabel(col, fontsize=7)
            ax.tick_params(labelsize=6)
        axes[0][0].set_ylabel("score", fontsize=7)
        axes[0][-1].legend(fontsize=6, frameon=False)
        fig.suptitle(f"{c} / {fam} - {g['label'].iloc[0]}", fontsize=8)
        fig.tight_layout()
        p = round_dir(rid) / "figures" / f"{c}__{fam}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=110)
        plt.close(fig)
        out.append(p)
    return out


# ---------------------------------------------------------------------------------------------- between rounds
def between_rounds(contests: List[str]) -> Tuple[pd.DataFrame, pd.DataFrame, List[Path]]:
    """The score of each setting in each round it was run, side by side, and the Spearman correlation of consecutive rounds over the settings both ran."""
    side, corr, files = [], [], []
    for c in contests:
        per: Dict[str, Dict[str, float]] = {}
        meta: Dict[str, Dict[str, Any]] = {}
        for rid in ROUNDS[1:]:
            rows = round_rows(c, rid)
            if rows.empty:
                continue
            for sid, e in setting_scores(rows, c).items():
                per.setdefault(sid, {})[rid] = e["mean_metric"]
                meta[sid] = {"candidate": e["candidate"], "family": e["family"], "setting": flat_params(e["setting"]), "reference": e["reference"]}
        for sid, d in per.items():
            if len(d) >= 2:
                side.append({"contest": c, **meta[sid], **{f"score_{r}": d.get(r) for r in ROUNDS[1:]}})
        prev = None
        for rid in ROUNDS[1:]:
            if prev is not None:
                both = [(d[prev], d[rid]) for d in per.values() if prev in d and rid in d]
                if len(both) >= 3:
                    a, b = pd.Series([x for x, _ in both]), pd.Series([y for _, y in both])
                    corr.append({"contest": c, "from_round": prev, "to_round": rid, "settings_in_both": len(both), "spearman": float(a.rank().corr(b.rank())) if a.nunique() > 1 and b.nunique() > 1 else None})
            if any(rid in d for d in per.values()):
                prev = rid
    sdf, cdf = pd.DataFrame(side), pd.DataFrame(corr)
    if len(sdf):
        files.append(_write_csv(sdf, round_dir("between") / "tables" / "scores_side_by_side.csv"))
    if len(cdf):
        files.append(_write_csv(cdf, round_dir("between") / "tables" / "rank_agreement.csv"))
    return sdf, cdf, files


# ---------------------------------------------------------------------------------------------- R3 / R4
def winners_table(contests: List[str]) -> Tuple[pd.DataFrame, List[Path]]:
    recs = []
    for c in contests:
        runs = {rid: (len(S.load_survivors(str(paths.get_results_dir(c) / n))) if (paths.get_results_dir(c) / n).is_file() else None)
                for rid, n in (("R2", "survivors_R1.json"), ("R3", "survivors_R2.json"), ("R4", "finalists_R3.json"))}
        grid = len(PL.grid_settings(c))
        for scale in ("dev", "full"):
            w = paths.get_winner_path(c, scale)
            if not w.is_file():
                continue
            body = json.loads(w.read_text())
            win = body.get("setting") or body.get("winner") or {}
            recs.append({"contest": c, "scale": scale, "winner": json.dumps(win.get("setting", win), sort_keys=True, default=str)[:300], "candidate": win.get("candidate"),
                         "mean_metric": win.get("mean_metric"), "rule": body.get("rule"), "tie_flag": body.get("tie_flag"), "not_for_freeze": body.get("not_for_freeze"),
                         "settings_in_grid": grid, "entered_R1": grid, "entered_R2": runs["R2"], "entered_R3": runs["R3"], "entered_R4": runs["R4"]})
    df = pd.DataFrame(recs)
    return df, ([_write_csv(df, round_dir("R4") / "tables" / "winners.csv")] if len(df) else [])


def r3_r4_tables(rid: str, contests: List[str]) -> List[Path]:
    files = []
    for c in contests:
        rows = round_rows(c, rid)
        if rows.empty:
            continue
        tab = pd.DataFrame([{"candidate": e["candidate"], "family": e["family"], "setting": flat_params(e["setting"]), "reference": e["reference"], "mean_metric": e["mean_metric"],
                             "folds": len(e["fold_scores"]), "seeds": len(e["seeds"]), "fold_scores": json.dumps(e["fold_scores"], sort_keys=True), "label": label_of(rows, rid)}
                            for e in selector.rank(list(setting_scores(rows, c).values()))])
        files.append(_write_csv(tab, round_dir(rid) / "tables" / f"settings_{c}.csv"))
    return files


# ---------------------------------------------------------------------------------------------- R0
def r0_tables() -> List[Path]:
    from ew.rounds import r0
    files = []
    with context.activate(S.for_round("R0")):
        cur = r0.curve_table()
    if len(cur):
        res = r0.choose_k(cur)
        cur = cur.assign(label="screening: the first weeks of each fold, 4 folds, dev", within_0_006_of_all=cur["mean_roc_auc"] >= (res.get("all_weeks_mean") or 0) - res.get("within", 0.006) - 1e-12)
        files.append(_write_csv(cur, round_dir("R0") / "tables" / "learning_curve.csv"))
        fig, ax = plt.subplots(figsize=(5.2, 3.4))
        x = cur["train_weeks"].fillna(cur["train_weeks"].max() * 1.15 if cur["train_weeks"].notna().any() else 1).to_numpy(float)
        ax.plot(x, cur["mean_roc_auc"], marker="o", color=ADV)
        if res.get("all_weeks_mean"):
            ax.axhline(res["all_weeks_mean"] - res["within"], color=DRP, lw=0.8, ls="--")
            ax.text(x.min(), res["all_weeks_mean"] - res["within"], " all weeks - 0.006", fontsize=6, color=DRP, va="bottom")
        ax.set_xlabel("training weeks (last point = all weeks)", fontsize=8)
        ax.set_ylabel("mean ROC-AUC", fontsize=8)
        ax.set_title(f"R0 learning curve - K = {res['K']} (screening: dev, 4 folds)", fontsize=8)
        fig.tight_layout()
        p = round_dir("R0") / "figures" / "learning_curve.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=110)
        plt.close(fig)
        files.append(p)
    ref = paths.get_docs_dir() / "build_log" / "R0_reference.json"
    if ref.is_file():
        r = json.loads(ref.read_text())
        files.append(_write_csv(pd.DataFrame([{"fold": f, "roc_auc": v, "target_fold": t} for (f, v), t in zip(sorted(r["folds"].items()), r["target_folds"])]
                                             + [{"fold": "mean", "roc_auc": r["mean_roc_auc"], "target_fold": r["target_mean"]}]).assign(tolerance=r["tolerance"], passed=r["passed"]),
                                round_dir("R0") / "tables" / "reference_reproduction.csv"))
    for c in ("gap", "window"):
        for scale in ("dev", "full"):
            rows = round_rows(c, "R0")
            rows = rows[rows["scale"] == scale] if len(rows) else rows
            if len(rows):
                tab = pd.DataFrame([{"setting": flat_params(e["setting"]), "reference": e["reference"], "mean_metric": e["mean_metric"], **{f"fold_{f[-3:]}": e["fold_scores"].get(f) for f in S.forward_folds()}}
                                    for e in selector.rank(list(setting_scores(rows, c).values()))])
                files.append(_write_csv(tab.assign(label=f"screening: all weeks, 4 folds, {scale}"), round_dir("R0") / "tables" / f"{c}_{scale}.csv"))
    return files


# ---------------------------------------------------------------------------------------------- the whole report
def build_all() -> Dict[str, Any]:
    """Write reports/rounds/ and return {'files': [...], 'sections': {round: markdown}}. Rounds with no rows are left out."""
    files: List[Path] = []
    sections: Dict[str, List[str]] = {}
    files += r0_tables()
    r0f = [f for f in files if f.parent.parent.name == "R0"]
    if r0f:
        sections["R0"] = ["## Round 0: frame, learning curve and reference", "", "Screening results (never selected). K and the rule: `docs/build_log/R0_choice.md`; frame: `docs/build_log/R0_frame_choice.md`.", ""] \
            + [f"- `{f.relative_to(paths.get_reports_dir().parent) if str(f).startswith(str(paths.get_reports_dir().parent)) else f}`" for f in r0f]
    cs = {rid: [c for c in PL.contests_for(rid) if survivors(c, rid) is not None] for rid in ("R1", "R2")}
    for rid in ("R1", "R2"):
        sdf, cdf, fs = screening_tables(rid, cs[rid])
        figs = family_figures(rid, sdf)
        files += fs + figs
        if len(cdf):
            lab = cdf["label"].iloc[0]
            sections[rid] = [f"## Round {rid[1]}: {lab}", "", f"Every setting that entered the round, with its score, rank in its family and decision, is in `reports/rounds/{rid}/tables/settings_<contest>.csv`; "
                             f"charts of score against each main hyperparameter per family are in `reports/rounds/{rid}/figures/`. Screening results: never selected.", "",
                             "| contest | family | entered | advanced | dropped | best score |", "|---|---|---|---|---|---|"] + \
                            [f"| {r.contest} | {r.family} | {r.entered} | {r.advanced} | {r.dropped} | {'' if r.best_score is None or pd.isna(r.best_score) else format(r.best_score, '.4f')} |" for r in cdf.itertuples()]
    allc = PL.contests_for("R4")
    sdf, cdf, fs = between_rounds(allc)
    files += fs
    if len(cdf):
        sections["between"] = ["## Between rounds: does a cheaper round rank like the fuller one?", "", "Spearman correlation of the scores of the settings that were run in both rounds.", "",
                               "| contest | from | to | settings in both | Spearman |", "|---|---|---|---|---|"] + \
                              [f"| {r.contest} | {r.from_round} | {r.to_round} | {r.settings_in_both} | {'' if r.spearman is None or pd.isna(r.spearman) else format(r.spearman, '.2f')} |" for r in cdf.itertuples()]
    for rid in ("R3", "R4"):
        files += r3_r4_tables(rid, allc)
    wdf, fs = winners_table(allc)
    files += fs
    if len(wdf):
        sections["R4"] = ["## Rounds 3 and 4: winners", "", "The only rounds whose results can be winners. Counts of settings that entered each round next to each winner.", "",
                          "| contest | scale | winner | mean | rule | in grid | R1 | R2 | R3 | R4 |", "|---|---|---|---|---|---|---|---|---|---|"] + \
                         [f"| {r.contest} | {r.scale} | {r.candidate} | {'' if pd.isna(r.mean_metric) else format(r.mean_metric, '.4f')} | {r.rule} | {r.settings_in_grid} | {r.entered_R1} | {r.entered_R2} | {r.entered_R3} | {r.entered_R4} |" for r in wdf.itertuples()]
    for rid, lines in sections.items():
        if rid in ROUNDS:
            p = round_dir(rid) / "report.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            files.append(p)
    return {"files": [str(f) for f in files], "sections": {k: "\n".join(v) for k, v in sections.items()}}


def append_to_results_md(built: Dict[str, Any], scale: str = "full") -> Optional[Path]:
    """Add the rounds to docs/RESULTS.md (below what the report builder wrote)."""
    if not built["sections"]:
        return None
    p = paths.get_results_doc_path(scale)
    base = p.read_text(encoding="utf-8") if p.is_file() else ""
    if "\n## Rounds" in base:
        base = base[: base.index("\n## Rounds")]
    body = "\n\n## Rounds\n\nThe round design is in docs/PLAN.md section 12. R0 to R2 are screening results, kept and reported but never selected; only R3 and R4 results are winners.\n\n" + \
           "\n\n".join(built["sections"][k] for k in ("R0", "R1", "R2", "between", "R4") if k in built["sections"]) + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(base.rstrip("\n") + body, encoding="utf-8")
    return p
