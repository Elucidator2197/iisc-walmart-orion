#!/usr/bin/env python3
"""M0 - regenerate every thesis report with the current production model, in dependency order.

Each step runs even if an earlier one failed; a log with timings goes to outputs/thesis/regenerate_log.txt.
With --changelog, headline numbers are compared with outputs/thesis/results_400trees/ and appended to
outputs/RESULTS_CHANGELOG.md.
Run: python3 scripts/regenerate_results.py [--only step,step] [--changelog]
"""

import argparse
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.common.config import module_paths as _paths  # noqa: E402

RES, OLD = _paths("scripts.regenerate_results")["RES"], _paths("scripts.regenerate_results")["OLD"]
LOG = _paths("scripts.regenerate_results")["LOG"]


def steps():
    from orion_ew.evaluation import ablation
    from orion_ew.evaluation import backtest
    from orion_ew.evaluation import feedback_sim
    from orion_ew.explain import importance
    from orion_ew.models import issue_type
    from research.rq3_knowledge_graph import kg_eval
    from orion_ew.evaluation import model_card
    from orion_ew.monitoring import monitoring
    from orion_ew.evaluation import reports
    from orion_ew.evaluation import root_cause_eval
    from orion_ew.explain import shapley
    return [("rq1_core", reports.rq1_core), ("capacity", reports.capacity), ("stability", reports.stability),
            ("backtest", backtest.run), ("lead_time", reports.lead_time), ("learning_curve", reports.learning_curve),
            ("ablation", ablation.run), ("issue_type", issue_type.run), ("root_cause", root_cause_eval.run),
            ("kg", kg_eval.run), ("shapley", shapley.run), ("feedback_sim", feedback_sim.run),
            ("monitoring", monitoring.run), ("importance", importance.run), ("model_card", model_card.run)]


def headline(folder):
    out = {}
    p = folder / "rq1_core.json"
    if p.exists():
        d = json.loads(p.read_text())
        out.update({"W37 ROC-AUC": d["roc_auc"]["value"], "W37 PR-AUC": d["pr_auc"]["value"],
                    "W37 fleet PR-AUC": d["pr_auc"].get("fleet_value"),
                    "W37 P@25": d["precision_at_k"]["25"]["precision"]})
    p = folder / "backtest.json"
    if p.exists():
        for s in json.loads(p.read_text())["summary"]:
            if s["group"] == "new" and s["scale"] == "fleet":
                out[f"Backtest {s['backtest']} fleet ROC-AUC"] = s["roc_auc"]
    return out


def changelog(old_dir=OLD, title="400 -> 2,000 trees (P12 / M0)", reason=(
        "retraining noise (dropping 3 of 6,671 rows moved fleet ROC-AUC by up to 0.014) came from the Extra Trees "
        "random splits; 2,000 trees cut the retrain-noise SD from 0.005 to 0.002 with the same mean AUC.")):
    old, new = headline(old_dir), headline(RES)
    rows = [f"| {k} | {old[k]:.4f} | {new[k]:.4f} | {new[k] - old[k]:+.4f} |" for k in old
            if k in new and old[k] is not None and new[k] is not None]
    text = (f"\n## {datetime.now():%Y-%m-%d} - {title}\n\nReason: {reason} Old values kept in "
            f"`{old_dir.relative_to(C.ROOT)}/`.\n\n"
            "| Number | Before | After | Change |\n|---|---:|---:|---:|\n" + "\n".join(rows) + "\n")
    path = C.ROOT / "outputs" / "RESULTS_CHANGELOG.md"
    path.write_text(path.read_text() + text if path.exists() else text, encoding="utf-8")
    print(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--changelog", action="store_true")
    ap.add_argument("--baseline", default="", help="Results folder to compare with (default results_400trees).")
    ap.add_argument("--title", default="")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    only = set(filter(None, a.only.split(",")))
    lines = [f"# regenerate {datetime.now().isoformat(timespec='seconds')} "
             f"(trees={C.PREDICTOR['params'].get('clf__n_estimators')})"]
    failed = []
    for name, fn in steps():
        if only and name not in only:
            continue
        t0 = time.time()
        try:
            fn(log=lambda *x, **k: None)
            msg = f"OK    {name:<15} {time.time() - t0:7.0f}s"
        except Exception:   # keep going: one broken report must not block the rest
            msg = f"FAIL  {name:<15} {time.time() - t0:7.0f}s\n{traceback.format_exc()}"
            failed.append(name)
        print(msg, flush=True)
        lines.append(msg)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if a.changelog:
        kw = {k: v for k, v in (("title", a.title), ("reason", a.reason)) if v}
        changelog(C.THESIS_OUT / a.baseline if a.baseline else OLD, **kw)
    if failed:
        sys.exit(f"{len(failed)} report(s) failed: {', '.join(failed)} (see {LOG.name})")


if __name__ == "__main__":
    main()
