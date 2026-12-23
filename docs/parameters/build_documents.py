"""mismatches.md and docs/PARAMETERS.md of the parameter inventory. Reads the CSVs of build_inventory.py / build_fixed.py and the plan grids of plan_spec.py.
Read only apart from writing those two documents. Run: `.venv/bin/python docs/parameters/build_documents.py` (after build_inventory.py).
"""

from __future__ import annotations

import csv
import itertools
import json
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import yaml

from build_inventory import OUT, ROOT, load, project, run_order
from plan_spec import PLAN, PLAN_TOTALS
from ew.contest.grid import expand_grid

IGNORE = {"profile_codes"}


def norm(v: Any) -> Any:
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 12)
    if isinstance(v, list):
        return tuple(norm(x) for x in v)
    return v


def key(params: Dict[str, Any], ignore=()) -> Tuple:
    return tuple(sorted((k, norm(v)) for k, v in params.items() if k not in IGNORE and k not in ignore))


def product(grid: Dict[str, List[Any]]) -> Set[Tuple]:
    names = list(grid)
    return {tuple(sorted((n, norm(v)) for n, v in zip(names, combo))) for combo in itertools.product(*[grid[n] for n in names])} if names else {()}


def show(v: Any) -> Any:
    return int(v) if isinstance(v, float) and v == int(v) and abs(v) < 1e9 else v


def fmt(k: Tuple) -> str:
    return ", ".join(f"{a}={show(b)}" for a, b in k) or "(no parameters)"


def hnsw_defaults() -> Dict[str, Any]:
    return load("vectordb")["vector"]["defaults"]


def compare_candidate(contest: str, cand: str, spec: Dict[str, Any], settings) -> List[str]:
    """Differences between one plan grid and the settings of the code."""
    out: List[str] = []
    mine = [s for s in settings if s.candidate_name == cand]
    ignore = set(spec.get("fixed", {})) | set(spec.get("ignore", []))
    if spec.get("project"):                                   # the plan names only some parameters: compare the code projected onto them
        names = set(next(iter([spec.get("full") or {}])) if spec.get("full") is not None else [])
        ignore |= {k for s0 in mine for k in s0.params if k not in names}
    if "full" not in spec and "full_union" not in spec and "own" not in spec:
        return out
    if spec.get("tfidf") is not None and "own" in spec:
        tf = {"ngram_range": [(1, 1), (1, 2)], "min_df": [1, 3], "sublinear_tf": [True, False]} if spec["tfidf"] else {}
        full = product({**spec["own"], **tf})
        t1 = full
    else:
        full = set()
        if "full" in spec:
            full = product(spec["full"])
        if "full_union" in spec:
            for g in spec["full_union"]:
                full |= product(g)
        t1: Set[Tuple] = set()
        for g in spec.get("t1", []):
            t1 |= product(g)
        if spec.get("plus_defaults"):
            d = hnsw_defaults()
            extra = tuple(sorted((k, norm(d[k])) for k in ("m", "ef_construct", "quantization", "search_ef")))
            full.add(extra)
            t1.add(extra)
    actual = {key(s.params, ignore): s for s in mine}
    act_t1 = {k for k, s in actual.items() if s.tier == 1}
    missing = full - set(actual)
    for k in sorted(missing, key=str)[:6]:
        out.append(f"{contest}/{cand}: in the plan (section {spec['section']}) but not in the code: {fmt(k)}")
    if len(missing) > 6:
        out.append(f"{contest}/{cand}: ... {len(missing)} plan settings missing in the code in all")
    # since EXTENDED_GRIDS the code holds the first plan's grid plus an extension: the extension is not a difference (PLAN 4.1a to 9.7a describe it), but the first plan's own
    # settings must all still be there, and the Tier 1 subset of the first plan must still be Tier 1 (new settings of an existing candidate are Tier 2)
    if "t1" in spec or "own" in spec:
        t1_missing = t1 - act_t1
        t1_extra = {k for k in act_t1 - t1 if k in full}
        for k in sorted(t1_missing, key=str)[:6]:
            out.append(f"{contest}/{cand}: Tier 1 in the plan but not Tier 1 in the code: {fmt(k)}")
        for k in sorted(t1_extra, key=str)[:6]:
            out.append(f"{contest}/{cand}: in the plan's grid, Tier 1 in the code but not in the plan's Tier 1: {fmt(k)}")
        if len(t1_missing) > 6 or len(t1_extra) > 6:
            out.append(f"{contest}/{cand}: ... {len(t1_missing)} / {len(t1_extra)} Tier-1 differences in all")
    return out


def structural_checks() -> Tuple[List[str], List[str]]:
    """(differences, confirmations) for the checks that are not a plain grid."""
    diffs: List[str] = []
    ok: List[str] = []
    P = project()
    # totals the plan prints
    import json as _json
    orig = _json.loads((ROOT / "tests" / "fixtures" / "original_settings.json").read_text())
    pr = expand_grid(load("predictor"))
    t = PLAN_TOTALS["predictor"]
    o = orig["predictor"]
    first = (len(o["candidates"]), len(o["settings"]), sum(x["tier"] == 1 for x in o["settings"]))
    (ok if first == (t["candidates"], t["settings"], t["tier1"]) else diffs).append(
        f"predictor, first plan: the plan says {t['candidates']} families, {t['settings']} settings, {t['tier1']} in Tier 1; the saved first-plan list (tests/fixtures/original_settings.json) has {first[0]}, {first[1]}, {first[2]}")
    ok.append(f"predictor, now: {len(load('predictor')['candidates'])} families, {len(pr)} settings, {sum(s.tier == 1 for s in pr)} in Tier 1 (the first plan's {t['settings']} are the first settings of their families, unchanged)")
    lab = expand_grid(load("label_classifier"))
    first_lab = [x for x in orig["label_classifier"]["settings"] if x["candidate"] != "minilm_logistic"]
    (ok if len(first_lab) == 264 else diffs).append(f"label_classifier, first plan: 33 settings x 8 TF-IDF settings = 264 runs plus 3 MiniLM settings; the saved list has {len(first_lab)} TF-IDF runs; now "
                                                    f"{sum(1 for s in lab if s.candidate_name not in ('minilm_logistic',))} TF-IDF runs and {sum(1 for s in lab if s.candidate_name == 'minilm_logistic')} MiniLM settings")
    # calibration, lists, macs, retrieval, extras, issue_type
    cal = [s.params["method"] for s in expand_grid(load("calibration"))]
    spec = PLAN[("calibration", "*")]
    (ok if [m for m in dict.fromkeys(cal) if m in spec["methods"]] == spec["methods"] else diffs).append(f"calibration: plan methods {spec['methods']}; code methods {list(dict.fromkeys(cal))}")
    li = expand_grid(load("lists"))
    want = product(PLAN[("lists", "*")]["full"])
    have = {key(s.params) for s in li}
    (ok if want <= have and len(li) >= 18 else diffs).append(f"lists: plan 18 designs (cadence x size x horizon); code {len(li)} (the 18 are {'all there' if want <= have else 'NOT all there'})")
    macs = [s.candidate_name for s in expand_grid(load("macs"))]
    (ok if macs == PLAN[("macs", "*")]["candidates"] else diffs).append(f"macs: plan families {PLAN[('macs', '*')]['candidates']}; code {macs}")
    rt = list(dict.fromkeys(s.candidate_name for s in expand_grid(load("retrieval"))))
    (ok if sorted(rt) == sorted(PLAN[("retrieval", "*")]["candidates"]) else diffs).append(f"retrieval: plan {PLAN[('retrieval', '*')]['candidates']}; code {rt}")
    ex = expand_grid(load("extras"))
    kinds: Dict[str, int] = {}
    for s in ex:
        kinds[s.params["kind"]] = kinds.get(s.params["kind"], 0) + 1
    (ok if kinds == PLAN[("extras", "extras")]["kinds"] else diffs).append(f"extras: plan kinds {PLAN[('extras', 'extras')]['kinds']}; code {kinds}")
    # the settings of the extras against the plan's values
    cnn = sorted((s.params["channels"], s.params["kernel"]) for s in ex if s.params["kind"] == "cnn")
    (ok if cnn == sorted(itertools.product([16, 32, 64], [3, 7])) else diffs).append("extras CNN: plan channels 16, 32, 64 x kernel 3, 7 " + ("matches" if cnn == sorted(itertools.product([16, 32, 64], [3, 7])) else f"differs: {cnn}"))
    gru = sorted((s.params["hidden"], s.params["layers"]) for s in ex if s.params["kind"] == "gru")
    (ok if gru == sorted(itertools.product([16, 32, 64], [1, 2])) else diffs).append("extras GRU: plan hidden 16, 32, 64 x layers 1, 2 " + ("matches" if gru == sorted(itertools.product([16, 32, 64], [1, 2])) else f"differs: {gru}"))
    ts = sorted(s.params["fdr_level"] for s in ex if s.params["kind"] == "tsfresh")
    (ok if ts == [0.01, 0.05, 0.1] else diffs).append(f"extras tsfresh: plan fdr 0.01, 0.05, 0.10; code {ts}")
    cox = [s.params for s in ex if s.params["kind"] == "survival_cox"]
    rsf = [s.params for s in ex if s.params["kind"] == "survival_rsf"]
    (ok if cox[0]["penalizer"] == 2.0 and rsf[0]["n_estimators"] == 200 and rsf[0]["min_samples_leaf"] == 20 else diffs).append("extras survival: plan Cox penalizer 2.0, RSF 200 trees leaf 20; code " + f"{cox[0]}, {rsf[0]}")
    grp = sorted(s.params["by"] for s in ex if s.params["kind"] == "per_group")
    diffs.append(f"extras per-group: plan 'chassis, maker, role, country'; code {grp} (names in the registry: chassis_type, manufacturer, device_role_type, country: same four)") if grp != sorted(["chassis_type", "manufacturer", "device_role_type", "country"]) else ok.append(f"extras per-group: {grp}")
    # issue_type
    it = expand_grid(load("issue_type"))
    icfg = load("issue_type")["study"]["models"]
    got = sorted((s.candidate_name, icfg[s.params["model"]]["family"], icfg[s.params["model"]]["params"].get("C")) for s in it)
    want = sorted([("issue_forest", "random_forest", None), ("issue_logistic", "logistic_regression", 0.1), ("issue_logistic", "logistic_regression", 1.0), ("issue_logistic", "logistic_regression", 10.0)])
    (ok if got == want and not any("profile_codes" in s.params for s in it) else diffs).append(
        f"issue_type: plan 8.3 = random forest (400 trees, leaf 5, balanced) and logistic regression at C 0.1, 1, 10 (balanced), no profile-code variant = 4 settings; code {len(it)} settings {got}")
    # selection numbers in every contest
    margins = {e["contest"]: (load(e["contest"]).get("selection") or {}).get("margin") for e in run_order()}
    odd = {c: m for c, m in margins.items() if m not in (P["seed_noise"],) and c != "calibration"}
    (ok if not odd else diffs).append(f"tie margin: every contest except calibration has {P['seed_noise']} (plan 4.2); differing contests: {odd or 'none'}; calibration {margins['calibration']} (plan 7.1: 0.01)")
    for kind, want in (("switching", P["rules"]["switching"]), ("addon", P["rules"]["addon"])):
        # issue_b and issue_b2 (28 Oct 2026) choose no winner by the engine's switching or add-on rule: they define none and are not compared
        odd_rules = {e["contest"]: (load(e["contest"]).get("selection") or {}).get(kind) for e in run_order()
                     if e["contest"] not in ("issue_b", "issue_b2", "frame_v3", "frame_v3b", "direct_v1", "direct_daily_v1") and (load(e["contest"]).get("selection") or {}).get(kind) != want}
        (ok if not odd_rules else diffs).append(f"{kind} rule in each contest YAML against configs/project.yaml {want} (plan 4.2 / 7.6): "
                                                + ("equal in all 22 first-plan contests (issue_b, issue_b2, frame_v3, frame_v3b, direct_v1 and direct_daily_v1 define none: they choose no winner by this rule)" if not odd_rules else f"DIFFERENT in {odd_rules}"))
    metrics = {e["contest"]: (load(e["contest"]).get("selection") or {}).get("metric") for e in run_order()}
    ok.append("decision metric per contest (selection.metric): " + json.dumps(metrics))
    ref = [s for s in pr if s.reference]
    want_ref = {"n_estimators": 400, "max_depth": None, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": "balanced"}
    got = {k: v for k, v in ref[0].params.items() if k != "profile_codes"}
    (ok if len(ref) == 1 and ref[0].candidate_name == "random_forest" and got == want_ref else diffs).append(f"reference forest (gate G3, plan 4.1): code reference is {ref[0].candidate_name} {got}")
    # scales
    sc = P["scales"]
    (ok if sc["dev"]["healthy_per_case"] == 20 and sc["full"]["healthy_per_case"] == 50 and sc["smoke"]["pc_share"] == 0.01 and sc["full"]["final_candidate_seeds"] == 3 else diffs).append(
        "scales: dev 20 healthy rows per case, full 50, smoke 1% of PCs, 3 seeds for the finalists (plan 12): " + json.dumps(sc))
    fin = P["finalists"]
    (ok if (fin["per_family"], fin["within_noise"], fin["max_per_family"], fin["include_reference"]) == (2, 0.006, 4, True) else diffs).append(f"finalists: plan 2 per family + within 0.006, max 4, + reference; code {fin}")
    return diffs, ok


# STEP 3C check 1: every line of the three "difference" sections and of the notes names the decision (docs/DECISIONS.md, "3C-M" list) that settles it. A line without a decision is
# written "[NO DECISION]" and tests/unit/test_mismatch_decisions.py fails on it.
DECISION_OF = {
    "window/window_forest": "3C-M1", "calibration folds": "3C-M2", "A+B settings (resolved in PREPLAN step 1)": "3C-M3", "A+B dev scale (flag set in PREPLAN step 1)": "3C-M4",
    "window length": "3C-M5", "finalist cap": "3C-M6", "tie rule": "3C-M7", "weighted rank average": "3C-M8", "stacking C": "3C-M9", "fix classifier Tier 2": "3C-M10",
    "ticket helper Tier 2": "3C-M11", "kg text classifier": "3C-M12", "kg templates": "3C-M13", "vector index study": "3C-M14", "duplicates Tier 2": "3C-M15",
    "seeds of the smoke": "3C-M16", "macs settings": "3C-M17", "dev scale of the studies": "3C-M18",
    "predictor/knn": "3C-M19", "metric_detectors/iforest": "3C-M20", "fusion/weighted_rank_average": "3C-M8", "fusion/stacking": "3C-M9", "extras/extras": "3C-M21",
    "fix_classifier/hybrid_text_telemetry": "3C-M10", "issue_type/*": "3C-M22", "vectordb/hnsw": "3C-M14", "vectordb/qdrant_server": "3C-M14", "duplicates/average_link": "3C-M15",
    "duplicates/knn_graph": "3C-M15", "kg/graph_nearest_cases": "3C-M13",
}


def tag(label: str) -> str:
    code = next((v for k, v in DECISION_OF.items() if label == k or label.startswith(k + "/") or label.startswith(k + ":")), None)
    return f" [decision {code}]" if code else " [NO DECISION]"


MANUAL_DIFFS = [
    ("calibration folds", "Plan 12 says every dev/full contest scores the 4 forward folds. The calibration contest scores W37, W38, W39 only (3 folds): the first fold has no earlier predictions to learn from "
     "(configs/contests/calibration.yaml scales block; OQ-28). Smoke scores W39 only. The predictor smoke scores W38 and W39 (two folds) so that calibration and lists have an earlier week."),
    ("A+B settings (resolved in PREPLAN step 1)", "Plan 6: 'exactly B's 12 families and grids (4.1), limited to B's finalists'; part 1 fits B's winning setting with score sets none/top1/top3. configs/contests/a_plus_b.yaml holds 12 "
     "placeholder settings (one per family, score_set none, part test, Tier 2); the real A+B settings are built in code at run time (ew/predictor/a_plus_b.py:117 part1_settings: 3 settings; :143 part2_settings: B's finalists x the chosen set). "
     "Since PREPLAN step 1 settings.csv lists the REAL settings (3 of part 1, counted; part 2 one row per family, not counted) and the placeholders are left out of every total."),
    ("A+B dev scale (flag set in PREPLAN step 1)", "Plan 12: 'Which contests have a dev scale: the predictor, B, A+B and fusion'. run_order now carries `dev: true` for a_plus_b, but the A+B recipe (ew/orchestrate/steps.py) still runs at full scale only, because B's winner file exists only "
     "at full scale; the metric detectors have no flag (the plan says they get one only if the probe shows they need it)."),
    ("window length", "Plan says a window of 45 days; the code reads a feature window of 42 days (window_days 45 minus gap 3) = 43 daily values (OQ-19, OQ-39). detectors.span 42 in the detector YAMLs."),
    ("finalist cap", "Plan 12 / 4.1: 'at most 4 per family' and 'plus the R1 reference forest'. Code: the reference is added on top of the cap, so a family can have 5 (OQ-10, selector.py:109)."),
    ("tie rule", "Plan 4.2: 'a gap under 0.006 is a tie, the simpler setting wins'. Code: the tied group is every setting within 0.006 of the BEST, the lowest simplicity_rank (family order, dummy 1 ... xgboost 12) wins; "
     "a difference of exactly 0.006 is not a tie (OQ-11). Inside a family all settings share one simplicity_rank, so a tie inside a family keeps the higher mean."),
    ("weighted rank average", "Plan 5.4: weight on the log score 0.0 to 1.0 in steps of 0.1, picked on the training weeks. Code: not a setting; an inner search of 11 values inside fit (fusion/weighted_rank_average.py:27) on the "
     "ROC-AUC of the out-of-fold training rows. The fusion YAML therefore has 2 settings for this method (top1, top3)."),
    ("stacking C", "Plan 5.4: stacking = logistic regression over the out-of-fold scores of every detector (no C stated). Code: LogisticRegressionCV, Cs 0.01, 0.1, 1, 10, 5 folds, scoring roc_auc (fusion/stacking.py:23)."),
    ("fix classifier Tier 2", "Plan 8.2 lists 'the rest of the 1,933-setting v4 study (15 similarity measures, 26 classifiers, stacking, prior blends 0.2, 0.4, 0.6)' as Tier 2. Built in STEP 3B as the union of the earlier "
     "files (1,729 distinct settings; docs/build_log/FIX_EARLIER_RESULTS.md, FIX_GRID_UNION.csv); the files hold 24 telemetry and 11 text classifier configurations, not 26 (OQ-83)."),
    ("ticket helper Tier 2", "Plan 8.6: 'the earlier 16 ways of fusing ticket text with telemetry risk for triage are Tier 2'. Built in STEP 3B as the contest ticket_triage (16 settings, 6 candidates, Tier 2, R4 only)."),
    ("kg text classifier", "Plan 9.7: method 6 = 'the winner of the fix contest'. Code reads results/fix_classifier/winner.json when it exists and falls back to text_ridge alpha 1.0 (kg.yaml text_classifier) otherwise "
     "(src/ew/explain/kg/text_classifier.py:20)."),
    ("kg templates", "Plan 9.6/9.7 name 'templates' as a factor type and a factor to switch off; log templates are not built (AG6 decision 2), so `drop_factor: sym/model/os/drv/app/none` has no template option (6 values with `none`)."),
    ("vector index study", "Plan 8.4: HNSW study with m, ef_construct, quantization, search ef 'plus the defaults'. The code runs it with hnswlib, which is installed (0.8.0, STEP 3C check 7; OQ-51 is closed), so the 55 hnsw settings are measured in process. "
     "The Qdrant server setting is one extra row, 'not measured'. Embedded Qdrant ignores the HNSW values (OQ-48). The 'defaults' entry has ef_construct 200 (the library default), which is why 200 appears next to 64, 128, 256."),
    ("duplicates Tier 2", "Plan 8.5 gives only 'average-link clustering in a 3-day window; connected components over a k-nearest-neighbour graph (k 5, 10)'. The code crosses them with the 9 thresholds (average_link 9, knn_graph 18), "
     "template cut 20 and both flags on. Those values are the build's."),
    ("seeds of the smoke", "Smoke uses 1 seed and the folds W39 (W38 and W39 for the predictor), plan 12."),
    ("macs settings", "Plan 4.6: 'random forest, extra trees and XGBoost at the settings the Windows contest chose'. configs/contests/macs.yaml holds default settings (RF/ET 400 trees, XGBoost lr 0.03, 200 trees, depth 3, min_child_weight 1, subsample 0.8); "
     "macs.windows_chosen_settings (ew/predictor/macs.py:79) replaces them with the Windows winners once results/predictor has rows."),
    ("dev scale of the studies", "Plan 12 says healthy rows are thinned to 20 per case at dev scale 'weights recomputed'. Only the random forest was tested for this (plan); the dev-to-full check tests every other family."),
]

OPEN_BY_BUILD = [
    ("OQ-31", "extras, deep models, samples", "CNN/GRU: epochs 6, batch size 1024, learning rate 0.001, weight decay 0.0, two convolution layers with max pooling, GRU last state, class-weighted cross entropy, a mask channel per reading; "
     "random survival forest train_sample 50,000; tsfresh train_sample 20,000, feature set efficient, missing days filled by the training mean; per-group model needs 2,000 rows and 20 cases; KNN 50,000-row sample for all 16 settings; "
     "survival durations: days from the reference day plus 1, censored at 15"),
    ("OQ-38", "detectors", "Isolation Forest T1 max_features 1.0; PCA either components or variance (6 settings); z-score score = days beyond k robust deviations combined by max or mean of top 3; EWMA score = number of (reading, day) alarms; "
     "CUSUM score = alarming readings + 1/(1 + days since last alarm); autoencoder learning rate 0.001 and batch size 512; unusual-readings count beyond the stated healthy percentile in the worse direction; Markov: window with no event scores 0, PC with no text is NaN"),
    ("OQ-40", "out-of-fold scores", "only the top 3 settings of a detector contest get out-of-fold training scores; 'healthy' = label 0 after the purge, unweighted"),
    ("OQ-47", "ticket side", "fix classifier: top-3 floor = top-3 accuracy of always the most common fix; TF-IDF fixed to the label-contest winner (ngram (1,1), min_df 3, sublinear, 50,000 features); hybrid k 10 with similarity weights; "
     "classes under 15 training tickets merged into 'Other fix'; nearest-ticket pool; smoke caps (5,000 training tickets, 20 validation tickets)"),
    ("OQ-27", "NAB", "sigmoid slope 5; weight profiles; window = 14 days ending on the ticket day; one-point streams; false positives weighted by row weight; threshold = weighted top 5% of a 20,000-row sample of training rows scored in-sample; constants NOT verified against the paper"),
    ("OQ-36", "add-on pool", "pool_top<k> joins all 18 groups; rank model for the pool (addons.pool_rank_model: 400 trees, leaf 5, sqrt, balanced); min_training_rows 200"),
    ("OQ-48/51", "index study", "HNSW study in process with hnswlib; default search ef 10; 1,000 queries; first-weeks index pool; 'not measured' without the library"),
    ("OQ-20/21/22/39", "frame", "all_saturday label cut-off; smoke weights; frame hash includes the cases code; 43 versus 45 daily values"),
    ("OQ-12/13", "rows", "params_json layout; placeholder rows for trimmed and skipped jobs"),
    ("decision AG4-3", "profile codes", "every B setting carries profile_codes false; the add-on contest tries true"),
    ("AG7", "run order", "run_order, dev flags, smoke folds, trim order list, plan.units timing model, plan.n_inputs 135"),
]


def read_csv(name: str) -> List[Dict[str, str]]:
    with (OUT / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_mismatches() -> Tuple[str, Dict[str, int]]:
    diffs: List[str] = []
    added: List[str] = []
    confirmed: List[str] = []
    stats = {"grid_differences": 0, "grids_compared": 0}
    for contest in dict.fromkeys(c for c, _ in PLAN):
        settings = expand_grid(load(contest))
        seen_cands = set()
        for (c, cand), spec in PLAN.items():
            if c != contest or cand == "*" or ("full" not in spec and "full_union" not in spec and "own" not in spec):
                continue
            seen_cands.add(cand)
            stats["grids_compared"] += 1
            d = compare_candidate(contest, cand, spec, settings)
            if d:
                diffs += d
                stats["grid_differences"] += len(d)
            else:
                confirmed.append(f"{contest}/{cand}: full grid and Tier 1 subset equal the plan (section {spec['section']}); {len([s for s in settings if s.candidate_name == cand])} settings")
        code_cands = {s.candidate_name for s in settings}
        explicit = {cand for (c, cand) in PLAN if c == contest}
        for cand in sorted(code_cands - explicit - seen_cands):
            if ("*" not in [k[1] for k in PLAN if k[0] == contest]):
                added.append(f"{contest}/{cand}: {sum(1 for x in settings if x.candidate_name == cand)} settings ({sum(1 for x in settings if x.candidate_name == cand and x.tier == 1)} in Tier 1)")
        for cand in sorted({k[1] for k in PLAN if k[0] == contest and k[1] != "*"} - code_cands):
            diffs.append(f"{contest}/{cand}: a candidate in the plan that the code does not have")
    s_diffs, s_ok = structural_checks()
    notes = [f"{c}/{k}: {v['note']}" for (c, k), v in PLAN.items() if v.get("note")]
    lines = ["# Mismatches between docs/PLAN.md and the configs/code", "",
             "Generated by `docs/parameters/build_documents.py` from `docs/parameters/plan_spec.py` (the plan's grids, typed from PLAN sections 4 to 9) and from the live `expand_grid` of "
             "`configs/contests/*.yaml`. Nothing here is from memory: each line names the contest, candidate and plan section. The plan says 12 families, 393 settings, 87 in Tier 1: "
             + ("**confirmed exactly for the first plan, and unchanged inside the extended grid** (see the first lines under 'Confirmed')." if any(x.startswith("predictor, first plan") for x in s_ok) else "**NOT confirmed** (see the first line under 'Differences')."), ""]
    lines += ["## Differences, grid by grid (plan against code)", ""]
    lines += [f"- {x}{tag(x.split(':')[0])}" for x in diffs] or ["- none: every grid the first plan states is in the code, value for value, with the same Tier 1 subset; the extension (EXTENDED_GRIDS) is listed below."]
    lines += ["", "## Added by EXTENDED_GRIDS (candidates the first plan's tables do not list; described in PLAN 4.1a to 9.7a)", ""]
    lines += [f"- {x}" for x in added] or ["- none"]
    lines += ["", "## Differences, structural and by rule", ""]
    lines += [f"- {x}{tag(x.split(':')[0])}" for x in s_diffs] or ["- none"]
    lines += ["", "## Differences the plan or the open questions already record (kept here so that nothing is missing)", ""]
    lines += [f"- **{t}.** {x}{tag(t)}" for t, x in MANUAL_DIFFS]
    lines += ["", "## Notes the plan carries beside a grid", ""] + [f"- {n}{tag(n.split(': ')[0])}" for n in notes]
    lines += ["", "## Confirmed (plan equals code)", ""] + [f"- {x}" for x in s_ok] + [f"- {x}" for x in confirmed]
    lines += ["", "## Chosen by the build, not stated in the plan", "",
              "The plan 'leaves open' the values below (OPEN_QUESTIONS entries) or states no value; the code uses the value shown. The full list of constants with no recorded reason is in "
              "`fixed_values.csv` (rows with `why_basis` = none); the model-construction ones are summarised after this table.", "",
              "| Open question | Area | Value(s) the build chose |", "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in OPEN_BY_BUILD]
    fixed = read_csv("fixed_values.csv")
    key_areas = ("predictor/families", "detectors/metric", "detectors/log", "fusion", "predictor/calibration", "predictor/extras", "classifiers", "explain/duplicates", "explain/vector", "explain/hnsw", "evaluation")
    none_rows = [r for r in fixed if r["kind"] == "code" and r["why_basis"] == "none" and r["area"].startswith(key_areas)]
    lines += ["", f"### Model-construction constants in code with no recorded reason ({len(none_rows)} rows; the full list is fixed_values.csv)", ""]
    shown = [r for r in none_rows if any(w in r["name"] for w in ("max_iter", "n_jobs", "solver", "dual", "kernel", "svd_solver", "tree_method", "eval_metric", "cv", "C:", "random_state", "novelty", "strategy", "scoring", "shuffle", "side"))]
    for r in shown[:60]:
        lines.append(f"- `{r['name'][:70]}` = `{r['value'][:40]}` ({r['location']})")
    return "\n".join(lines) + "\n", {**stats, "differences": len(diffs) + len(s_diffs), "manual": len(MANUAL_DIFFS)}


def param_ranges(settings: List[Dict[str, str]]) -> Dict[str, Dict[str, List[str]]]:
    out: Dict[str, Dict[str, List[str]]] = {}
    for r in settings:
        d = out.setdefault(r["candidate"], {})
        for k, v in r.items():
            if k.startswith("param:") and v != "":
                vals = d.setdefault(k[6:], [])
                if v not in vals:
                    vals.append(v)
    return out


AREAS = {
    "predictor": ["predictor/families", "predictor/profile", "contest/runner", "contest/selector"], "macs": ["predictor/macs"], "gap": ["predictor/studies", "cases/frame"], "window": ["predictor/studies", "cases/frame"],
    "learning_curve": ["predictor/studies"], "addons": ["predictor/addon_contest", "cases/addons"], "a_plus_b": ["predictor/a_plus_b", "detectors/scores"], "extras": ["predictor/extras"],
    "metric_detectors": ["detectors/metric", "detectors/base", "detectors/candidates", "detectors/scores"], "log_detectors": ["detectors/log", "detectors/candidates"], "seq_detectors": ["detectors/log"],
    "fusion": ["fusion"], "calibration": ["predictor/calibration", "predictor/post"], "lists": ["predictor/lists", "predictor/post"], "label_classifier": ["classifiers/label", "classifiers/tickets"],
    "fix_classifier": ["classifiers/fix", "classifiers/tickets"], "issue_type": ["predictor/issue_type"], "vectordb": ["explain/vector", "explain/hnsw_index", "explain/embed", "explain/index_library"],
    "retrieval": ["explain/retrieval"], "duplicates": ["explain/duplicates"], "kg": ["explain/kg"], "variants": ["contest/variants", "predictor/variant_candidates"],
}


def build_parameters_md(stats: Dict[str, int]) -> str:
    contests = read_csv("contests.csv")
    settings = read_csv("settings.csv")
    fixed = read_csv("fixed_values.csv")
    rules = read_csv("rules.csv")
    tot = {k: sum(int(c[k]) for c in contests) for k in ("candidates", "settings", "settings_tier1", "settings_tier2")}
    settings_counted = [r for r in settings if r.get("counted", "yes") == "yes"]
    nb = sum(1 for r in settings_counted if r["resolved_defaults"].startswith("not buildable"))
    L = ["# Parameter inventory", "",
         "Every algorithm, setting, parameter and fixed value the project will try or use, read from the configs and the code (nothing from memory). Generated by `docs/parameters/build_inventory.py`, "
         "`build_fixed.py` and `build_documents.py`; checked by `tests/unit/test_parameter_inventory.py`. Written for the owner of the thesis and anyone who must check the experiment against the plan.", "",
         "## Files", "",
         "- [settings.csv](parameters/settings.csv): one row per setting (all contests, both tiers), every grid parameter as a column `param:<name>`, and `resolved_defaults` (the library defaults of the object the code builds, without fitting).",
         "- [contests.csv](parameters/contests.csv): the 23 contests with scales, folds, seeds, tiers, candidate and setting counts.",
         "- [fixed_values.csv](parameters/fixed_values.csv): every value that is fixed and not tried (config and code), with file:line and the reason found.",
         "- [rules.csv](parameters/rules.csv): selection and testing rules with their numbers.",
         "- [seeds_and_scales.csv](parameters/seeds_and_scales.csv): seeds, scales, sampling rates, caps.",
         "- [mismatches.md](parameters/mismatches.md): plan against code, and what the build chose.", "",
         "## Totals", "",
         f"- {len(contests)} contests, {tot['candidates']} candidates, **{tot['settings']} settings: {tot['settings_tier1']} in Tier 1 and {tot['settings_tier2']} in Tier 2**.",
         f"- The predictor contest has {[c for c in contests if c['contest'] == 'predictor'][0]['candidates']} families and {[c for c in contests if c['contest'] == 'predictor'][0]['settings']} settings "
         f"({[c for c in contests if c['contest'] == 'predictor'][0]['settings_tier1']} in Tier 1) since EXTENDED_GRIDS; the first plan's **12 families, 393 settings, 87 in Tier 1** are its first settings, unchanged (see mismatches.md and the table at the end of PLAN section 10).",
         "- Before EXTENDED_GRIDS the project had 1,542 settings (918 Tier 1, 624 Tier 2); `fit_check.csv` records the synthetic fit of every setting.",
         "- A+B: the 26 entries of `configs/contests/a_plus_b.yaml` are smoke-only placeholders and are NOT counted. The real settings are 3 (part 1: B's winning setting with score set none, top1, top3, Tier 1); part 2 reruns B's finalists (1 to 5 per family, known after the predictor stage) and is listed per family in `settings.csv` with `counted` = no.",
         "- Half-Space Trees (`half_space_trees`) is a **project implementation**: written in this project, with no outside reference; its test checks that planted outliers rank above inliers.",
         "- What the plan has and the code does not: [not_built.md](parameters/not_built.md). Selection numbers against the plan lines: [rules_check.csv](parameters/rules_check.csv).",
         f"- `resolved_defaults`: {len(settings_counted) - nb} settings were built without fitting; {nb} are 'not buildable' with the reason (rules and algorithms written in code with no library object, a network that needs the data's vocabulary, an index library that is not installed).",
         f"- Fixed values: {sum(1 for r in fixed if r['kind'] == 'config')} config values and {sum(1 for r in fixed if r['kind'] == 'code')} code constants; "
         f"{sum(1 for r in fixed if r['why_basis'] == 'none')} of them have no recorded reason (column `why_basis`). A reason marked 'lookup' is a text match (the cited line holds the value and a word of the name), not a verified statement.",
         f"- Plan against code: {stats['differences']} grid or structural differences and {stats['manual']} recorded differences; details in [mismatches.md](parameters/mismatches.md).", "",
         "| Contest | Candidates | Settings | Tier 1 | Tier 2 | Dev folds | Full folds / seeds |", "|---|---|---|---|---|---|---|"]
    common = [r for r in fixed if r["kind"] == "config" and r["name"].startswith("thresholds.") and r["area"] == "gap"]
    for c in contests:
        L.append(f"| {c['contest']} | {c['candidates']} | {c['settings']} | {c['settings_tier1']} | {c['settings_tier2']} | {len(c['dev_folds'].split(';'))} | {len(c['full_folds'].split(';'))} / {c['full_seeds']} |")
    L.append(f"| **total** | {tot['candidates']} | {tot['settings']} | {tot['settings_tier1']} | {tot['settings_tier2']} | | |")
    L += ["", "### Blocks that are the same in every contest YAML", "", "`thresholds` (the measures' operating points; identical in all 22 files): "
          + "; ".join(f"{r['name'].split('.', 1)[1]} = {r['value']}" for r in common) + ".",
          "", "`selection` per contest (metric, tie margin, switching and add-on rules) is in [rules.csv](parameters/rules.csv), group `contest selection`. Seeds: 0, 1, 2 (`configs/project.yaml:seeds`); "
          "tie margin = seed noise 0.006 except calibration 0.01."]
    for c in contests:
        name = c["contest"]
        cs = [s for s in settings if s["contest"] == name]
        ranges = param_ranges(cs)
        L += ["", f"## {name}", "",
              f"Config: `{c['config_file']}`. Kind `{c['kind']}`, decided by `{c['metric']}` with tie margin {c['tie_margin']}. "
              f"Scales: smoke folds {c['smoke_folds']} (seeds {c['smoke_seeds']}); dev folds {c['dev_folds']}; full folds {c['full_folds']}, seeds {c['full_seeds']}"
              + ("" if c["own_scales_block"] == "True" else " (project defaults)") + f". Tier 1 {c['settings_tier1']}, Tier 2 {c['settings_tier2']}"
              + (f", reference settings {c['reference_settings']}" if c["reference_settings"] != "0" else "") + (f"; runs only with TIER=2 (`tier_min` {c['tier_min']})" if c["tier_min"] != "1" else "") + ".", "",
              "| Candidate | Settings (T1 / T2) | Parameters varied and their values |", "|---|---|---|"]
        per = dict(p.split("=") for p in c["settings_per_candidate_t1_t2"].split("; "))
        for cand, tt in per.items():
            rg = ranges.get(cand, {})
            txt = "; ".join(f"{k}: {', '.join(v[:12])}{' ...' if len(v) > 12 else ''}" for k, v in rg.items() if k != "profile_codes" and len(v) >= 1)
            const = [k for k, v in rg.items() if len(v) == 1 and k != "profile_codes"]
            L.append(f"| {cand} | {tt.replace('/', ' / ')} | {txt or '(no parameters)'} |")
        nbr = [r for r in cs if r["resolved_defaults"].startswith("not buildable")]
        if nbr:
            L.append("")
            L.append(f"`resolved_defaults`: {len(cs) - len(nbr)} of {len(cs)} settings built; the rest are not buildable: " + "; ".join(sorted({r['resolved_defaults'][16:110] for r in nbr})[:3]) + ".")
        cf = [r for r in fixed if r["kind"] == "config" and (r["area"] == name or name in [x.strip() for x in r["also_in"].split(";")])
              and not r["name"].startswith(("thresholds.", "selection.")) and r["name"] not in ("contest", "metric")]
        if cf:
            L += ["", "Fixed values in the contest YAML (not tried):", ""]
            for r in cf[:40]:
                L.append(f"- `{r['name']}` = `{str(r['value'])[:70]}` ({r['location']})" + (f", same in {r['also_in'][:60]}" if r["also_in"] and False else ""))
            if len(cf) > 40:
                L.append(f"- ... {len(cf) - 40} more in fixed_values.csv")
        cd = [r for r in fixed if r["kind"] == "code" and any(r["area"].startswith(a) for a in AREAS.get(name, []))]
        if cd:
            L += ["", f"Fixed in code ({len(cd)} values; the file:line is in fixed_values.csv). The model-level ones:", ""]
            keep = [r for r in cd if any(w in r["name"] for w in ("max_iter", "n_jobs", "solver", "kernel", "tree_method", "random_state", "novelty", "cv", "bins", "svd_solver", "dual", "strategy", "threshold", "k=", "window", "scoring", "default")) or r["name"].isupper()]
            for r in keep[:14]:
                L.append(f"- `{r['name'][:70]}` = `{str(r['value'])[:36]}` ({r['location']})")
        rl = [r for r in rules if name in r["applies_to"] or name in r["rule"].split(":")[0] or r["applies_to"] in ("every contest", "every contest (the block is the same in all)")]
        if rl:
            L += ["", "Rules that apply:", ""]
            for r in rl[:8]:
                L.append(f"- {r['rule'][:200]} - {r['values'][:120]} ({r['location'].split(';')[0]})")
    rev = read_csv("fixed_values_review.csv")
    yes = [r for r in rev if r["could_change_results"].startswith("yes")]
    L += ["", "## Fixed values without a recorded reason that could change results", "",
          f"{len(rev)} fixed values have no recorded reason (`fixed_values.csv`, `why_basis` none). [fixed_values_review.csv](parameters/fixed_values_review.csv) judges each: {len(yes)} could change results, "
          f"{len(rev) - len(yes)} could not (runtime, ordering, names of files and tables, checks and numerical guards). The judgement was made by rules (see `review_fixed.py`), then read area by area. The \"yes\" rows:", "",
          "| Area | Constant | Value | Where | Why it could change results |", "|---|---|---|---|---|"]
    for r in yes:
        L.append(f"| {r['area']} | `{r['name'][:60].replace('|', '/')}` | `{str(r['value'])[:40].replace('|', '/')}` | {r['location']} | {r['could_change_results'][5:]} |")
    L += ["", "## Plan against code: summary", "", "See [mismatches.md](parameters/mismatches.md) for every line. Short form:", ""]
    for t, x in MANUAL_DIFFS:
        L.append(f"- **{t}.** {x[:230]}{'...' if len(x) > 230 else ''}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    md, stats = build_mismatches()
    (OUT / "mismatches.md").write_text(md, encoding="utf-8")
    (ROOT / "docs" / "PARAMETERS.md").write_text(build_parameters_md(stats), encoding="utf-8")
    print(stats)
