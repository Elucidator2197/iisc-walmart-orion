"""Command line of Issue B: python -m ew.issue_b <population|inventory|frame|gate|run|measure|report|audit>. No command here runs freeze or score-locked or scores W37-W41."""

from __future__ import annotations

import sys
import time
import traceback

from ew.core.privacy import scrub_text
from ew.issue_b import logs


def main(argv=None) -> None:
    """Run one step; every step logs to results/_runs/logs/issue_b.log."""
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else ""
    logs.log(scrub_text(f"command: {' '.join(['python -m ew.issue_b'] + argv)}"))
    if cmd in ("doc", "charts", "audit", "inventory", "gate"):        # report-writing steps need no disk: warn, do not stop
        if logs.free_gb() < 15.0:
            logs.log(f"WARNING: free disk {logs.free_gb():.1f} GB is under 15 GB; this step writes only small files")
    else:
        logs.check_disk(cmd)
    if cmd == "population":
        from ew.issue_b import population
        p, st = population.build(log=logs.log)
        try:
            chk = population.check_against_eda(p, st)
        except RuntimeError as exc:
            logs.stop(str(exc))
        population.save(p, st, chk)
        logs.log(f"population: {st}; weekly issue counts equal to T3a: {int(chk['equal'].sum())} of {len(chk)}")
    elif cmd == "inventory":
        from ew.issue_b import inventory
        logs.log(f"inventory written: {inventory.write()}")
    elif cmd == "frame":
        from ew.issue_b import frame, frame_docs, population
        import duckdb
        from ew.core import paths
        tmp = paths.get_results_dir("issue_b") / "_tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect()
        con.execute(f"SET memory_limit='14GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='6GB'")
        p = population.load()
        rows, stats = frame.build_rows(p, con, log=logs.log)
        logs.log(f"rows built: {len(rows)}; per block {rows.groupby('block').size().to_dict()}")
        raw, std, cov = frame.build_inputs(rows, con, log=logs.log)
        table = frame.input_table(rows, raw)
        logs.log(f"input columns: {len(table)}; kept {int((table['decision'] == 'kept').sum())}; dropped {int((table['decision'] == 'dropped').sum())}")
        rec = frame.save(rows, raw, std, table, stats, cov)
        frame_docs.write_inputs()
        frame_docs.write_split(rec)
        g = frame_docs.write_gate()
        logs.log("frame saved; hashes " + str({k: v[:12] for k, v in rec["frame_hash"].items()}))
        logs.log("gate written; positives (after purge) per issue and block:\n" + g[g["block"] != "live"].pivot(index="issue", columns="block", values="positive_rows_after_purge").to_string())
    elif cmd == "gate":
        from ew.issue_b import frame_docs
        g = frame_docs.write_gate()
        logs.log("gate rewritten")
    elif cmd == "run":
        run_contest()
    elif cmd == "measure":
        from ew.issue_b import report
        res = report.run_measures(log=logs.log)
        logs.log("measures written to reports/issue_b/")
        logs.log("best setting per algorithm:\n" + res["best"][["algorithm", "setting", "top3_right_issue_rate", "top1_right_issue_rate", "hours_saved_share"]].to_string())
    elif cmd == "charts":
        from ew.issue_b import report
        report.redraw()
        logs.log("charts redrawn from the saved tables")
    elif cmd == "doc":
        from ew.issue_b import build_doc
        texts = [open(a, encoding="utf-8").read().strip() if a != "-" else "" for a in argv[1:4]] + ["", "", ""]
        logs.log(f"build document written: {build_doc.write(*texts[:3])}")
    elif cmd == "audit":
        from ew.issue_b import audit
        rec = audit.run()
        logs.log(f"audit: {rec}")
    else:
        logs.stop(f"unknown or not yet built command '{cmd}'")


def run_contest() -> None:
    """Run every setting of the contest for the four frame variants (input set x scaling), one job at a time; resumes where it stopped."""
    from ew.contest.grid import expand_grid
    from ew.contest.runner import ContestRunner
    from ew.core import config
    from ew.issue_b.candidate import IssueBCandidate
    from ew.issue_b.provider import IssueBProvider
    cfg = config.load_contest_config("issue_b")
    cands = {c["name"]: IssueBCandidate(c["family"], int(c.get("simplicity_rank", 1))) for c in cfg["candidates"]}
    runner = ContestRunner("issue_b", IssueBProvider(), cands, config.load_project_config(), cfg, run_id=time.strftime("issue_b_%Y%m%d_%H%M%S"))
    rank = {"xgboost": 0, "random_forest": 1, "logistic_regression": 2}       # the slow linear fits run last in each pass; job keys do not depend on the order
    settings = sorted([s for s in expand_grid(cfg) if s.tier <= 1], key=lambda s: rank[s.candidate_name])
    for scaling in cfg["frame_variant"]["scalings"]:
        for input_set in cfg["frame_variant"]["input_sets"]:
            variant = {"input_set": input_set, "scaling": scaling}
            logs.log(f"run variant {variant}: {len(settings)} jobs")
            stats = runner.run_jobs(settings, "dev", 1, variant=variant)
            logs.log(f"variant {variant} done: {stats}")
            if stats["stopped"]:
                logs.stop(f"the runner stopped: {runner.stop_reason}")
            if stats["failed"]:
                logs.log(f"WARNING: {stats['failed']} failed job(s) in variant {variant}; read their stored rows")
    rows = runner.store.compact()
    logs.log(f"rows stored: {len(rows)}; by status {rows['status'].value_counts().to_dict()}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        logs.log("FAILED with an unexpected error:\n" + traceback.format_exc())
        logs.stop("a job failed for a reason not foreseen by the build; stopped for review")
