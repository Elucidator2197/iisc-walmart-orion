"""Entry point for `python -m ew <command>`.

Every command is built: setup, env, snapshot, run, smoke, plan, status, doctor, audit, probe-audit, freeze, score-locked, report, privacy-scan and docs. A command named in
`_NOT_BUILT` (none now) would print 'not built yet (built in AGn)' and exit with code 2 until the relevant prompt implements it.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import os
import shutil
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]          # project root (orion/)
SNAPSHOT_DIR_ENV = "EW_SNAPSHOT_DIR"                  # folder that holds the snapshots instead of _snapshots/ (the snapshot test sets it; `make snapshot` never does)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_NOT_BUILT: dict[str, str] = {}          # command -> the prompt that builds it; empty since AG8 built the last command (report)


def _stub(cmd: str) -> None:
    ag = _NOT_BUILT.get(cmd, "a future AG")
    print(f"not built yet (built in {ag})", file=sys.stderr)
    sys.exit(2)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# env command
# ---------------------------------------------------------------------------

def cmd_env(_args: argparse.Namespace) -> None:
    """Print package versions; used by make setup."""
    import importlib
    pkgs = [
        ("numpy",               "numpy"),
        ("pandas",              "pandas"),
        ("pyarrow",             "pyarrow"),
        ("scipy",               "scipy"),
        ("scikit-learn",        "sklearn"),
        ("lightgbm",            "lightgbm"),
        ("xgboost",             "xgboost"),
        ("torch",               "torch"),
        ("qdrant-client",       "qdrant_client"),
        ("sentence-transformers","sentence_transformers"),
        ("drain3",              "drain3"),
        ("networkx",            "networkx"),
        ("pyyaml",              "yaml"),
        ("psutil",              "psutil"),
        ("joblib",              "joblib"),
        ("matplotlib",          "matplotlib"),
        ("shap",                "shap"),
        ("streamlit",           "streamlit"),
        ("tornado",             "tornado"),
        ("lifelines",           "lifelines"),
        ("tsfresh",             "tsfresh"),
        ("pytest",              "pytest"),
    ]
    missing: list[str] = []
    for pkg_name, import_name in pkgs:
        try:
            m = importlib.import_module(import_name)
            try:
                ver = importlib.metadata.version(pkg_name)
            except Exception:
                ver = getattr(m, "__version__", "?")
            if import_name == "torch":
                import torch
                mps = torch.backends.mps.is_available()
                print(f"  {pkg_name:30s} ok  {ver}  (MPS={mps})")
            else:
                print(f"  {pkg_name:30s} ok  {ver}")
        except ImportError:
            print(f"  {pkg_name:30s} MISSING")
            missing.append(pkg_name)
    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("See docs/OPEN_QUESTIONS.md. Do not install anything.")


# ---------------------------------------------------------------------------
# setup command
# ---------------------------------------------------------------------------

def cmd_setup(args: argparse.Namespace) -> None:
    """Run environment check and unit tests; implements `make setup`."""
    print("=== Orion Early Warning: Environment Check ===")
    cmd_env(args)
    print("\n=== Orion Early Warning: Unit Tests ===")
    import pytest
    code = pytest.main(["-q", "tests/unit"])
    if code != 0:
        sys.exit(code)


# ---------------------------------------------------------------------------
# snapshot command
# ---------------------------------------------------------------------------

def cmd_snapshot(args: argparse.Namespace) -> None:
    """Copy src/, configs/, tests/, Makefile, README.md, docs/PLAN.md,
    docs/DECISIONS.md into _snapshots/<YYYY-MM-DD_HHMM>_<NAME>/.
    Writes a sha256 manifest.  Refuses if the folder exists."""
    name = args.name.strip().replace(" ", "_")
    ts = time.strftime("%Y-%m-%d_%H%M")
    base = Path(os.environ[SNAPSHOT_DIR_ENV]) if os.environ.get(SNAPSHOT_DIR_ENV) else _ROOT / "_snapshots"          # the variable is for tests: they snapshot into a temporary folder
    snap_dir = base / f"{ts}_{name}"
    if snap_dir.exists():
        print(f"ERROR: snapshot folder already exists: {snap_dir}", file=sys.stderr)
        sys.exit(1)
    snap_dir.mkdir(parents=True)

    # Directories and files to copy
    dirs_to_copy = ["src", "configs", "tests"]
    files_to_copy = [
        "Makefile",
        "README.md",
        "docs/PLAN.md",
        "docs/DECISIONS.md",
    ]

    manifest_lines: list[str] = []

    def _copy_tree(src: Path, dst: Path) -> None:
        for item in src.rglob("*"):
            if "__pycache__" in item.parts:
                continue
            rel = item.relative_to(src.parent)
            target = dst / rel
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(item), str(target))
                digest = _sha256_file(target)
                manifest_lines.append(f"{digest}  {target.relative_to(snap_dir)}")

    for d in dirs_to_copy:
        src_path = _ROOT / d
        if src_path.exists():
            _copy_tree(src_path, snap_dir)
        else:
            print(f"  (skip missing dir: {d})")

    for f in files_to_copy:
        src_path = _ROOT / f
        if src_path.exists():
            dst_path = snap_dir / f
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src_path), str(dst_path))
            digest = _sha256_file(dst_path)
            manifest_lines.append(f"{digest}  {dst_path.relative_to(snap_dir)}")
        else:
            print(f"  (skip missing file: {f})")

    manifest_path = snap_dir / "MANIFEST.sha256"
    manifest_path.write_text("\n".join(sorted(manifest_lines)) + "\n")
    print(f"Snapshot written: {snap_dir}")
    print(f"Files: {len(manifest_lines)}  manifest: {manifest_path.name}")


# ---------------------------------------------------------------------------
# run data
# ---------------------------------------------------------------------------

def cmd_run_data(args: argparse.Namespace) -> None:
    """`ew run data --gate`: completeness check, cleaning log, EDA and data_gate.json (D1 to D6)."""
    from ew.data import gate
    from ew.orchestrate import guard
    guard.require_temp_root("run data")             # a test never runs the data gate on the real data (AG8 decision 3)
    if args.rebuild:
        print("ERROR: --rebuild is refused: the 25 Oct stores are final and AG3 does not rebuild them", file=sys.stderr)
        sys.exit(1)
    if not args.gate:
        print("usage: python -m ew run data --gate", file=sys.stderr)
        sys.exit(2)
    rec = gate.run_gate(recompute=not args.reuse_checks)
    for k, v in rec["steps"].items():
        print(f"  {k}: {'pass' if v['passed'] else 'FAIL'}")
    print("data gate:", "PASSED" if rec["passed"] else "FAILED", "->", gate.paths.get_data_gate_path())
    sys.exit(0 if rec["passed"] else 1)


# ---------------------------------------------------------------------------
# AG7 commands: smoke, plan, run, status, doctor, audit
# ---------------------------------------------------------------------------

def cmd_smoke(args: argparse.Namespace) -> None:
    """`make smoke`: every contest on the 1% slice (gate G4)."""
    from ew.orchestrate import smoke
    rec = smoke.run(only=args.only or None)
    print(f"smoke: {rec['seconds']} s ({'within' if rec['within_limit'] else 'OVER'} the {rec['limit_minutes']}-minute limit); failed: {rec['failed'] or 'none'}")
    print(f"results: results/<contest>/ and results/_smoke.json")
    sys.exit(0 if not rec["failed"] and rec["within_limit"] else 1)


def cmd_plan(args: argparse.Namespace) -> None:
    from ew.orchestrate import plan
    rec = plan.run(only=args.only or None)
    print(plan.render(rec))
    print("plan written to results/_plan.json")


def _fold_names(text: str) -> list:
    """'W37,W39' or '2026-W37,2026-W39' -> ['2026-W37', '2026-W39']."""
    return [f if f.startswith("20") else f"2026-{f}" for f in (x.strip() for x in text.split(",")) if f]


def cmd_run_round(args: argparse.Namespace) -> None:
    """`ew run --stage R0..R4 [--scale] [--folds] [--train-weeks] [--survivors] [--only]`: one round (make round0 .. round4). No time limit."""
    from ew.rounds import run as rounds_run
    from ew.rounds import spec as rounds_spec
    if args.survivors:
        print("note: --survivors FILE runs only the settings listed there; a round target finds its own file in results/<contest>/", file=sys.stderr)
    folds = _fold_names(args.folds) if args.folds else None
    if args.survivors:
        import dataclasses
        spec = dataclasses.replace(rounds_spec.for_round(args.round_stage, k=args.train_weeks if args.round_stage == "R1" else None, scale=args.scale, folds=folds,
                                                         train_weeks=args.train_weeks), survivors=args.survivors)
        from ew.rounds import context, recipes
        from ew.orchestrate import guard
        guard.require_temp_root(f"round {args.round_stage}")
        out = {}
        for name in args.only or []:
            with context.activate(spec):
                out[name] = recipes.run_contest(name, spec, print)
        print(out)
        sys.exit(0)
    if args.dry_run:
        rounds_run.plan_only(args.round_stage, k=args.train_weeks if args.round_stage == "R1" else None, scale=args.scale, folds=folds, train_weeks=args.train_weeks, only=args.only or None)
        sys.exit(0)
    rec = rounds_run.run_round(args.round_stage, scale=args.scale, folds=folds, train_weeks=args.train_weeks, only=args.only or None)
    failed = [k for k, v in rec.get("contests", {}).items() if v.get("state") == "failed"]
    stopped = bool(rec.get("stopped")) or any(v.get("state") == "stopped" for v in rec.get("contests", {}).values())
    print(f"{args.round_stage}: {rec.get('label')}; failed: {failed or 'none'}" + ("; STOPPED, see above" if stopped else ""))
    sys.exit(1 if failed or stopped else 0)


def cmd_screen(args: argparse.Namespace) -> None:
    """`ew screen --from-stage R1|R2 [--contest C ...] [--keep-fraction F] [--margin M]`: write results/<contest>/survivors_<stage>.json (make screen1, make screen2)."""
    from ew.rounds import plan as rounds_plan
    from ew.rounds import run as rounds_run
    from ew.rounds import screen as rounds_screen
    from ew.rounds import spec as rounds_spec
    r = rounds_spec.cfg()["rounds"][args.from_stage]
    kf = float(args.keep_fraction if args.keep_fraction is not None else r["keep_fraction"])
    mg = float(args.margin if args.margin is not None else r["margin"])
    if not args.contest:
        rounds_run.screen_round(args.from_stage)
        return
    for name in args.contest:
        prev = rounds_plan.input_file(name, args.from_stage)
        body = rounds_screen.screen(name, args.from_stage, kf, mg, str(prev) if prev is not None and prev.is_file() else None)
        print(f"screen {args.from_stage} {name}: entered {body['counts']['entered']}, advanced {body['counts']['advanced']}, dropped {body['counts']['dropped']}")


def cmd_run(args: argparse.Namespace) -> None:
    """`make run TIER=1|2`: everything in run_order, unattended, resumable. Wrapped in caffeinate by the Makefile target."""
    if args.round_stage:
        return cmd_run_round(args)
    if args.scale or args.folds or args.train_weeks or args.survivors:
        print("refused: --scale, --folds, --train-weeks and --survivors need --stage R0..R4 (a partial run must never write into the tables the selector reads)", file=sys.stderr)
        sys.exit(2)
    from ew.orchestrate import run_all
    rec = run_all.run(tier=args.tier, only=args.only or None)
    print(run_all.render(rec))
    sys.exit(0 if rec["audit_ok"] and not rec["failed"] else 1)


def cmd_status(_args: argparse.Namespace) -> None:
    from ew.orchestrate import status
    print(status.render(status.collect()))


def cmd_doctor(_args: argparse.Namespace) -> None:
    from ew.orchestrate import doctor
    rec = doctor.collect()
    print(doctor.render(rec))
    sys.exit(0 if not rec["problems"] else 1)


def cmd_audit(args: argparse.Namespace) -> None:
    from ew.orchestrate import audit
    rec = audit.run(only=args.only or None)
    print(audit.render(rec))
    sys.exit(0 if rec["ok"] else 1)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(prog="ew", description="Orion Early Warning runner")
    sub = parser.add_subparsers(dest="command")

    # setup / env
    sub.add_parser("setup", help="Run environment check and unit tests")
    sub.add_parser("env", help="Print package versions")

    # snapshot
    snap = sub.add_parser("snapshot", help="Dated copy of src/, configs/, tests/")
    snap.add_argument("--name", required=True, help="Short label for this snapshot")

    # run
    run_p = sub.add_parser("run", help="Run a contest stage (not built yet)")
    run_p.add_argument("stage", nargs="?", help="Stage name")
    run_p.add_argument("--gate", action="store_true")
    run_p.add_argument("--rebuild", action="store_true", help="rebuild the 25 Oct stores (refused; AG3 never uses it)")
    run_p.add_argument("--reuse-checks", action="store_true", help="data gate: reuse the saved completeness-check tables")
    run_p.add_argument("--tier", type=int, default=1)
    run_p.add_argument("--only", nargs="*", default=None, help="run only these contests of run_order")
    run_p.add_argument("--stage", dest="round_stage", default=None, choices=["R0", "R1", "R2", "R3", "R4"],
                       help="run one round of the round design (docs/PLAN.md section 12) instead of the plain tiers; every row carries the round")
    run_p.add_argument("--scale", default=None, choices=["dev", "full"], help="with --stage: the scale (default: the round's)")
    run_p.add_argument("--folds", default=None, help="with --stage: validation folds, e.g. W37,W39 (default: the round's)")
    run_p.add_argument("--train-weeks", dest="train_weeks", type=int, default=None, help="with --stage: train on the K most recent weeks before each fold (default: all)")
    run_p.add_argument("--dry-run", dest="dry_run", action="store_true", help="with --stage: print the plan of the round and run nothing (make roundN DRY=1)")
    run_p.add_argument("--survivors", default=None, help="with --stage and --only: run only the settings listed as advanced in this survivors file")
    sc_p = sub.add_parser("screen", help="Who moves on from a screening round: results/<contest>/survivors_<stage>.json")
    sc_p.add_argument("--from-stage", dest="from_stage", required=True, choices=["R1", "R2"])
    sc_p.add_argument("--contest", nargs="*", default=None, help="these contests (default: every contest of the round)")
    sc_p.add_argument("--keep-fraction", dest="keep_fraction", type=float, default=None, help="per family: the top share that moves on (default: configs/rounds.yaml)")
    sc_p.add_argument("--margin", type=float, default=None, help="plus every setting within this of the family's best (default: configs/rounds.yaml)")

    # freeze / score-locked
    fz = sub.add_parser("freeze", help="Gate G6, fit A, B and A+B on W05 to W39, write models/ and the freeze marker")
    fz.add_argument("--scale", default="full", choices=["full", "dev", "smoke"],
                    help="full reads winner.json; smoke and dev read winner_<scale>.json and run only on a temporary root (tests)")
    sl = sub.add_parser("score-locked", help="Score A, B and A+B once on W40 to W41 and once on W42 to W43 (a second call is refused)")
    sl.add_argument("--scale", default="full", choices=["full", "dev", "smoke"],
                    help="full scores the models of the full freeze; smoke and dev score the models frozen at that scale and run only on a temporary root (tests)")

    for cmd, h in (("smoke", "Every contest on the 1 percent slice (gate G4)"), ("plan", "Timing probe and estimated hours"),
                   ("audit", "Check that nothing went unsaved")):
        sp = sub.add_parser(cmd, help=h)
        sp.add_argument("--only", nargs="*", default=None, help="only these contests")
    sub.add_parser("status", help="Read results/_status.json and the stored rows")
    sub.add_parser("doctor", help="List failed and missing runs")
    sub.add_parser("probe-audit", help="List every stored row of the accidental timing probe (results/eda/probe_rows_audit.csv, written once)")
    rp = sub.add_parser("report", help="Build every table and figure from results/ only, with the rows behind every number; run gate G7; write docs/RESULTS.md")
    rp.add_argument("--scale", default="full", choices=["full", "dev", "smoke"],
                    help="full reports the full-scale rows; smoke and dev report those rows and run only on a temporary root (tests)")
    ps = sub.add_parser("privacy-scan", help="Count device names, serial numbers, ticket numbers, personal values, e-mail/IP/MAC addresses, tokens, the login name and absolute paths in reports/ and docs/")
    ps.add_argument("--path", action="append", default=[], help="also scan this file or folder under the project root")
    ps.add_argument("--only-paths", action="store_true", help="scan only the --path arguments, not reports/ and docs/")
    el = sub.add_parser("event-lookup", help="Build data/_build/event_id_lookup.csv from the raw message files (once; refuses to replace it), or --refresh to recompute meaning and group from its stored templates")
    el.add_argument("--coverage", action="store_true", help="add the raw_over_store column to an existing lookup (raw rows of W35 to W37 over the store count of the same event ID on the same PC-days)")
    el.add_argument("--refresh", action="store_true", help="recompute the meaning and group columns from the stored template column and the YAML groups (reads no raw file; the file before is copied to _archive/STEP3B/)")
    dp = sub.add_parser("docs", help="Generate docs/DATA_CATALOG.md (from the schemas of the stores) and docs/STUDIES.md (from the contest YAMLs and the winner files)")
    dp.add_argument("--scale", default="full", choices=["full", "dev", "smoke"],
                    help="full reads winner.json; smoke and dev read winner_<scale>.json and run only on a temporary root (tests)")

    args = parser.parse_args()
    from ew.orchestrate.guard import EXIT_CODE, RealFolderRefused
    try:
        _dispatch(parser, args)
    except RealFolderRefused as exc:                                   # a test called a command on the real folders (AG8 decision 3)
        print(f"refused: {exc}", file=sys.stderr)
        sys.exit(EXIT_CODE)


def _dispatch(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.command is None:
        parser.print_help()
        sys.exit(0)
    elif args.command == "setup":
        cmd_setup(args)
    elif args.command == "env":
        cmd_env(args)
    elif args.command == "snapshot":
        cmd_snapshot(args)
    elif args.command == "run" and args.stage == "data":
        cmd_run_data(args)
    elif args.command == "run":
        cmd_run(args)
    elif args.command == "screen":
        cmd_screen(args)
    elif args.command == "smoke":
        cmd_smoke(args)
    elif args.command == "plan":
        cmd_plan(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "doctor":
        cmd_doctor(args)
    elif args.command == "audit":
        cmd_audit(args)
    elif args.command == "probe-audit":
        from ew.orchestrate import probe_audit
        sys.exit(probe_audit.main())
    elif args.command == "freeze":
        from ew.freeze import command as freeze_command
        sys.exit(freeze_command.run(args.scale))
    elif args.command == "score-locked":
        from ew.freeze import locked_command
        sys.exit(locked_command.run(args.scale))
    elif args.command == "report":
        from ew.report import command as report_command
        sys.exit(report_command.run(args.scale))
    elif args.command == "privacy-scan":
        from ew.evaluation import privacy_scan
        sys.exit(privacy_scan.main(args.path, args.only_paths))
    elif args.command == "event-lookup":
        from ew.detectors.log import event_lookup
        event_lookup.add_coverage() if args.coverage else event_lookup.refresh() if args.refresh else event_lookup.build()
    elif args.command == "docs":
        from ew.report import docs_command
        sys.exit(docs_command.run(args.scale))
    elif args.command in _NOT_BUILT:
        _stub(args.command)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()

