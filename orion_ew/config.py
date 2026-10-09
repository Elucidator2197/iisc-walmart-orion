"""Central configuration: paths, windows, metrics and model parameters.

Defaults below are overridden by artifacts/tuned_params.json when it exists (written by
run_tuning.py), so the pipeline always runs with the settings chosen by the tuning studies.
"""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MONTHLY = DATA / "monthly_pull"
ARTIFACTS = ROOT / "artifacts"

TELEMETRY = ARTIFACTS / "telemetry.parquet"
TELEMETRY_EXTRA = ARTIFACTS / "telemetry_extra.parquet"
DEVICES = ARTIFACTS / "devices.parquet"
INCIDENTS = ARTIFACTS / "incidents.parquet"
TRAINING_SET = ARTIFACTS / "training_set.parquet"
MODEL = ARTIFACTS / "model.joblib"
MODEL_CARD = ARTIFACTS / "model_card.json"
TEXT_MODEL = ARTIFACTS / "text_model.joblib"
GRAPH = ARTIFACTS / "knowledge_graph.pkl"
PATTERNS = ARTIFACTS / "patterns.parquet"
KG_CASES = ARTIFACTS / "kg_cases.parquet"
KG_EDGES = ARTIFACTS / "kg_edges.parquet"
MIN_PATTERN_SUPPORT = 30
ALERTS = ARTIFACTS / "alerts.parquet"
TRIAGE = ARTIFACTS / "triage.parquet"
FEEDBACK = ARTIFACTS / "feedback.jsonl"
RUN_LOG = ARTIFACTS / "run_log.json"
POPULATION = ARTIFACTS / "population.json"
TUNED = ARTIFACTS / "tuned_params.json"
FUSION = ARTIFACTS / "fusion.joblib"
MEMORY = ARTIFACTS / "root_cause_memory.joblib"
MEMORY_CASES = ARTIFACTS / "root_cause_cases.parquet"
TUNING_OUT = ROOT / "outputs" / "tuning"

RANDOM_STATE = 42
LOOKBACK = 30          # days of telemetry history per window
GAP = 3                # window ends this many days before the reference date
LEAD_TIME_GAPS = [1, 3, 7, 14]
LEAD_TIME_WIDTH = 14
RECENT_TICKET_DAYS = 14
MIN_COVERAGE = 7       # min days of telemetry in a window; density is a quality gate, not a feature
ACTIVE_STATES = {"New", "Assigned", "Work in Progress", "Pending", "On Hold"}

METRICS = [
    "perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util", "mem_pressure",
    "disk_pct", "disk_free", "uptime",
    "event_total", "event_netlat", "event_appcrash", "event_mem", "event_netoutage",
    "crash_count",
]
BAD_LOW = {"perf_score", "disk_free"}   # lower is worse; every other metric: higher is worse

METRIC_LABELS = {
    "perf_score": ("Performance score", ""),
    "cpu_util": ("CPU utilization", "%"),
    "cpu_kernel": ("CPU kernel time", "%"),
    "cpu_queue": ("CPU queue length", ""),
    "mem_util": ("Memory utilization", "%"),
    "mem_pressure": ("Memory pressure", ""),
    "disk_pct": ("Disk used", "%"),
    "disk_free": ("Disk free", "GB"),
    "uptime": ("Uptime", "days"),
    "event_total": ("Performance events", "/day"),
    "event_netlat": ("Network latency events", "/day"),
    "event_appcrash": ("App-crash events", "/day"),
    "event_mem": ("Memory events", "/day"),
    "event_netoutage": ("Network outage events", "/day"),
    "crash_count": ("Application crashes", "/day"),
}

# Extra Orion tables. Locally they exist only for incident devices, so they may only be used where every
# compared row comes from that pull (root cause), never to separate incident devices from controls.
EXTRA_GROUPS = {
    "Performance categories": ["cat_boot", "cat_disk_latency", "cat_logon", "cat_system_crash", "cat_wifi",
                               "cat_app_crash", "cat_net_outage", "cat_net_latency"],
    "System event log": ["sys_storage_err", "sys_whea", "sys_unexpected_shutdown", "sys_update_fail", "sys_pnp_warn",
                         "sys_cpu_throttle", "sys_acpi_err", "sys_driver_critical", "sys_errors_total"],
    "Disk hygiene / SMART": ["hyg_disk_errors", "hyg_smart_errors", "hyg_bad_block_pct", "hyg_noncompliant"],
    "Battery": ["bat_health_pct", "bat_cycles"],
    "Driver errors": ["drv_errors"],
    "Application performance": ["app_crashing_apps", "app_max_mem"],
    "Top processes": ["proc_max_kernel"],
    "Wi-Fi": ["wifi_signal"],
}
EXTRA_METRICS = [m for ms in EXTRA_GROUPS.values() for m in ms]
EXTRA_BAD_LOW = {"bat_health_pct", "wifi_signal"}

STATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum")
LEVEL_STATS = {"mean", "min", "max", "first", "last"}
TREND_STATS = {"std", "delta", "slope", "cusum"}
FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
EXTRA_FEATURE_COLS = [f"{m}_{s}" for m in EXTRA_METRICS for s in STATS]

# Risk tiers are set where validated precision on the unseen future week reaches these levels.
TIER_PRECISION = [("Critical", 0.80), ("High", 0.60), ("Elevated", 0.40)]
TIER_ORDER = ["Critical", "High", "Elevated", "Normal"]

HW_ISSUE_TYPES = {"Disk / Storage", "Performance / Slowness", "Crash / Freeze",
                  "Boot / Power", "Hardware Fault"}

QUANTILES = (5, 10, 20, 50, 80, 90, 95)
SYMPTOM_PCT = 90                 # symptom = beyond this percentile of the healthy fleet
KG_METHOD = "pattern"            # 'pattern' (mined rules) or 'cases' (nearest past cases)
PATTERN_SCORING = "lift_log_support"
KG_K = 15                        # neighbours for the case-based explainer
PREDICTOR = {"algorithm": "Random Forest",
             "params": {"clf__n_estimators": 400, "clf__max_depth": 20, "clf__max_features": "sqrt",
                        "clf__min_samples_leaf": 5, "clf__class_weight": "balanced"}}
TEXT_MODEL_CFG = {"algorithm": "Logistic Regression",
                  "params": {"tfidf__ngram_range": [1, 2], "tfidf__min_df": 1, "tfidf__sublinear_tf": True,
                             "clf__C": 30, "clf__class_weight": "balanced"}}
CALIBRATION = {"method": "none", "tiers": "cumulative"}   # chosen by study 8


def load_tuned():
    # Tuning studies set ORION_IGNORE_TUNED=1 so they always start from the untuned defaults.
    if TUNED.exists() and not os.environ.get("ORION_IGNORE_TUNED"):
        with open(TUNED) as f:
            return json.load(f)
    return {}


_T = load_tuned()
LOOKBACK = _T.get("window", {}).get("lookback", LOOKBACK)
MIN_COVERAGE = _T.get("window", {}).get("min_coverage", MIN_COVERAGE)
PREDICTOR = _T.get("predictor", PREDICTOR)
TEXT_MODEL_CFG = _T.get("text_model", TEXT_MODEL_CFG)
CALIBRATION = _T.get("calibration", CALIBRATION)
_KG = _T.get("kg", {})
SYMPTOM_PCT = _KG.get("symptom_pct", SYMPTOM_PCT)
MIN_PATTERN_SUPPORT = _KG.get("min_support", MIN_PATTERN_SUPPORT)
KG_METHOD = _KG.get("method", KG_METHOD)
PATTERN_SCORING = _KG.get("scoring", PATTERN_SCORING)
KG_K = _KG.get("k", KG_K)
# Onset = last few days vs the device's own earlier days; switched on only if study 9 adopts it.
ONSET = _T.get("features", {}).get("onset", False)
if ONSET:
    STATS = STATS + ("onset",)
    TREND_STATS = TREND_STATS | {"onset"}
    FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
    EXTRA_FEATURE_COLS = [f"{m}_{s}" for m in EXTRA_METRICS for s in STATS]
