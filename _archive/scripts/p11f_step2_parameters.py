#!/usr/bin/env python3
"""Prompt 11f step 2: every fixed number - each threshold, cut-off, window, default and constant in configs/*.yaml and
in the code of the fleet early warning (pulls, store, labels, examples, model, serving) - with its value, where it is
set (file:line), where it is used, and whether it was tested (with the result and source) or set by judgement /
design (with the reason). Writes docs/thesis/PARAMETERS.md and runs/2026-10-24_11f/step2_parameters.csv.

How rows are found (so nothing is picked by hand):
  * configs: every leaf of every YAML file (line from the YAML node), text / regex / path leaves summarised;
  * code: in the files of the fleet path, every module-level UPPER_CASE constant with a literal value, every
    comparison with a number other than 0 / 1, and every numeric keyword argument (n_estimators=..., k=...);
  * thresholds written inside SQL strings are listed from a hand-made table (the parser cannot see them).
A curated table (CURATED below) gives the status of every value that a decision rests on; any other value is labelled
by its kind (values tried in a grid, report setting, v4-era module, or judgement with no test recorded).
"""

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402

RUN = P.RUN
DOC = ROOT / "docs/thesis/PARAMETERS.md"

T, J, D, R, G, X, N = ("tested", "judgement", "design", "rule", "values tried (grid)", "report setting", "not used by v6 / v7")
CURATED = {
    # protocol / windows / labels
    "protocol.yaml:GAP": (T, "1-14 days: 1-3 equal, >= 4 loses most cases (11d S3, 11d2 D2.7a)", "runs/2026-10-24_studies_11d2/step7a_warning_gap.json"),
    "protocol.yaml:LOOKBACK": (T, "default 30; the served value is v6's tuned 45 (contest 14/30/45 x 3/7); 11c: 7-90 days, 90 best with Extra Trees 0.7859", "outputs/tuning_v6/runs/2026-10-23/1_windows_results.json; runs/2026-10-24_11c/step3_wide_windows.json"),
    "protocol.yaml:MIN_COVERAGE": (T, "3 / 7 / 14 / 21 in the window contests; 7 kept", "outputs/tuning_v6/runs/2026-10-23/1_windows_results.json"),
    "protocol.yaml:RANDOM_STATE": (D, "any fixed seed; seeds 1 and 2 rerun in 11e (passing sets passed again)", "runs/2026-10-24_11e/11e_kept_checks.json"),
    "protocol.yaml:EXCLUDE_VIRTUAL": (T, "D10 (store population, 10 Oct) +0.002; retested on the fleet in Prompt 11f step 5", "outputs/thesis/results/d10_d11_negatives.md; runs/2026-10-24_11f/step5_tests.json"),
    "protocol.yaml:OTHER_TICKETS_AS_NEGATIVES": (T, "D11: AUC vs all +0.000, vs other tickets +0.07", "outputs/thesis/results/d10_d11_negatives.md"),
    "protocol.yaml:LABEL_END": (N, "v4 cut-off (13 Sep); v5 / v6 use splits.yaml label_cutoff", ""),
    "protocol.yaml:SELECTION_WEEKS": (N, "v4 folds", ""), "protocol.yaml:SELECTION_END": (N, "v4", ""), "protocol.yaml:LOCKED_WEEK": (N, "v4", ""),
    "protocol.yaml:LEAD_TIME_GAPS": (X, "lead-time report of v4", ""), "protocol.yaml:LEAD_TIME_WIDTH": (X, "lead-time report of v4", ""),
    "splits.yaml:v5.label_cutoff": (D, "freeze date: nothing after it reaches training (the locked test)", "docs/SPLITS.md"),
    "splits.yaml:v5.freeze_date": (D, "as label_cutoff", "docs/SPLITS.md"),
    "splits.yaml:v5.clean_pc_test_share": (T, "set by design (half the clean PCs for the unseen-PC test); trained with 0 in Prompt 11f step 5", "runs/2026-10-24_11f/step5_tests.json"),
    "splits.yaml:v5.one_week_per_pc": (T, "judgement in v5; trained with every device-health ticket as a positive in Prompt 11f step 5", "runs/2026-10-24_11f/step5_tests.json"),
    "splits.yaml:v5.addon.min_gain": (T, "+0.02 = about 5-8x the paired SE of a fold-mean gain (11d S9)", "runs/2026-10-24_studies/item9_noise_level.json"),
    "splits.yaml:v5.addon.min_weeks_better": (J, "3 of 4 folds: a majority of folds; not varied", ""),
    "splits.yaml:v5.variants.v6.healthy_per_case": (T, "20:1 to 167:1 within 0.008 (11d S4, 11d2 D2.7c)", "runs/2026-10-24_studies_11d2/step7c_sampling.json"),
    "splits.yaml:v5.variants.v6.windows.lookbacks": (G, "the window contest values", "outputs/tuning_v6/runs/2026-10-23/1_windows_results.json"),
    "splits.yaml:v5.variants.v6.windows.min_coverages": (G, "the window contest values", ""),
    "splits.yaml:v5.variants.v6.windows.algorithms.Random Forest.clf__max_depth": (J, "depth 10 in the window contest while the served forest has no depth limit: not the same model (Prompt 11f F3, tested in step 5)", "runs/2026-10-24_11f/step5_tests.json"),
    "splits.yaml:v5.test_days.first": (D, "the locked test", ""), "splits.yaml:v5.test_days.last": (D, "the locked test", ""),
    "splits.yaml:v5.telemetry_end": (D, "last telemetry day of the 22 Oct pulls", ""),
    "splits.yaml:v5.live_check.first": (D, "", ""), "splits.yaml:v5.live_check.last": (D, "", ""),
    # serving
    "serving.yaml:core.ALERT_CAPACITY": (J, "D2 (9 Oct): capacity tiers from the support team's capacity (10 a day / 50 a day); weekly list of 50 chosen in v6 (list design)", "reports/v6/studies/list_design.json"),
    "serving.yaml:core.LIST_CADENCE": (T, "weekly 50: precision 2.5% vs daily 50: 1.7% (5 hits; indicative)", "reports/v6/studies/list_design.json"),
    "serving.yaml:core.LIST_DAY": (J, "Monday: the start of the working week; not varied", ""),
    "serving.yaml:core.LIST_HORIZON_DAYS": (T, "14 days in the list design (median warning 6 days)", "reports/v6/studies/list_design.json"),
    "serving.yaml:core.RECENT_TICKET_DAYS": (T, "7 / 14 / 30 days: < 0.2% of the fleet, no material effect (11d S8)", "runs/2026-10-24_studies/item8_known_problem.json"),
    "serving.yaml:core.DISK_FULL_PCT": (J, "90% used = 'disk nearly full' for the alert's likely issue / fix text; the 90% disk rule as a baseline scored AUC 0.60 (11d S6) but 90 was not varied", "runs/2026-10-24_studies/item6_baselines.json"),
    "serving.yaml:core.SERVING_VERSION": (D, "the frozen model served", ""),
    # model
    "model.yaml:core.PREDICTOR": (N, "v4 default (depth 20), overridden by artifacts/v6/tuned_params.json", ""),
    "model.yaml:core.STABLE_TREES": (T, "P12: 2,000 trees in production (retrain noise 0.005 -> 0.002)", "THESIS_STATUS section 5"),
    "model.yaml:core.CALIBRATION": (T, "v6 study 8: logit", "outputs/tuning_v6/runs/2026-10-23/8_calibration_results.json"),
    "model.yaml:core.TIER_PRECISION": (N, "Critical tier dropped (D2); precision tiers replaced by capacity tiers", ""),
    "model.yaml:core.SYMPTOM_PCT": (J, "a reading beyond the healthy fleet's 90th percentile is shown as a symptom in alert reasons; display only", ""),
    "model.yaml:core.MIN_PATTERN_SUPPORT": (T, "knowledge-graph study supports 15 / 30 / 60", "outputs/tuning_v5/runs/2026-10-23/4_kg_results.json"),
    "model.yaml:core.KG_K": (T, "knowledge-graph study k 5 / 15 / 30", "outputs/tuning_v5/runs/2026-10-23/4_kg_results.json"),
    "model.yaml:modules.calibration.INNER_FOLDS": (J, "5 inner folds for calibration; not varied", ""),
    "model.yaml:modules.issue_type.MIN_GAIN": (J, "same +0.02 as the add-on rule", ""),
    # ticket side
    "ticketside.yaml:modules.vectordb.CHOSEN": (T, "duplicate threshold sweep 0.60-0.975; 0.80 kept (F8; v5.1 without templates: no clear winner)", "reports/v5.1/ticket_side/duplicate_threshold_no_templates.json"),
    "ticketside.yaml:modules.duplicates.DEFAULT_T": (N, "0.85 default of the duplicates module; the served threshold is vectordb CHOSEN 0.80", ""),
    "ticketside.yaml:modules.vectordb.WINDOW_DAYS": (J, "duplicates looked for within 3 days; not varied", ""),
    "ticketside.yaml:modules.vectordb.DESC_CHARS": (J, "300 characters of description embedded; not varied", ""),
    # explain / monitoring
    "explain.yaml:modules.shapley.N_PERM": (J, "128 permutations: stable top-3 reasons in v5 checks; not varied", ""),
    "explain.yaml:modules.shapley.N_BACKGROUND": (J, "200 background rows; not varied", ""),
    "explain.yaml:modules.shapley.TOP": (D, "3 reasons shown per alert", ""),
    "monitoring.yaml:modules.monitoring.DAYS": (J, "21-day drift window; not varied", ""),
    "explain.yaml:modules.memory.MIN_CLASS": (J, "root-cause classes with < 15 cases merged; not varied", ""),
    # labels
    "labels.yaml:HW_ISSUE_TYPES": (T, "device-health classes; v4 / v5 decided by the blind label check", "runs/2026-10-15_label_check/DECISION.md"),
    "labels.yaml:LABEL_VERSION": (T, "v5 kept rules only (store-device removal, physical damage)", "runs/2026-10-15_label_check/DECISION.md"),
    "labels.yaml:modules.labels_v5.KEEP_RULES": (T, "blind hand check: add rules failed the Wilson test", "runs/2026-10-15_label_check/DECISION.md"),
    "labels.yaml:modules.labels.FIX_TAIL_CHARS": (J, "last 400 characters of close notes read as the fix section; not varied", ""),
    "data.yaml:modules.ingest.JUNK_SERIALS": (R, "placeholder serials that match many machines", ""),
    "data.yaml:modules.ingest._MISSING": (R, "sentinels read as missing", ""),
    "data.yaml:modules.ingest.HEALTH": (J, "good 0 / fair 1 / poor 2 / very poor 3 (performance categories; not used by v6)", ""),
    "serving.yaml:modules.feedback.LEARNABLE.Confirmed issue": (R, "feedback that becomes a training label (D8)", ""),
    "serving.yaml:modules.feedback.LEARNABLE.False alarm": (R, "feedback that becomes a training label (D8)", ""),
    "fleet.yaml:N_CONTROLS": (N, "v4 control pull size", ""), "fleet.yaml:FLEET_ORION_DEVICES": (N, "v4 fleet count", ""),
    "fleet.yaml:FLEET_TICKET_DEVICES": (N, "v4", ""),
    "servicenow.yaml:DATE_FILTER": (T, "'Last 60 days' cuts days older than ~60 days short (11b probe); every day 1 Jun - 21 Oct re-counted against the API in 11d2 (1 short day re-pulled); the history pulls used 'Last 365 days'. The setting is still the default of scripts/pull_snow_weeks.py", "runs/2026-10-24_pull/ticket_completeness.json"),
    "servicenow.yaml:PAGE_SIZE": (D, "API page size (technical)", ""), "servicenow.yaml:TIMEOUT_SECONDS": (D, "technical", ""),
    "servicenow.yaml:RETRIES": (D, "technical", ""), "servicenow.yaml:VERIFY_TLS": (D, "technical (internal certificate)", ""),
    "scripts.yaml:modules.pull_option_a.START": (D, "first day of the October pulls (27 Jul)", ""),
    "scripts.yaml:modules.pull_option_a.END": (D, "last day of the October pulls", ""),
    "scripts.yaml:modules.pull_option_a.LOG_FILTER": (J, "Critical / Error / Warning on System, Application, Storage, Kernel logs: everything else never pulled (not testable without a pull)", ""),
    "scripts.yaml:modules.pull_option_a.USD_PER_TB": (D, "BigQuery list price", ""),
    "bigquery.yaml:START_DATE": (N, "old downloader", ""), "bigquery.yaml:END_DATE_EXCLUSIVE": (N, "old downloader", ""),
    "bigquery.yaml:DEFAULT_BATCH_DAYS": (N, "old downloader", ""),
}
CODE = {
    "scripts/build_fleet_store.py:chassis>=20": (J, "a chassis type counts as a store PC type if >= 20 store PCs have it; the 20 was not varied (the 1,086 PCs it leaves out were tested as a group in Prompt 11f step 5)", "runs/2026-10-24_11f/step5_tests.json"),
    "scripts/build_fleet_store.py:name>=6": (T, "text-name links: names of >= 6 characters with a digit, unique; precision 50/50 on already-linked tickets", "data/_build/pc_keys.json"),
    "scripts/build_fleet_store.py:token": (J, "tokens of >= 6 characters in the ticket text are candidate PC names; follows the >= 6 rule", ""),
    "scripts/p11c_step1_examples.py:LOOKBACK_SPAN": (J, "45: Prompt 11c's eligibility window (46 days counted, not the 43 of the served window: Prompt 11f E9)", ""),
    "scripts/p11c_step1_examples.py:MIN_COVERAGE": (T, "7 as the contests", ""),
    "scripts/p11c_step1_examples.py:PER_CASE": (T, "50 as v6 (sampling tested 20-167)", "runs/2026-10-24_studies_11d2/step7c_sampling.json"),
    "scripts/p11c_step1_examples.py:GAP": (T, "3 (tested)", ""),
    "scripts/p11c_step1_examples.py:WEEKS": (D, "W23-W34: tickets begin 1 Jun", ""),
    "scripts/p11c_step1_examples.py:label13": (T, "14-day label window (Saturday + 13): 7 / 14 / 30 within 0.003 (11d2 D2.7b)", "runs/2026-10-24_studies_11d2/step7b_label_horizon.json"),
    "scripts/pull/fleet_uniform.py:BUCKETS": (D, "1,000 hash buckets", ""),
    "scripts/pull/fleet_uniform.py:bucket<150": (J, "15% hash sample of application performance and event details, set by hand for disk room (the run's own rule gave ~227)", "DECISIONS 2026-10-23 (Prompt 5h)"),
    "scripts/pull/fleet_uniform.py:START": (D, "fleet window 27 Jul - 21 Oct", ""), "scripts/pull/fleet_uniform.py:END": (D, "", ""),
    "scripts/pull/pull_fleet_names.py:TOP_N": (T, "top 100 names: 11c 6a_all_top100 passes (+0.0217)", "runs/2026-10-24_11c/step0e_driver_app_features.json"),
    "scripts/pull/pull_fleet_names.py:POP_MIN_PCS": (J, "a name kept only if on >= 100 fleet PCs; not varied", ""),
    "scripts/pull/pull_fleet_names.py:SNAP_DATES": (J, "snapshots on the W31 / W35 / W39 Mondays; not varied", ""),
    "scripts/pull/fleet_history.py:FLOOR_START": (D, "history cap 1 May (11b request); 1 Feb in fleet_history_2", ""),
    "scripts/pull/fleet_history.py:LAST_DAY": (D, "day before the fleet window", ""),
    "scripts/pull/fleet_agg.py:LOG_GROUPS": (J, "system-event groups present every week: System Critical / Error / Warning + Storage-ClassPnP Error; Kernel-PnP left out", "DECISIONS 2026-10-23 (Prompt 10b)"),
    "scripts/v5_addon_contests.py:M_PRIOR": (J, "smoothing prior 20 for PC-model ticket rates; not varied", ""),
    "scripts/v5_production.py:boot200": (J, "200 bootstrap resamples for groups over 50,000 rows (time)", "DECISIONS 2026-10-23"),
    "src/orion_ew/models/estimators.py:k=5": (J, "missing-as-missing: 5 donor fills averaged at scoring; not varied", ""),
    "scripts/integrate_11d2.py:REFRESH_FROM": (D, "refreshed copies win from 28 Sep (the test weeks)", ""),
    "scripts/p11f_common.py:SWITCH": (T, "0.008 = about 2-3x the paired SE (11d S9)", "runs/2026-10-24_studies/item9_noise_level.json"),
}
SQL = [  # thresholds inside SQL strings, by hand (file, pattern, value, what, status, result)
    ("scripts/pull/fleet_uniform.py", r"MOD\(ABS\(FARM_FINGERPRINT", "< 150 of 1,000", "hash bucket cut of the 15% sample", J, "set by hand for disk room"),
    ("scripts/pull/fleet_uniform.py", r"COUNT_SQL", "27 Jul - 21 Oct", "fleet list = hosts with core rows in this window", D, "the fleet window"),
    ("scripts/pull/fleet_agg.py", r"LOG_GROUPS = ", "4 log / level groups", "system-event groups counted", J, "groups present every week"),
    ("scripts/pull/pull_fleet_names.py", r"HAVING COUNT\(DISTINCT host\) >=", ">= POP_MIN_PCS (100)", "names on fewer PCs dropped", J, "not varied"),
    ("scripts/pull/fleet_users.py", r"ARRAY_AGG\(u ORDER BY days DESC", "top 1 user per PC-week", "other users of the week dropped", J, "users group gave -0.0047 in 11e"),
    ("scripts/pull/snow_pull.py", r"def day_filter", "one day per request, sys_created_on", "tickets by creation day", D, "-"),
    ("scripts/pull_option_a.py", r"^LOG_FILTER", "levels Critical / Error / Warning; logs System, Application, *Storage*, *Kernel*", "system events kept", J, "not testable without a pull"),
]


def yaml_rows():
    out = []
    for f in sorted((ROOT / "configs").glob("*.yaml")):
        if f.name in ("paths.yaml", "privacy.yaml", "local.yaml"):
            out.append({"source": f"configs/{f.name}", "line": 1, "name": "(whole file)", "value": "paths / privacy patterns / local user",
                        "kind": "paths or patterns", "used_in": "", "status": D, "result": "not numbers that change a result", "evidence": ""})
            continue
        node = yaml.compose(f.read_text(), Loader=yaml.SafeLoader)

        def walk(n, path):
            if isinstance(n, yaml.MappingNode):
                for k, v in n.value:
                    walk(v, path + [str(k.value)])
            else:
                if isinstance(n, yaml.SequenceNode):
                    vals = [x.value if isinstance(x, yaml.ScalarNode) else "[...]" for x in n.value]
                    val = "[" + ", ".join(map(str, vals))[:160] + "]"
                    kind = "list"
                else:
                    val = str(n.value)[:160]
                    kind = "regex" if n.tag == "!regex" else ("number" if re.fullmatch(r"-?\d+(\.\d+)?(e-?\d+)?", val) else
                                                             "date" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", val) else
                                                             "flag" if val.lower() in ("true", "false", "null") else "text")
                if n.tag == "!regex" or (isinstance(n, yaml.MappingNode) is False and kind == "text" and len(val) > 60):
                    kind = "regex / text"
                out.append({"source": f"configs/{f.name}", "line": n.start_mark.line + 1, "name": ".".join(path), "value": val,
                            "kind": kind, "used_in": "", "status": "", "result": "", "evidence": ""})
        walk(node, [])
    return out


FLEET_PATH = ["src/orion_ew/data/store.py", "src/orion_ew/data/ingest.py", "src/orion_ew/features/features.py",
              "src/orion_ew/features/v5_dataset.py", "src/orion_ew/labels/labels.py", "src/orion_ew/labels/labels_v5.py",
              "src/orion_ew/models/estimators.py", "src/orion_ew/models/calibration.py", "src/orion_ew/selection/splits.py",
              "src/orion_ew/serving/predict.py", "src/orion_ew/serving/pipeline.py", "src/orion_ew/explain/shapley.py",
              "src/orion_ew/monitoring/monitoring.py", "scripts/build_fleet_store.py", "scripts/build_features_fleet.py",
              "scripts/v5_production.py", "scripts/v5_addon_contests.py", "scripts/integrate_11d2.py",
              "scripts/integrate_11d2_incremental.py", "scripts/p11c_step1_examples.py", "scripts/pull/fleet_uniform.py",
              "scripts/pull/fleet_agg.py", "scripts/pull/fleet_history.py", "scripts/pull/fleet_users.py",
              "scripts/pull/pull_fleet_names.py", "scripts/pull/snow_pull.py", "scripts/pull/snow_history.py",
              "scripts/pull/step2_tickets.py", "scripts/pull/prompt_d_pulls.py", "runs/2026-10-24_11c/step3_wide_windows.py",
              "runs/2026-10-24_11c/step0e_driver_app_features.py", "runs/2026-10-24_11c/step0_checks.py",
              "scripts/p11c_step4_contest.py", "scripts/p11c_step4b_addons.py", "scripts/p11c_list_design.py", "scripts/p11f_common.py"]


def code_rows():
    out = []
    for rel in FLEET_PATH:
        p = ROOT / rel
        if not p.exists():
            continue
        src = p.read_text()
        lines = src.splitlines()
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for n in tree.body:                              # module-level constants
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                    and n.targets[0].id.isupper() and n.targets[0].id not in ("ROOT",):
                try:
                    v = ast.literal_eval(n.value)
                except Exception:                        # noqa: BLE001
                    continue
                if isinstance(v, (int, float, tuple, list, str)) and not (isinstance(v, str) and ("/" in v or len(v) > 80)):
                    out.append({"source": rel, "line": n.lineno, "name": n.targets[0].id, "value": str(v)[:160],
                                "kind": "constant", "used_in": "", "status": "", "result": "", "evidence": ""})
        for n in ast.walk(tree):                         # comparisons and numeric keyword arguments
            if isinstance(n, ast.Compare):
                for c in [n.left] + n.comparators:
                    if isinstance(c, ast.Constant) and isinstance(c.value, (int, float)) and not isinstance(c.value, bool) \
                            and c.value not in (0, 1, -1):
                        out.append({"source": rel, "line": n.lineno, "name": "comparison", "value": lines[n.lineno - 1].strip()[:160],
                                    "kind": "threshold in code", "used_in": "", "status": "", "result": "", "evidence": ""})
                        break
            if isinstance(n, ast.keyword) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, (int, float)) \
                    and not isinstance(n.value.value, bool) and n.arg and n.value.value not in (0, 1) and n.arg not in (
                        "axis", "indent", "flush", "n_jobs", "ddof", "maxsplit", "parents", "level", "width", "limit"):
                out.append({"source": rel, "line": n.value.lineno, "name": f"{n.arg}=", "value": f"{n.arg}={n.value.value}",
                            "kind": "keyword in code", "used_in": "", "status": "", "result": "", "evidence": ""})
    return out


def used_in(name):
    key = name.split(".")[-1]
    if len(key) < 3 or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
        return ""
    try:
        r = subprocess.run(["grep", "-rlw", key, "src", "scripts", "run_all.py"], cwd=ROOT, capture_output=True, text=True, timeout=20)
        fs = [x for x in r.stdout.split() if not x.endswith(".pyc") and "/p11f_" not in x]
        return ", ".join(sorted(fs)[:4]) + (f" (+{len(fs) - 4})" if len(fs) > 4 else "")
    except Exception:                                    # noqa: BLE001
        return ""


AUTO = [  # (source regex, name regex, value regex, status, note, evidence) - first match wins
    (r"data\.yaml", r"ingest\.HEALTH\.", r"", J, "good 0 / fair 1 / poor 2 / very poor 3 for the performance categories (not used by v6); an ordinal coding, not varied", ""),
    (r"labels\.yaml", r"LABEL_VERSIONS", r"", R, "the label versions that exist", ""),
    (r"model\.yaml", r"CUTOFF_METHODS", r"", R, "names and descriptions of the cut-off methods compared in study 8", "outputs/tuning_v6/runs/2026-10-23/8_calibration_results.json"),
    (r"selection\.yaml", r"runner\.VERSIONED", r"", R, "packages whose versions are recorded", ""),
    (r"v5_production\.py", r"^M_PRIOR$", r"", J, "smoothing prior 20 for PC-model ticket rates (baseline); not varied", ""),
    (r"integrate_11d2_incremental\.py", r"^REFRESH_FROM$", r"", D, "refreshed copies win from 28 Sep (the test weeks)", ""),
    (r"", r"\.flags$", r"", R, "regex flag", ""),
    (r"research\.yaml", r"", r"", N, "v4-era research study setting", ""),
    (r"bigquery\.yaml", r"", r"", N, "old downloader", ""),
    (r"selection\.yaml", r"final\.PREVIOUS", r"", N, "v4 'previous' setting kept for the comparison table", ""),
    (r"selection\.yaml", r"(onset|profile|root_cause)\.MIN_GAIN", r"", T, "the +0.02 add-on rule (11d S9 noise)", "runs/2026-10-24_studies/item9_noise_level.json"),
    (r"selection\.yaml", r"calibration\.TIE", r"", J, "calibration study: a simpler method wins within 0.01; not varied", ""),
    (r"selection\.yaml", r"fusion_study\.(REPEATS|FOLDS)", r"", D, "study resampling", ""),
    (r"selection\.yaml", r"text\.TUNE_SAMPLE", r"", J, "text model tuned on 15,000 tickets (time); not varied", ""),
    (r"selection\.yaml", r"root_cause\.(TEXT_LR|TEL_RF)", r"", G, "root-cause study candidates", "outputs/tuning_v5/runs/2026-10-23/7_root_cause_results.json"),
    (r"selection\.yaml", r"(LOOKBACKS|MIN_COVERAGES|PCTS|SUPPORTS|SCORINGS|KS|LAMBDAS|SENSITIVITY|HYBRID_TEL|WEIGHTINGS)", r"", G, "values a tuning study tried", ""),
    (r"splits\.yaml", r"^v4\.", r"", N, "v4 protocol", ""),
    (r"splits\.yaml", r"v6r\.", r"", G, "copy of v6 (reproduction run)", ""),
    (r"splits\.yaml", r"windows\.algorithms", r"", G, "window-contest model settings", ""),
    (r"splits\.yaml", r"(folds|final_training_weeks|locked_test_weeks|fresh_pc_test|live_check|test_days)", r"", D, "the protocol's weeks", "docs/SPLITS.md"),
    (r"scripts\.yaml", r"score_gold\.KAPPA_MIN", r"", J, "0.6 = 'substantial' agreement (Landis-Koch convention)", ""),
    (r"scripts\.yaml", r"(d10_d11_study|draw_gold_sample|score_gold|sample_for_labelling|misrouted_review|build_review_pack|run_audits|freeze_results|pull_fresh_controls|sensitivity_fixed_settings)",
     r"", D, "hand-check sampling or v4-era study setting (sizes of samples, seeds)", ""),
    (r"scripts\.yaml", r"pull_option_a\.CORE", r"", R, "the four core tables", ""),
    (r"features\.yaml", r"core\.METRICS$", r"", T, "the 15 readings: dropping collection-artefact readings tested (v5.3: -0.007); memory pressure is Mac-only (11e)", "reports/v5.3/drop_collection_readings.json"),
    (r"features\.yaml", r"core\.STATS$", r"", T, "11d S10: keep all 9 (slope / cusum matter most)", "runs/2026-10-24_studies/item10_summaries.json"),
    (r"features\.yaml", r"core\.QUANTILES$", r"", T, "11d S10: percentiles +0.005, not kept", "runs/2026-10-24_studies/item10_summaries.json"),
    (r"features\.yaml", r"EXTRA_GROUPS", r"", T, "add-on contests (v5, v5.1, v6): no group kept", "runs/2026-10-23_v6_addons/progress.json"),
    (r"features\.yaml", r"ONSET_DAYS", r"", T, "onset study: not adopted", "outputs/tuning_v5/runs/2026-10-23/9_onset_results.json"),
    (r"labels\.yaml", r"(HW_ISSUE_TYPES_V5)", r"", T, "as HW_ISSUE_TYPES", "runs/2026-10-15_label_check/DECISION.md"),
    (r"labels\.yaml", r"(MODEL_TEXT_FIELDS|LABEL_ONLY_FIELDS)", r"", D, "leak rule: fields that decide labels are never model inputs", ""),
    (r"labels\.yaml", r"(ISSUE_RULES|RESOLUTION_RULES|HW_WORK$)", r"", R, "keyword rules of the labels (accuracy: blind check done; 300-ticket check open)", "docs/thesis/hand_check/"),
    (r"model\.yaml", r"core\.PREDICTOR", r"", N, "v4 default, overridden by the tuned settings", ""),
    (r"model\.yaml", r"TEXT_MODEL_CFG", r"", T, "text study", "outputs/tuning_v5/runs/2026-10-23/3_text_results.json"),
    (r"model\.yaml", r"calibration\.EPS", r"", D, "numerical guard", ""),
    (r"model\.yaml", r"calibration\.SIMPLICITY", r"", G, "calibration methods compared (study 8)", ""),
    (r"model\.yaml", r"estimators", r"", G, "the predictor grid", "outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json"),
    (r"ticketside\.yaml", r"(THRESHOLDS|SWEEP)", r"", G, "duplicate thresholds tried", ""),
    (r"ticketside\.yaml", r"TEMPLATE_N", r"", J, "a text seen in >= 20 tickets counts as a template; not varied", ""),
    (r"ticketside\.yaml", r"fusion\.EPS", r"", D, "numerical guard", ""),
    (r"ticketside\.yaml", r"N_QUERIES", r"", X, "evaluation sample", ""),
    (r"ticketside\.yaml", r"SELECTION_WEEKS|TEST_WEEK", r"", D, "ticket-side protocol weeks", ""),
    (r"explain\.yaml", r"memory\.DEFAULT_[BC]", r"", T, "root-cause study", "outputs/tuning_v5/runs/2026-10-23/7_root_cause_results.json"),
    (r"explain\.yaml", r"N_REPEATS", r"", X, "permutation repeats (precision of importance)", ""),
    (r"servicenow\.yaml", r"PROGRESS_EVERY", r"", D, "log cadence", ""),
    (r"", r"comparison", r"len\((day|tc)\)\s*(!=|==|<)\s*10", R, "date-format check", ""),
    (r"features\.py", r"comparison", r"N_STATS > 9", D, "code guard", ""),
    (r"labels\.py", r"", r"test_size|>= 0\.5", N, "v4 text-model hold-out / F1 report", ""),
    (r"", r"", r"max_iter=|C=1000000|cv=3|compress=|row=|column=", D, "solver / inner-CV / file mechanics", ""),
    (r"estimators\.py", r"comparison", r">= 0\.5", D, "sklearn predict() convention; the product ranks probabilities", ""),
    (r"calibration\.py", r"comparison", r">= 100", J, "a bootstrap median cut-off needs >= 100 resample cut-offs; not varied", ""),
    (r"predict\.py", r"comparison", r"0\.70", J, "lead times shown only where AUC >= 0.70; display rule, not varied", ""),
    (r"shapley\.py", r"comparison", r"1e-6", D, "reproduction check", ""),
    (r"shapley\.py", r"comparison", r"1\.5", X, "report verdict", ""),
    (r"monitoring\.py|v5_production\.py", r"comparison", r"psi.*0\.(25|10)", J, "conventional PSI bands (0.10 watch, 0.25 alert); not varied", ""),
    (r"monitoring\.py", r"comparison", r"ece", J, "calibration alarm at ECE 0.05; not varied", ""),
    (r"monitoring\.py", r"comparison", r"0\.8", J, "thin-data alarm when the last day has < 80% of the median rows; not varied", ""),
    (r"monitoring\.py", r"days=", r"", J, "14-day monitoring window; not varied", ""),
    (r"monitoring\.py", r"comparison", r"weekday|len\(sh\)", D, "calendar / display", ""),
    (r"v5_production\.py", r"", r"lookback=30|min_coverage=3", N, "the v4 model scored for comparison", ""),
    (r"", r"comparison", r"nunique\(\) == 2|\.sum\(\) < 5|< 2\b|len\(members\) < 2", R, "guard: a metric needs both classes / enough cases", ""),
    (r"v5_addon_contests\.py", r"comparison", r"1e30", R, "overflow guard (values beyond float range are missing)", ""),
    (r"v5_addon_contests\.py", r"comparison", r"0\.20|< 0\.5", J, "has-data rules of the add-on contests (DECISIONS 23 Oct); not varied", ""),
    (r"integrate_11d2", r"comparison", r">= 6", T, "text-name rule (precision 50/50)", "data/_build/pc_keys.json"),
    (r"p11c_step1_examples\.py", r"days=", r"days=7", D, "week stepping", ""),
    (r"p11c_step1_examples\.py|p11f_common\.py", r"days=", r"days=13", T, "14-day label window (7 / 14 / 30 tested)", "runs/2026-10-24_studies_11d2/step7b_label_horizon.json"),
    (r"p11c_step1_examples\.py", r"^(METRICS|STATS|PROFILE_COLS)$", r"", R, "copies of the config lists", ""),
    (r"step3_wide_windows\.py", r"^(LOOKBACKS|MIN_COVERAGES)$", r"", G, "Prompt 11c window values tried", "runs/2026-10-24_11c/step3_wide_windows.json"),
    (r"step3_wide_windows\.py", r"comparison", r"n_kept < 50|n_pos_kept < 5", J, "a window setting is skipped on a fold with < 50 rows or < 5 cases; not varied", ""),
    (r"step3_wide_windows\.py|step0_checks\.py", r"^(VAL_WEEKS|FOLDS|WEEKS|TEST_WEEK)$", r"", D, "fold weeks", ""),
    (r"step3_wide_windows\.py", r"comparison", r"== 45", D, "reference lookup", ""),
    (r"step0_checks\.py", r"comparison", r"folds_improved >= 3", D, "Prompt 11c's caller-link decision rule (>= 3 folds and CI above 0)", "runs/2026-10-24_11c/step0_checks.json"),
    (r"step0_checks\.py", r"", r"", X, "caller-link check internals (sample sizes of the check)", ""),
    (r"step0e_driver_app", r"^(GAP|LOOKBACK)$", r"", T, "as v6", ""),
    (r"step0e_driver_app", r"^STUDY$", r"", D, "name", ""),
    (r"p11c_step4_contest\.py", r"k=", r"k=25", T, "top 25 extra inputs (11e step 9)", "runs/2026-10-24_11e/11e_step9_conclusion.json"),
    (r"p11c_list_design\.py", r"comparison", r"", D, "lookup of the v6 design in the results", ""),
    (r"p11f_common\.py", r"", r"", D, "Prompt 11f harness setting (see its docstring)", ""),
    (r"store\.py", r"^(OCT_PULLS|SEP_PULLS|SEP_CONTROLS_WEEK|TICKET_COLS)$", r"", R, "pull names / column list", ""),
    (r"store\.py", r"^FLEET_LINK_KINDS$", r"", T, "caller link dropped in 11c (CI includes 0); the four kinds as v6", "runs/2026-10-24_11c/step0_checks.json"),
    (r"labels_v5\.py", r"^WINDOW$", r"", J, "40 characters around a hardware-work phrase are checked for a non-PC object; not varied", ""),
    (r"labels_v5\.py", r"^(RULES|ADDS|REMOVES)$", r"", R, "rule names", ""),
    (r"build_fleet_store\.py", r"^PULL$", r"", R, "pull name", ""),
    (r"", r"", r"", None, "", ""),
]


def label(r):
    key = f"{r['source'].replace('configs/', '')}:{r['name']}"
    if key in CURATED:
        return CURATED[key]
    for k, v in CODE.items():
        f, nm = k.split(":", 1)
        if r["source"] == f and (r["name"] == nm or (nm in ("chassis>=20",) and ">= 20" in r["value"]) or
                                 (nm == "name>=6" and ">= 6" in r["value"]) or (nm == "label13" and "13" in r["value"] and "Timedelta" in r["value"])
                                 or (nm == "boot200" and "200" in r["value"]) or (nm == "k=5" and r["value"] == "k=5")):
            return v
    for sp, np_, vp, st, note, ev in AUTO:
        if st is None:
            break
        if re.search(sp, r["source"]) and re.search(np_, str(r["name"])) and re.search(vp, str(r["value"])):
            return (st, note, ev)
    s, n = r["source"], r["name"]
    if s.endswith("evaluation.yaml") or n.split(".")[-1] in ("N_BOOT", "B", "BOOT", "N_SHUFFLE", "KS", "CAPACITY", "TOP"):
        return (X, "resample count or report list size: sets the precision or layout of a report, not a model result", "")
    if r["kind"] in ("regex / text", "regex", "text"):
        return (R, "pattern, text or label of a rule (no number)", "")
    if r["kind"] == "list" and not re.search(r"\d", r["value"]):
        return (R, "definition (a list of names)", "")
    if r["kind"] == "keyword in code" and any(k in r["value"] for k in ("n_estimators", "min_samples_leaf", "max_depth", "random_state",
                                                                         "max_features", "class_weight")):
        return (T, "model setting as tuned for v6 (or the contest setting it reproduces)", "outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json")
    if "/pull/" in s or s.endswith("prompt_d_pulls.py"):
        return (D, "pull mechanics (budget, paging, file layout); no effect on which rows are kept unless listed above", "")
    if r["kind"] == "flag" and r["value"] in ("nan", "null"):
        return (G, "unset (no limit) in a candidate setting", "")
    return (J, "no test recorded", "")


def main():
    tm = P.Timer("11f step 2 parameters")
    rows = yaml_rows() + code_rows()
    for r in rows:
        if r["status"]:
            continue
        st, res, ev = label(r)
        r["status"], r["result"], r["evidence"] = st, res, ev
        if r["kind"] in ("number", "date", "flag", "list", "constant"):
            r["used_in"] = used_in(r["name"])
    for f, pat, val, what, st, res in SQL:
        lines = (ROOT / f).read_text().splitlines()
        ln = next((i + 1 for i, s in enumerate(lines) if re.search(pat, s)), 0)
        rows.append({"source": f, "line": ln, "name": what, "value": val, "kind": "threshold in SQL", "used_in": f,
                     "status": st, "result": res, "evidence": ""})
    df = pd.DataFrame(rows)
    df["where"] = df["source"] + ":" + df["line"].astype(str)
    df.to_csv(RUN / "step2_parameters.csv", index=False)
    write_doc(df)
    counts = df["status"].value_counts().to_dict()
    P.add_rows([P.row("11f step 2 parameters", "fixed numbers by status", k, "configs + fleet-path code", "count", int(v), "measured",
                      "docs/thesis/PARAMETERS.md", pop="code and configs") for k, v in counts.items()])
    P.save("step2_parameters", {"rows": int(len(df)), "by_status": counts, "by_kind": df["kind"].value_counts().to_dict()})
    print(counts, len(df))
    tm.done({"rows": int(len(df))})


def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def write_doc(df):
    key = df[df.apply(lambda r: f"{r['source'].replace('configs/', '')}:{r['name']}" in CURATED or r["kind"] == "threshold in SQL"
                      or r["evidence"] != "" or r["status"] in (T, J) and r["kind"] in ("constant", "number", "flag", "list", "date",
                                                                                          "threshold in SQL"), axis=1)]
    L = ["# Parameters", "",
         "*Prompt 11f step 2 (24 Oct 2026). Every fixed number of the fleet early warning: each value in `configs/*.yaml` "
         "and each constant, threshold and numeric setting in the code of the fleet path (pulls, store, labels, examples, "
         "model, serving), with where it is set, where it is used and whether it was **tested** (result and source) or "
         "set by **judgement** / **design** (reason). Generated by `scripts/p11f_step2_parameters.py` from the files "
         "themselves (YAML nodes, Python syntax trees, and a hand list of thresholds inside SQL strings); the full list "
         "is `runs/2026-10-24_11f/step2_parameters.csv`. Prompt 14 checks this file; it does not change it.*", "",
         "Status words: **tested** = trained or measured with other values (result given); **judgement** = chosen without "
         "a test (reason given); **design** = fixed by the study design or by mechanics (dates of the test, page sizes); "
         "**rule** = a definition (a sentinel list, a label pattern); **values tried (grid)** = the values a contest "
         "tried; **report setting** = resample counts and list sizes of reports; **not used by v6 / v7** = a v4-era "
         "setting still in the configs.", "",
         f"Counts: {', '.join(f'{k} {v}' for k, v in df['status'].value_counts().items())} (total {len(df)}).", "",
         "## 1. The values decisions rest on", "",
         "| where | name | value | status | result / reason | evidence |", "|---|---|---|---|---|---|"]
    for r in key.sort_values(["status", "source", "line"]).itertuples():
        L.append(f"| `{esc(r.where)}` | {esc(r.name)} | {esc(r.value)[:90]} | {r.status} | {esc(r.result)} | {esc(r.evidence)} |")
    L += ["", "## 2. Judgement calls still untested (from section 1)", ""]
    for r in key[key["status"] == J].itertuples():
        L.append(f"- `{esc(r.where)}` {esc(r.name)} = {esc(r.value)[:80]}: {esc(r.result)}")
    L += ["", "## 3. Every config value", "", "| where | name | value | kind | status | note | used in |", "|---|---|---|---|---|---|---|"]
    for r in df[df["source"].str.startswith("configs/")].itertuples():
        L.append(f"| `{esc(r.where)}` | {esc(r.name)} | {esc(r.value)[:70]} | {r.kind} | {r.status} | {esc(r.result)[:120]} | {esc(r.used_in)[:90]} |")
    L += ["", "## 4. Constants and thresholds in the code of the fleet path", "",
          "| where | name | value | kind | status | note |", "|---|---|---|---|---|---|"]
    for r in df[~df["source"].str.startswith("configs/")].sort_values(["source", "line"]).itertuples():
        L.append(f"| `{esc(r.where)}` | {esc(r.name)} | {esc(r.value)[:90]} | {r.kind} | {r.status} | {esc(r.result)[:120]} |")
    DOC.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
