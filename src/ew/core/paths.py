"""Path resolution module for Orion Early Warning.

Enforces Rule 8: Every output path in the project is built by ew.core.paths from (contest, run_id).
No script or module is permitted to hardcode or independently construct output paths.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).resolve().parents[3]

RESULTS_ROOT_ENV = "EW_RESULTS_ROOT"
ROOT_ENV = "EW_ROOT"       # AG8: one variable that moves data/, results/, models/, reports/ and the generated docs under a temporary root (tests only)


def _temp_root() -> Optional[Path]:
    override = os.environ.get(ROOT_ENV)
    return Path(override) if override else None


def _results_base() -> Path:
    """Return the results folder; EW_RESULTS_ROOT (or EW_ROOT/results) redirects it (tests and subprocesses only)."""
    override = os.environ.get(RESULTS_ROOT_ENV)
    if override:
        return Path(override)
    t = _temp_root()
    return t / "results" if t else _ROOT / "results"


def get_root() -> Path:
    """Return the absolute path to the project root directory."""
    return _ROOT


def get_results_dir(contest: Optional[str] = None) -> Path:
    """Return results/ or results/<contest>/."""
    if contest:
        return _results_base() / contest
    return _results_base()


def get_rows_path(contest: str) -> Path:
    """Return results/<contest>/rows.parquet."""
    return get_results_dir(contest) / "rows.parquet"


def get_rows_parts_dir(contest: str) -> Path:
    """Return results/<contest>/_rows/ directory where atomic row entries are written."""
    return get_results_dir(contest) / "_rows"


def get_row_part_path(contest: str, job_key: str) -> Path:
    """Return results/<contest>/_rows/<job_key>.json."""
    return get_rows_parts_dir(contest) / f"{job_key}.json"


def get_winner_path(contest: str, scale: str = "full") -> Path:
    """Return winner JSON path based on scale.

    Parameters
    ----------
    contest : str
        Name of the contest.
    scale : str
        One of 'smoke', 'dev', 'full'.
        'full' produces winner.json.
        'smoke' produces winner_smoke.json.
        'dev' produces winner_dev.json.
    """
    scale_lower = scale.lower()
    if scale_lower == "full":
        return get_results_dir(contest) / "winner.json"
    if scale_lower in ("smoke", "dev"):
        return get_results_dir(contest) / f"winner_{scale_lower}.json"
    return get_results_dir(contest) / f"winner_{scale_lower}.json"


def get_report_path(contest: str) -> Path:
    """Return results/<contest>/report.md."""
    return get_results_dir(contest) / "report.md"


def get_predictions_dir(contest: str) -> Path:
    """Return results/<contest>/predictions/."""
    return get_results_dir(contest) / "predictions"


def get_prediction_path(contest: str, job_key: str) -> Path:
    """Return results/<contest>/predictions/<job_key>.parquet."""
    return get_predictions_dir(contest) / f"{job_key}.parquet"


def get_status_path() -> Path:
    """Return results/_status.json."""
    return _results_base() / "_status.json"


def get_runs_dir() -> Path:
    """Return results/_runs/."""
    return _results_base() / "_runs"


def get_run_path(run_id: str) -> Path:
    """Return results/_runs/<run_id>.json."""
    return get_runs_dir() / f"{run_id}.json"


def get_lock_path() -> Path:
    """Return results/_runner.lock."""
    return _results_base() / "_runner.lock"



def get_tables_dir(contest: str) -> Path:
    """Return results/<contest>/tables/ (counts and report tables saved as CSV)."""
    return get_results_dir(contest) / "tables"


def get_table_path(contest: str, name: str) -> Path:
    """Return results/<contest>/tables/<name>.csv."""
    return get_tables_dir(contest) / f"{name}.csv"


# ---- data folders (AG3). EW_DATA_ROOT redirects data/ (fixture tests only); raw is never written. ----
DATA_ROOT_ENV = "EW_DATA_ROOT"


def _data_base() -> Path:
    override = os.environ.get(DATA_ROOT_ENV)
    if override:
        return Path(override)
    t = _temp_root()
    return t / "data" if t else _ROOT / "data"


def get_data_dir() -> Path:
    """Return data/."""
    return _data_base()


def get_raw_dir() -> Path:
    """Return data/raw/ (read only)."""
    return _data_base() / "raw"


def get_fleet_store() -> Path:
    """Return data/store/fleet/ (read only except with --rebuild)."""
    return _data_base() / "store" / "fleet"


def _ticket_store_name() -> str:
    """The folder of the active ticket store under data/store/: `paths.ticket_store` of configs/project.yaml (default `tickets`). A redirected data root (tests, the smoke root that links the real
    store) uses that name only if the folder exists there, else `tickets`: a fabricated test store is always called `tickets`. 28 Oct 2026: the key was added so the store can be switched by
    config; the 25 Oct version was deleted on 28 Oct (step 10h2), so nothing falls back to it on the real data."""
    import yaml
    try:
        with (_ROOT / "configs" / "project.yaml").open(encoding="utf-8") as f:
            name = str((yaml.safe_load(f).get("paths") or {}).get("ticket_store") or "tickets")
    except OSError:
        return "tickets"
    if (os.environ.get(DATA_ROOT_ENV) or _temp_root()) and not (_data_base() / "store" / name).is_dir():
        return "tickets"
    return name


def get_ticket_store() -> Path:
    """Return data/store/<ticket store>/ (read only except with --rebuild); the folder is `tickets` unless configs/project.yaml `paths.ticket_store` names another."""
    return _data_base() / "store" / _ticket_store_name()


def get_build_dir() -> Path:
    """Return data/_build/ (build markers and the data gate)."""
    return _data_base() / "_build"


def get_data_gate_path() -> Path:
    """Return data/_build/data_gate.json."""
    return get_build_dir() / "data_gate.json"


def get_cases_dir() -> Path:
    """Return data/cases/."""
    return _data_base() / "cases"


def get_frame_path(name: str = "R1") -> Path:
    """Return data/cases/frame_<name>.parquet."""
    return get_cases_dir() / f"frame_{name}.parquet"


def get_variants_dir() -> Path:
    """Return data/cases/variants/."""
    return get_cases_dir() / "variants"


def get_variant_dir(frame_hash: str) -> Path:
    """Return data/cases/variants/<frame hash>/."""
    return get_variants_dir() / frame_hash


def get_frame_hashes_path() -> Path:
    """Return data/cases/frame_hashes.json (one frame hash per scale)."""
    return get_cases_dir() / "frame_hashes.json"


def get_freeze_marker() -> Path:
    """Return data/cases/freeze.marker; locked-test and live-check weeks stay unreadable until it exists."""
    return get_cases_dir() / "freeze.marker"


def get_features_dir() -> Path:
    """Return data/features/."""
    return _data_base() / "features"


def get_reports_dir() -> Path:
    """Return reports/ (EW_ROOT/reports in tests)."""
    t = _temp_root()
    return t / "reports" if t else _ROOT / "reports"


def get_eda_dir() -> Path:
    """Return reports/eda/ (redirected under EW_DATA_ROOT or EW_ROOT for tests)."""
    override = os.environ.get(DATA_ROOT_ENV)
    if override:
        return Path(override).parent / "reports" / "eda"
    return get_reports_dir() / "eda"


def get_cleaning_log_path() -> Path:
    """Return data/_build/cleaning_log.csv (never inside data/store/, which is read only)."""
    return get_build_dir() / "cleaning_log.csv"


def get_archive_dir() -> Path:
    """Return _archive/ (read only for old results and configs)."""
    return _ROOT / "_archive"


# ---- AG4: side files and feature caches ----
def get_profile_path(frame_path: Path) -> Path:
    """Side file with the profile codes of a frame: the frame file's name with 'frame' replaced by 'profile'."""
    return frame_path.with_name(frame_path.name.replace("frame", "profile", 1))


def get_addon_cache_dir() -> Path:
    """Return data/features/addons/ (cached add-on group inputs)."""
    return get_features_dir() / "addons"


SCORES_SCOPE_ENV = "EW_SCORES_SCOPE"


def get_detector_scores_dir() -> Path:
    """Return data/features/detector_scores/ (written by AG5, read by the A+B contest). With EW_SCORES_SCOPE=smoke (set by `make smoke`) it is
    data/features/detector_scores/_smoke/, so a smoke run never overwrites the score files of a full-scale run."""
    scope = os.environ.get(SCORES_SCOPE_ENV)
    base = get_features_dir() / "detector_scores"
    return base / f"_{scope}" if scope else base


# ---- AG5 ----
def get_docs_dir() -> Path:
    """Return docs/ (EW_ROOT/docs in tests): the generated documents (RESULTS, STUDIES, DATA_CATALOG) and the build log are written here."""
    t = _temp_root()
    return t / "docs" if t else _ROOT / "docs"


def get_build_log_dir() -> Path:
    """Return docs/build_log/ (run records and the L0 report are written here)."""
    return get_docs_dir() / "build_log"


def get_detector_score_path(contest: str, detector_id: str, fold: str) -> Path:
    """Return data/features/detector_scores/<contest>/<detector id>/<fold>.parquet (the format of ew.predictor.a_plus_b)."""
    return get_detector_scores_dir() / contest / detector_id / f"{fold}.parquet"


def get_detector_ranking_path() -> Path:
    """Return data/features/detector_scores/ranking.json."""
    return get_detector_scores_dir() / "ranking.json"


# ---- AG6 ----
def get_log_availability_path() -> Path:
    """Return results/eda/log_availability_by_label.csv (share of rows with log data by label and week; AG6 decision 2)."""
    return _results_base() / "eda" / "log_availability_by_label.csv"


def get_log_counts_matched_path() -> Path:
    """Return results/eda/log_counts_matched.csv (event-ID count availability by label and week, matched on telemetry coverage)."""
    return _results_base() / "eda" / "log_counts_matched.csv"


def get_log_text_restricted_path() -> Path:
    """Return results/eda/log_text_restricted_checks.csv (share of window days with text by label and week, restricted population)."""
    return _results_base() / "eda" / "log_text_restricted_checks.csv"


def get_log_text_days_path() -> Path:
    """Return data/features/log_events/text_days.parquet (pc_key, day, text rows per PC-day of the three pulls not selected by tickets)."""
    return get_features_dir() / "log_events" / "text_days.parquet"


def get_log_flags_path(frame_name: str = "R1") -> Path:
    """Return data/features/log_availability/flags_<frame>.parquet (per-row availability flags, cached)."""
    return get_features_dir() / "log_availability" / f"flags_{frame_name}.parquet"


def get_ticket_embeddings_dir() -> Path:
    """Return data/features/ticket_embeddings/ (shards of embeddings computed here; the saved file is read from the archive)."""
    return get_features_dir() / "ticket_embeddings"


def get_qdrant_dir(name: str = "tickets") -> Path:
    """Return data/features/qdrant/<name>/ (embedded Qdrant storage; rebuilt, never edited)."""
    return get_features_dir() / "qdrant" / name


def get_kg_dir(scale: str = "full") -> Path:
    """Return results/kg/ (the graph of each fold, patterns, kg_cases, factor tests, rows, winner, report); other scales write to results/kg/_<scale>/."""
    base = get_results_dir("kg")
    return base if scale == "full" else base / f"_{scale}"


def get_log_text_matched_path() -> Path:
    """Return results/eda/log_text_matched.csv (label gap of the share of window days with text after matching on the exact number of text days)."""
    return _results_base() / "eda" / "log_text_matched.csv"


def get_log_text_matched_rows_path() -> Path:
    """Return data/features/log_events/matched_rows.parquet (pc_key, ref_day of the rows kept by the matching)."""
    return get_features_dir() / "log_events" / "matched_rows.parquet"


def get_log_counts_sensitivity_path(scale: str = "full") -> Path:
    """Return results/eda/log_counts_sensitivity.csv (count-detector contest on all rows and on rows with counts only); other scales get a suffix."""
    return _results_base() / "eda" / ("log_counts_sensitivity.csv" if scale == "full" else f"log_counts_sensitivity_{scale}.csv")


# ---- AG7: the runner commands ----
def get_progress_path() -> Path:
    """Return results/_progress.json (per contest: state, scale, stage, times; written by the orchestrator, read by `make status`)."""
    return _results_base() / "_progress.json"


def get_plan_path() -> Path:
    """Return results/_plan.json (the timing probe and the estimates of `make plan`)."""
    return _results_base() / "_plan.json"


def get_audit_path() -> Path:
    """Return results/_audit.json (what `make audit` found)."""
    return _results_base() / "_audit.json"


def get_smoke_path() -> Path:
    """Return results/_smoke.json (the timing and the counts of the last `make smoke`)."""
    return _results_base() / "_smoke.json"


def get_trim_path() -> Path:
    """Return results/_trim.json (settings moved from Tier 1 to Tier 2 by the trimming order of `make plan`; applied by `make run`)."""
    return _results_base() / "_trim.json"


# ---- AG8: probe-row audit, checks of the stored rows ----
def get_probe_audit_path() -> Path:
    """Return results/eda/probe_rows_audit.csv (every stored row the accidental full-data timing probe created; AG8 decision 1, OQ-57)."""
    return _results_base() / "eda" / "probe_rows_audit.csv"


def get_ag8_counts_dir() -> Path:
    """Return docs/build_log/AG8_counts/ (the CSVs behind the checks in docs/build_log/AG8.md)."""
    return get_build_log_dir() / "AG8_counts"


# ---- AG8: freeze, models, locked test, variants, report ----
FOLDERS_GUARDED = ("results", "data", "models", "reports", "docs")


def get_models_dir(scale: str = "full") -> Path:
    """Return models/ (EW_ROOT/models in tests); a smoke or dev freeze writes to models/_<scale>/ so it can never replace a full-scale model."""
    t = _temp_root()
    base = t / "models" if t else _ROOT / "models"
    return base if scale == "full" else base / f"_{scale}"


def get_model_dir(variant: str, scale: str = "full") -> Path:
    """Return models/<variant>/ with "+" written as "_plus_" (A+B -> a_plus_b folder name: models/A_plus_B/)."""
    return get_models_dir(scale) / variant.replace("+", "_plus_")


def get_model_path(variant: str, scale: str = "full") -> Path:
    """Return models/<variant>/model.joblib."""
    return get_model_dir(variant, scale) / "model.joblib"


def get_model_manifest_path(variant: str, scale: str = "full") -> Path:
    """Return models/<variant>/manifest.json (sha256 of the model file and of what it was fitted on)."""
    return get_model_dir(variant, scale) / "manifest.json"


def get_models_manifest_path(scale: str = "full") -> Path:
    """Return models/MANIFEST.sha256 (one line per frozen file: sha256 and relative path)."""
    return get_models_dir(scale) / "MANIFEST.sha256"


def get_freeze_record_path(scale: str = "full") -> Path:
    """Return models/freeze_record.json (what the freeze fitted: settings, rows, seconds, memory, hashes, packages, status of each variant)."""
    return get_models_dir(scale) / "freeze_record.json"


def get_freeze_dir(scale: str = "full") -> Path:
    """Return results/freeze/ (one G6 check CSV per freeze attempt, refused or not); other scales write to results/freeze/_<scale>/."""
    base = get_results_dir("freeze")
    return base if scale == "full" else base / f"_{scale}"


def get_variants_winner_path(scale: str = "full") -> Path:
    """Return results/variants/winner.json (the served variant); other scales write winner_<scale>.json."""
    return get_results_dir("variants") / ("winner.json" if scale == "full" else f"winner_{scale}.json")


def get_locked_dir(scale: str = "full") -> Path:
    """Return results/locked_test/ (rows, predictions and the once-only markers of the locked test and live check); other scales write to results/locked_test/_<scale>/."""
    base = get_results_dir("locked_test")
    return base if scale == "full" else base / f"_{scale}"


def get_locked_marker(which: str, scale: str = "full") -> Path:
    """Return results/locked_test/scored_<which>.marker (which = test or live): written when that set has been scored; a second call refuses."""
    return get_locked_dir(scale) / f"scored_{which}.marker"


def get_locked_file(name: str, scale: str = "full") -> Path:
    """Return results/locked_test/<name> (the generated text, the summary and the failure notes of the locked test and the live check); other scales use results/locked_test/_<scale>/."""
    return get_locked_dir(scale) / name


def get_locked_store_name(scale: str = "full") -> str:
    """Return the contest name the locked-test rows are stored under: `locked_test`, or `locked_test/_<scale>` for another scale (it matches get_locked_dir)."""
    return "locked_test" if scale == "full" else f"locked_test/_{scale}"


def get_locked_frame_path(which: str, scale: str = "full") -> Path:
    """Return data/cases/locked_<which>.parquet (the rows of the locked test or live check: inputs, label, weight; written once by `score-locked`); other scales get a suffix."""
    return get_cases_dir() / (f"locked_{which}.parquet" if scale == "full" else f"locked_{which}_{scale}.parquet")


def get_locked_counts_path(which: str, scale: str = "full") -> Path:
    """Return data/cases/locked_<which>_counts.csv (the counts behind the locked rows: PCs, days, cases, healthy rows kept, dropped rows by reason)."""
    return get_cases_dir() / (f"locked_{which}_counts.csv" if scale == "full" else f"locked_{which}_counts_{scale}.csv")


def get_report_dir(scale: str = "full") -> Path:
    """Return reports/ for the full scale; a smoke or dev report (a temporary root only) goes to reports/_<scale>/ so it can never mix with the real one."""
    base = get_reports_dir()
    return base if scale == "full" else base / f"_{scale}"


def get_report_manifest_path(scale: str = "full") -> Path:
    """Return reports/report_manifest.csv (every table and figure `make report` wrote or could not build, with its files and status)."""
    return get_report_dir(scale) / "report_manifest.csv"


def get_report_check_path(scale: str = "full") -> Path:
    """Return reports/g7_check.csv (gate G7 of the last `make report`: one line per check of every sidecar entry; a failed check names the table, row, column and reason)."""
    return get_report_dir(scale) / "g7_check.csv"


def get_privacy_scan_path() -> Path:
    """Return reports/privacy_scan.csv (the counts of the privacy scan of reports/ and docs/: files scanned and findings per kind; never the findings' text)."""
    return get_reports_dir() / "privacy_scan.csv"


def get_privacy_scan_files_path() -> Path:
    """Return reports/privacy_scan_files.csv (one line per file and kind with findings: the file, the kind and the count; never a value)."""
    return get_reports_dir() / "privacy_scan_files.csv"


def get_report_tables_dir(scale: str = "full") -> Path:
    """Return reports/tables/ (one CSV per table, each with a sidecar `<table>.keys.csv` naming the result rows behind every number)."""
    return get_report_dir(scale) / "tables"


def get_report_figures_dir(scale: str = "full") -> Path:
    """Return reports/figures/ (one PNG per figure, each with a data CSV and a sidecar `<figure>.keys.csv` naming the result rows behind every number it draws)."""
    return get_report_dir(scale) / "figures"


def get_report_table_path(table_id: str, scale: str = "full") -> Path:
    """Return reports/tables/<table id>.csv."""
    return get_report_tables_dir(scale) / f"{table_id}.csv"


def get_report_table_keys_path(table_id: str, scale: str = "full") -> Path:
    """Return reports/tables/<table id>.keys.csv (the sidecar: result rows behind every number of the table)."""
    return get_report_tables_dir(scale) / f"{table_id}.keys.csv"


def get_report_figure_path(figure_id: str, scale: str = "full") -> Path:
    """Return reports/figures/<figure id>.png."""
    return get_report_figures_dir(scale) / f"{figure_id}.png"


def get_report_figure_data_path(figure_id: str, scale: str = "full") -> Path:
    """Return reports/figures/<figure id>.csv (the numbers the figure draws; the figure is drawn from this saved file)."""
    return get_report_figures_dir(scale) / f"{figure_id}.csv"


def get_report_figure_keys_path(figure_id: str, scale: str = "full") -> Path:
    """Return reports/figures/<figure id>.keys.csv (the sidecar: result rows behind every number the figure draws)."""
    return get_report_figures_dir(scale) / f"{figure_id}.keys.csv"


def get_results_doc_path(scale: str = "full") -> Path:
    """Return docs/RESULTS.md (generated by `make report`); a smoke or dev report writes docs/_<scale>/RESULTS.md on a temporary root."""
    return get_docs_dir() / "RESULTS.md" if scale == "full" else get_docs_dir() / f"_{scale}" / "RESULTS.md"


def get_studies_doc_path(scale: str = "full") -> Path:
    """Return docs/STUDIES.md (generated by `python -m ew docs` from the contest YAMLs and the winner files); a smoke or dev scale writes docs/_<scale>/STUDIES.md on a temporary root."""
    return get_docs_dir() / "STUDIES.md" if scale == "full" else get_docs_dir() / f"_{scale}" / "STUDIES.md"


def get_studies_keys_path(scale: str = "full") -> Path:
    """Return docs/STUDIES.keys.csv (beside STUDIES.md: every number of the document with the winner file and pointer it was read from)."""
    return get_studies_doc_path(scale).with_name("STUDIES.keys.csv")


def get_studies_index_path(scale: str = "full") -> Path:
    """Return docs/STUDIES.index.csv (beside STUDIES.md: one line per study with its status, source file, reader and number of recorded numbers)."""
    return get_studies_doc_path(scale).with_name("STUDIES.index.csv")


def get_data_catalog_path() -> Path:
    """Return docs/DATA_CATALOG.md (generated by `python -m ew docs` from the schemas of the stores; docs/reference/DATA_CATALOG.md is the older record and is left alone)."""
    return get_docs_dir() / "DATA_CATALOG.md"


def get_data_catalog_columns_path() -> Path:
    """Return docs/data_catalog_columns.csv (beside DATA_CATALOG.md: one line per table and column with its type, rows, filled rows and share filled; the markdown is built from it)."""
    return get_docs_dir() / "data_catalog_columns.csv"


def get_data_catalog_tables_path() -> Path:
    """Return docs/data_catalog_tables.csv (beside DATA_CATALOG.md: one line per table with its files, weeks, rows and columns; the markdown is built from it)."""
    return get_docs_dir() / "data_catalog_tables.csv"


def get_docs_file(name: str) -> Path:
    """Return docs/<name> (README.md is at the project root: use get_root())."""
    return get_docs_dir() / name
