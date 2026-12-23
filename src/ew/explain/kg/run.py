"""Run the knowledge-graph contest and save everything of plan 9.9 in results/kg/.

run_kg(): the engine's jobs, report and winner (decide_kg), then for every fold: the graph (GraphML and JSON), the patterns of the three percentiles
(patterns.parquet), the past cases (kg_cases.parquet: PC key, date, symptoms, issue, fix, title), and the blast-radius test (factor_tests.csv, blast_aucs.csv,
blast_counts.json). A short section with the n of every table is added to report.md. Nothing is typed by hand: every number is read from the saved files.
Full-scale runs are started by the user, never by a test.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest.grid import expand_grid
from ew.core import paths
from ew.explain.kg import blast as BL
from ew.explain.kg import build as BD
from ew.explain.kg import context as CX
from ew.explain.kg import factors as FX
from ew.explain.kg import symptoms as SY
from ew.explain.kg.contest import decide_kg


def fold_artifacts(candidate, provider, scale: str, fold: str, cfg: Dict[str, Any], out: Path) -> Dict[str, Any]:
    """Graph, patterns, cases and blast-radius test of one fold; returns the counts."""
    train, valid = provider.get(scale, fold)
    ctx = candidate.context(train, valid)
    pct = int(cfg["symptom_percentile"])
    sym = ctx.sym_train(pct)
    cases = ctx.train_cases.assign(fix=ctx.train_cases["fix_class"])
    g = BD.build_graph(cases, ctx.factors_train, sym, ctx.patterns(pct, int(cfg["min_class_cases"])), cfg)
    files = BD.export(g, out, f"graph_{fold}", cfg)
    kc = pd.DataFrame({"fold": fold, "pc_key": ctx.train_cases["pc_key"], "opened_at": ctx.train_cases["opened_at"].dt.strftime("%Y-%m-%d"),
                       "symptoms": [json.dumps(sorted(s)) for s in sym], "issue_type": ctx.train_cases["issue_type"], "fix": ctx.train_cases["fix_class"],
                       "title": ctx.train_cases["title"].str[:int(cfg["title_chars"])]})
    pats = pd.concat([ctx.patterns(p).assign(fold=fold, percentile=p) for p in (80, 90, 95)], ignore_index=True)
    tr_rows, va_rows = provider.rows(scale, fold)
    tu, vu = BL.unit_rows(tr_rows), BL.unit_rows(va_rows)
    span = int(cfg["window_span"])
    names_dir = candidate.names_dir or (paths.get_root() / cfg["names_dir"])
    cuts = ctx.cuts(pct)
    f_tr = FX.factor_sets(tu, span, names_dir, candidate.history, candidate.registry)
    f_va = FX.factor_sets(vu, span, names_dir, candidate.history, candidate.registry)
    s_tr, s_va = SY.on_sets(SY.symptom_flags(tu, cuts)), SY.on_sets(SY.symptom_flags(vu, cuts))
    # PCs without driver or app data are left out of the test: that data exists only for part of the fleet and part of the weeks (OQ-48)
    k_tr = [any(x.startswith("drv:") for x in f) and any(x.startswith("app:") for x in f) for f in f_tr]
    k_va = [any(x.startswith("drv:") for x in f) and any(x.startswith("app:") for x in f) for f in f_va]
    dropped = {"train_units": len(k_tr), "train_units_with_data": int(sum(k_tr)), "valid_units": len(k_va), "valid_units_with_data": int(sum(k_va))}
    pick = lambda lst, m: [x for x, k in zip(lst, m) if k]                                            # noqa: E731
    tu, vu = tu[k_tr].reset_index(drop=True), vu[k_va].reset_index(drop=True)
    res = BL.run(tu, vu, pick(f_tr, k_tr), pick(f_va, k_va), pick(s_tr, k_tr), pick(s_va, k_va), cfg)
    res["counts"].update(dropped)
    res["factor_tests"].assign(fold=fold).to_csv(out / f"factor_tests_{fold}.csv", index=False)
    res["aucs"].assign(fold=fold).to_csv(out / f"blast_aucs_{fold}.csv", index=False)
    (out / f"blast_counts_{fold}.json").write_text(json.dumps(res["counts"], indent=1), encoding="utf-8")
    return {"graph_files": files, "nodes": BD.node_counts(g), "relations": BD.relation_counts(g), "cases": kc, "patterns": pats, "blast": res["counts"],
            "aucs": res["aucs"].assign(fold=fold)}


def run_kg(runner, provider, scale: str = "dev", tier: int = 1, stage: int = 1, max_seconds: Optional[float] = None, log=print, settings=None) -> Dict[str, Any]:
    cfg = runner.contest_cfg["kg"]
    settings = settings if settings is not None else [s for s in expand_grid(runner.contest_cfg) if s.tier <= tier]
    stats = runner.run_jobs(settings, scale, stage, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    decide_kg(runner.contest, rows, scale, runner.rules)
    if stats["stopped"]:
        return stats
    out = paths.get_kg_dir(scale)
    out.mkdir(parents=True, exist_ok=True)
    cand = next(iter(runner.candidates.values()))
    folds = sorted(rows[(rows["scale"] == scale) & (rows["status"] == "ok")]["fold"].unique())
    cases, pats, aucs, counts = [], [], [], {}
    for fold in folds:
        a = fold_artifacts(cand, provider, scale, fold, cfg, out)
        cases.append(a["cases"]); pats.append(a["patterns"]); aucs.append(a["aucs"])
        counts[fold] = {"nodes": a["nodes"], "relations": a["relations"], "blast": a["blast"]}
        log(f"kg: saved the graph and the blast-radius test of {fold}")
    pd.concat(cases, ignore_index=True).to_parquet(out / "kg_cases.parquet", index=False)
    pd.concat(pats, ignore_index=True).to_parquet(out / "patterns.parquet", index=False)
    pd.concat(aucs, ignore_index=True).to_csv(out / "blast_aucs.csv", index=False)
    (out / "graph_counts.json").write_text(json.dumps(counts, indent=1), encoding="utf-8")
    ft = pd.concat([pd.read_csv(out / f"factor_tests_{f}.csv") for f in folds], ignore_index=True)
    ft.to_csv(out / "factor_tests.csv", index=False)
    _report(out, folds, counts, pd.concat(aucs, ignore_index=True), rows, scale)
    stats["folds"] = folds
    return stats


def _significance_note(rows: pd.DataFrame, scale: str) -> str:
    """The n of every fold, read from the stored rows, and the limit it puts on any claim (AG6 decision 5)."""
    import json as _json
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok") & (rows["candidate"] == "most_common_fix")]
    n = {r.fold: _json.loads(r.metrics_json).get("n_valid_tickets") for r in ok.itertuples()}
    if not n:
        return "No fold was scored."
    lo, hi = min(n.values()), max(n.values())
    winner = paths.get_winner_path("kg", scale)
    beats = None
    if winner.is_file():
        beats = not _json.loads(winner.read_text()).get("no_method_beats_reference", True)
    return (f"Only {lo} to {hi} validation tickets per fold have a known fix ({', '.join(f'{f}: {v}' for f, v in sorted(n.items()))}; {sum(n.values())} in all). "
            "With so few tickets a difference between two methods is usually inside the noise: a method is called better than always the most common fix only when an "
            "exact McNemar test pooled over the folds gives p below 0.05, and no accuracy in this report is a claim of significance by itself. "
            + ("At least one method passed that test (see winner.json)." if beats else "No method passed that test." if beats is not None else ""))


def _md(df: pd.DataFrame, fmt: Dict[str, str]) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join(fmt.get(c, "{}").format(v) for c, v in zip(cols, r)) + " |")
    return "\n".join(lines)


def _report(out: Path, folds: List[str], counts: Dict[str, Any], aucs: pd.DataFrame, rows: pd.DataFrame, scale: str) -> None:
    """Append the graph sizes and the blast-radius tables (with n) to report.md."""
    p = paths.get_report_path("kg")
    body = p.read_text(encoding="utf-8") if p.is_file() else ""
    g = pd.DataFrame([{"fold": f, **{f"nodes_{k}": v for k, v in counts[f]["nodes"].items()}, **{f"edges_{k}": v for k, v in counts[f]["relations"].items()}} for f in folds])
    b = pd.DataFrame([{"fold": f, **counts[f]["blast"]} for f in folds])
    a = aucs[["fold", "factor_set", "flagged_factors", "valid_pcs", "valid_cases", "roc_auc"]]
    sig = _significance_note(rows, scale)
    text = ["", "## How many tickets these results rest on", "", sig, "", "## Graph sizes (from graph_counts.json)", "", _md(g.fillna(0), {}), "",
            "## Blast radius: factors tested and kept (from blast_counts_<fold>.json)", "", _md(b, {}), "",
            "## Blast radius: ROC-AUC of the riskiest flagged factor on the validation week (from blast_aucs.csv); n = valid_pcs and valid_cases", "",
            _md(a, {"roc_auc": "{:.3f}"}), "", "Log templates are not built (AG6 decision 2): the factor set `+ log templates` of plan 9.8 is absent."]
    p.write_text(body + "\n".join(text) + "\n", encoding="utf-8")
