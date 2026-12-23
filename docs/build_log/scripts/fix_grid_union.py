"""STEP 3B item 1: the union of the settings of the earlier fix studies, set against the settings of the fix_classifier contest.

Reads every `7_root_cause_results.json` under `_archive/` (the earlier "Study 7", the 1,933-setting v4 study and its v5 re-runs), maps each archived (board, configuration) to a
candidate and parameters of configs/contests/fix_classifier.yaml (`map_cfg`), removes duplicates, and writes
  docs/build_log/FIX_GRID_UNION.csv      one row per setting of the contest: candidate, parameters, where it came from (earlier study / current plan / both), versions, boards, old scores
  docs/build_log/FIX_EARLIER_RESULTS.md  each version's old results, every table marked "older data"
`check()` is the test of tests/unit/test_fix_union.py: every archived configuration maps to exactly one setting of the contest, the contest holds no setting of the earlier study
that no archived file has, and the counts add up. Read only apart from the two output files; nothing is trained, no data store is read.
Run from the project root: `.venv/bin/python docs/build_log/scripts/fix_grid_union.py`.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from ew.classifiers import fix_extra as FX  # noqa: E402
from ew.contest.grid import _block_settings, expand_grid  # noqa: E402
from ew.core import config  # noqa: E402

ARCHIVE = ROOT / "_archive"
OUT_CSV = ROOT / "docs" / "build_log" / "FIX_GRID_UNION.csv"
OUT_MD = ROOT / "docs" / "build_log" / "FIX_EARLIER_RESULTS.md"
BOARDS = ("B", "C", "Cd")
BOARD_TEXT = {"B": "B: a ticket opens (text + telemetry), every fix class", "C": "C: a predicted incident (telemetry only), every fix class",
              "Cd": "Cd: a predicted incident (telemetry only), device-scope fix classes only"}
REPRESENTATIVE = {"v4": "reports_old/v4/tuning/7_root_cause_results.json", "v5": "outputs/tuning_v5/7_root_cause_results.json"}
TEL_CLASSIFIER = {"Gaussian NB": "tel_gaussian_nb", "Logistic Regression": "tel_logistic", "Random Forest": "tel_random_forest", "Extra Trees": "tel_extra_trees",
                  "Hist Gradient Boosting": "tel_hist_gb"}
CLASS_PRIOR = "Base"                                    # the family of the floor method starts with this (its full name is written nowhere in the code)


def norm(v: Any) -> Any:
    """Numbers as floats (0, 0.0 and False stay apart from True/None/strings), so that 1 and 1.0 are one value."""
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items()}
    return v


def key_of(candidate: str, params: Dict[str, Any]) -> str:
    return candidate + "|" + json.dumps(norm(params), sort_keys=True)


def version_of(path: Path) -> str:
    """v4 (dev folds W35/W36), v5 (four forward folds), v5.1 and the v5 smoke run; the folder names say which."""
    p = path.relative_to(ARCHIVE).as_posix()
    if "tuning_v5.1" in p:
        return "v5.1"
    if "tuning_v5_smoke" in p:
        return "v5-smoke"
    if "tuning_v5" in p:
        return "v5"
    return "v4"


def family_of_version(v: str) -> str:
    return "v5" if v.startswith("v5") else v


def map_cfg(board: str, cfg: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """(candidate, parameters) of the contest for one archived configuration of one board."""
    kind = cfg["kind"]
    suffix = "_device" if board == "Cd" else ""
    lam = cfg.get("prior_blend")
    if kind == "retrieval":
        spec = dict(cfg["spec"])
        if spec["sim"] == "text":
            return "text_cosine_knn", {"k": cfg["k"], "weighting": cfg["weighting"]}
        return "tel_similarity_knn" + suffix, {**spec, "k": cfg["k"], "weighting": cfg["weighting"], "prior_blend": lam if lam is not None else 0}
    if kind == "tel_classifier":
        fam, p = cfg["family"], {k: ("none" if (k == "class_weight" and v is None) else v) for k, v in cfg["params"].items()}
        if fam.startswith(CLASS_PRIOR):
            return "tel_class_prior" + suffix, {}
        return TEL_CLASSIFIER[fam] + suffix, {**p, "prior_blend": lam if lam is not None else 0}
    if kind == "text_classifier":
        p = {k: ("none" if (k == "class_weight" and v is None) else v) for k, v in cfg["params"].items()}
        if cfg["family"] == "Text Logistic Regression":
            return "text_logistic", {**p, "ngram_range": [1, 2], "min_df": 1, "sublinear_tf": True}
        return "text_complement_nb", {**p, "ngram_range": [1, 2], "min_df": 1, "sublinear_tf": True}
    if kind == "hybrid":
        return "hybrid_tfidf_telemetry", {**cfg["tel_spec"], "alpha": cfg["alpha"], "k": cfg["k"]}
    if kind == "late":
        return "late_fusion", {"w": cfg["w"]}
    if kind == "early":
        return "early_fusion", {"dims": cfg["dims"], "model": cfg["model"]}
    if kind == "stack":
        return "stacking", {}
    raise ValueError(f"unmapped archived configuration {cfg}")


def fs_slugs(cfg: Dict[str, Any]) -> Dict[str, str]:
    """{label of the earlier feature set: slug used as the `feature_set` setting}."""
    return {v["label"]: k for k, v in FX.feature_sets(FX.settings(cfg["tickets"])).items()}


def map_fs(row: Dict[str, Any], slugs: Dict[str, str]) -> Tuple[str, Dict[str, Any]]:
    """(candidate, parameters) of one archived feature-set row: the method of the earlier panel on one set of inputs; the floor method has no inputs, so its 11 rows are one setting."""
    cand, params = map_cfg("Cd", row["cfg"])
    cand = cand[:-len("_device")] + "_device_extra"
    return (cand, params) if cand.startswith("tel_class_prior") else (cand, {**params, "feature_set": slugs[row["feature_set"]]})


def archive_files() -> List[Path]:
    return sorted(ARCHIVE.glob("**/7_root_cause_results.json"))


def load_archive() -> Dict[Path, Dict[str, Any]]:
    return {p: json.loads(p.read_text(encoding="utf-8")) for p in archive_files()}


def contest_cfg() -> Dict[str, Any]:
    return config.load_contest_config("fix_classifier")


def origin_keys(cfg: Dict[str, Any]) -> Dict[str, List[str]]:
    """{setting key: origin versions} of the settings the YAML marks with `origin` (grid blocks and candidates without a grid)."""
    out: Dict[str, List[str]] = {}
    for c in cfg["candidates"]:
        for block in c.get("grids") or []:
            if block.get("origin"):
                for p in _block_settings(c["name"], block):
                    out.setdefault(key_of(c["name"], p), list(block["origin"]))
        if c.get("origin") and not c.get("grids") and not c.get("settings"):
            out.setdefault(key_of(c["name"], c.get("params", {})), list(c["origin"]))
    return out


def current_keys(cfg: Dict[str, Any]) -> set:
    """The settings the contest had without the earlier study's blocks and candidates."""
    plain = copy.deepcopy(cfg)
    kept = []
    for c in plain["candidates"]:
        if c.get("origin") and not c.get("grids") and not c.get("settings"):
            continue
        if c.get("grids"):
            c["grids"] = [b for b in c["grids"] if not b.get("origin")]
            if not c["grids"] and not c.get("settings"):
                continue
        kept.append(c)
    plain["candidates"] = kept
    return {key_of(s.candidate_name, s.params) for s in expand_grid(plain)}


def union(archive: Dict[Path, Dict[str, Any]]) -> "OrderedDict[str, Dict[str, Any]]":
    """{setting key: {candidate, params, boards, versions, labels, files, scores}} over all files; a configuration that several boards or files hold is one entry."""
    out: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    for path, body in archive.items():
        ver = version_of(path)
        for board in BOARDS:
            for row in body["boards"][board]:
                cand, params = map_cfg(board, row["cfg"])
                e = out.setdefault(key_of(cand, params), {"candidate": cand, "params": params, "boards": set(), "versions": set(), "labels": {}, "files": set(), "scores": {}, "n_entries": 0})
                e["boards"].add(board)
                e["versions"].add(family_of_version(ver))
                e["labels"].setdefault(board, row["label"])
                e["files"].add(path.relative_to(ARCHIVE).as_posix())
                e["n_entries"] += 1
                if path.relative_to(ARCHIVE).as_posix() in REPRESENTATIVE.values():
                    e["scores"][(family_of_version(ver), board)] = (row.get("dev_macro_f1"), row.get("test_macro_f1"))
    return out


def fs_union(archive: Dict[Path, Dict[str, Any]], cfg: Dict[str, Any]) -> "OrderedDict[str, Dict[str, Any]]":
    """{setting key: entry} of the feature-set study (the `feature_set_rows` of every file): 363 rows per file reduce to 353 distinct settings (the floor method of the 11 sets is one)."""
    slugs = fs_slugs(cfg)
    out: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    for path, body in archive.items():
        ver = version_of(path)
        for row in body["feature_set_rows"]:
            cand, params = map_fs(row, slugs)
            e = out.setdefault(key_of(cand, params), {"candidate": cand, "params": params, "boards": {"FS"}, "versions": set(), "labels": {}, "files": set(), "scores": {}, "n_entries": 0})
            e["versions"].add(family_of_version(ver))
            e["labels"].setdefault("FS", f"{row['feature_set']} | {row['label']}")
            e["files"].add(path.relative_to(ARCHIVE).as_posix())
            e["n_entries"] += 1
            if path.relative_to(ARCHIVE).as_posix() in REPRESENTATIVE.values() and not (cand.startswith("tel_class_prior") and (family_of_version(ver), "FS") in e["scores"]):
                e["scores"][(family_of_version(ver), "FS")] = (row.get("dev_macro_f1"), row.get("test_macro_f1"))
    return out


def settings_with_ids(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    counter: Counter = Counter()
    rows = []
    for s in expand_grid(cfg):
        counter[s.candidate_name] += 1
        rows.append({"setting_id": f"fix_classifier/{s.candidate_name}/{counter[s.candidate_name]:03d}", "candidate": s.candidate_name, "family": s.family, "tier": s.tier,
                     "params": s.params, "key": key_of(s.candidate_name, s.params), "reference": s.reference})
    return rows


def check(archive: Dict[Path, Dict[str, Any]] = None, cfg: Dict[str, Any] = None) -> Dict[str, Any]:
    """The facts the test asserts on. Raises AssertionError on a missing or unmarked setting."""
    archive = archive if archive is not None else load_archive()
    cfg = cfg or contest_cfg()
    u = union(archive)
    grid = settings_with_ids(cfg)
    grid_keys = [g["key"] for g in grid]
    assert len(set(grid_keys)) == len(grid_keys), "the contest holds a duplicate setting"
    missing = [k for k in u if k not in set(grid_keys)]
    assert not missing, f"{len(missing)} archived setting(s) are not in the contest, e.g. {missing[:3]}"
    marked, existing = origin_keys(cfg), current_keys(cfg)
    unmarked = [k for k in u if k not in marked and k not in existing]
    assert not unmarked, f"{len(unmarked)} archived setting(s) are in the contest but carry no origin mark, e.g. {unmarked[:3]}"
    fu = fs_union(archive, cfg)
    missing_fs = [k for k in fu if k not in set(grid_keys)]
    assert not missing_fs, f"{len(missing_fs)} archived feature-set setting(s) are not in the contest, e.g. {missing_fs[:3]}"
    unmarked_fs = [k for k in fu if k not in marked]
    assert not unmarked_fs, f"{len(unmarked_fs)} archived feature-set setting(s) carry no origin mark, e.g. {unmarked_fs[:3]}"
    extra_fs = [k for k in marked if k not in u and k not in fu]
    assert not extra_fs, f"{len(extra_fs)} marked setting(s) of the contest are in no archived file, e.g. {extra_fs[:3]}"
    per_board = {}
    for path, body in archive.items():
        per_board[path] = {b: len(body["boards"][b]) for b in BOARDS}
    return {"union": len(u), "fs_union": len(fu), "fs_entries": sum(v["n_entries"] for v in fu.values()), "fs_rows_per_file": {p: len(b["feature_set_rows"]) for p, b in archive.items()},
            "fs_by_candidate": Counter(v["candidate"] for v in fu.values()), "grid": len(grid), "marked": len(marked), "overlap_with_current": sorted(k for k in u if k in existing),
            "by_candidate": Counter(v["candidate"] for v in u.values()), "entries": sum(v["n_entries"] for v in u.values()), "per_board": per_board,
            "boards_of": {k: tuple(sorted(v["boards"])) for k, v in u.items()}}


# -------------------------------------------------------------------------------------------------------------------------------- the CSV
def write_csv(archive: Dict[Path, Dict[str, Any]], cfg: Dict[str, Any]) -> int:
    u = union(archive)
    fu = fs_union(archive, cfg)
    existing = current_keys(cfg)
    cols = ["setting_id", "candidate", "family", "tier", "params_json", "source", "versions", "old_boards", "old_label"]
    cols += [f"{v}_{b}_{m}" for v in ("v4", "v5") for b in BOARDS + ("FS",) for m in ("dev_macro_f1", "test_macro_f1")]
    rows = []
    for g in settings_with_ids(cfg):
        e = u.get(g["key"]) or fu.get(g["key"])
        in_old, in_cur = e is not None, g["key"] in existing
        r = {"setting_id": g["setting_id"], "candidate": g["candidate"], "family": g["family"], "tier": g["tier"], "params_json": json.dumps(g["params"], sort_keys=True),
             "source": "both" if in_old and in_cur else "earlier study" if in_old else "current plan",
             "versions": ",".join(sorted(v for v in (e["versions"] if e else set()))) + (("," if e else "") + "current" if in_cur else ""),
             "old_boards": ",".join(b for b in BOARDS + ("FS",) if e and b in e["boards"]), "old_label": " || ".join(f"{b}: {e['labels'][b]}" for b in BOARDS + ("FS",) if e and b in e["labels"])}
        for (ver, board), (dev, test) in (e["scores"].items() if e else []):
            r[f"{ver}_{board}_dev_macro_f1"] = "" if dev is None else f"{dev:.4f}"
            r[f"{ver}_{board}_test_macro_f1"] = "" if test is None else f"{test:.4f}"
        rows.append(r)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


# -------------------------------------------------------------------------------------------------------------------------------- the results document
def f3(x: Any) -> str:
    return "" if x is None else f"{x:.3f}"


def pc(x: Any) -> str:
    return "" if x is None else f"{100 * x:.1f}%"


def table(header: List[str], rows: List[List[Any]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


OLD = "*older data: a different frame, different folds and 2,228 to 6,676 incidents (see the incidents column of the table in section 1) of devices with a monitored history; not comparable with the numbers of this project.*"


def results_md(archive: Dict[Path, Dict[str, Any]], cfg: Dict[str, Any]) -> str:
    u = union(archive)
    chk = check(archive, cfg)
    by_ver: Dict[str, List[Path]] = defaultdict(list)
    for p in archive:
        by_ver[version_of(p)].append(p)
    L: List[str] = ["# Earlier fix-classifier studies: the settings and their old results (older data)", "",
                    "Generated by `docs/build_log/scripts/fix_grid_union.py` (STEP 3B item 1). Every number below comes from a file of `_archive/`; none was produced by this project. " + OLD, "",
                    "## 1. What was found, and where", "",
                    "The 1,933-setting study named in PLAN 8.2 is **Study 7, the root-cause memory** (`_archive/old_src/orion_ew/selection/root_cause.py`, `explain/memory.py`; fix classes are the "
                    "close-note root causes). It ran on three boards (`boards.B` 307 settings, `boards.C` 813, `boards.Cd` 813 = 1,933) and also on 11 feature sets x 33 settings (`feature_set_rows`, 363; not part of the 1,933, see 5). "
                    "Every file below holds the same 1,933 (board, configuration) pairs; they differ in data and folds only.", ""]
    rows = []
    for p, body in archive.items():
        v = version_of(p)
        rows.append([f"`{p.relative_to(ROOT).as_posix()}`", v, ", ".join(body["dev_weeks"]), str(body["test_week"])[:60], f"{sum(body['class_counts'].values()):,}",
                     "/".join(str(len(body["boards"][b])) for b in BOARDS), hashlib.md5(json.dumps(sorted(json.dumps(r["cfg"], sort_keys=True) + b for b in BOARDS for r in body["boards"][b])).encode()).hexdigest()[:8]])
    L += [table(["file (older data)", "version", "development folds", "report fold", "incidents", "settings B/C/Cd", "grid hash"], rows), "",
          f"`{len(archive)}` files, one grid hash: the grid was never changed between v4 and v5. v4 = development weeks W35, W36 and the report week W37 (files under `reports_old/v4/tuning`, `outputs/tuning` with its "
          "`runs/2026-10-09`, `2026-10-10`, `2026-10-10_120250`, `2026-10-12`, `outputs/tuning_pre_v4`, `artifacts/pre_d11/tuning`, `artifacts/pre_topup/tuning`; the number of incidents differs from run to run, 2,228 in `artifacts/pre_d11` and `runs/2026-10-09`, 2,745 in `artifacts/pre_topup`, `runs/2026-10-10*` and `tuning_pre_v4`, 3,013 in the 2026-10-12 run and `reports_old/v4`); "
          "v5 = four forward folds W36 to W39 (`outputs/tuning_v5` with `runs/2026-10-23`, `outputs/tuning_v5.1` with `runs/2026-10-23`, and the v5 smoke run `outputs/tuning_v5_smoke` with `runs/2026-10-22`, which used a 1% slice).", "",
          "**v6 has no fix study.** `outputs/tuning_v6`, `outputs/tuning_v6_smoke`, `outputs/tuning_v6r_2026-10-23` and `reports_old/v6*` hold only the window, predictor, calibration, onset and profile studies "
          "(`1_windows`, `2_predictor`, `8_calibration`, `9_onset`, `10_profile`); no `7_root_cause_*` file exists for v6.", "",
          "Other places that mention the study but hold no second grid: `_archive/docs_old/old/MENTOR_SETTINGS_v4.md` (sections 9 and 10: 307 and 813 settings, the same grid), `MENTOR_SETTINGS_v5.md`, "
          "`_archive/docs_old/thesis/MENTOR_SETTINGS.md` (v5.1), `_archive/docs_old/thesis/MODEL_SELECTION_REGISTER.md` and `.json` (selection tables of the runs), `_archive/docs_old/full_report/A03_tuning_studies.md` (section on Study 7), "
          "`_archive/old_root/THESIS_STATUS.md` (the \"715 settings\" figure was wrong, \"study 7 has 1,933\"), `_archive/results_history/all_results.csv` (only the v5 and v5.3 single results, below). "
          "`_archive/reports_old/v5/ticket_side/results.json` and `v5.3/ticket_side/results.json` hold one likely-fix result each (a text model on 191,789 training tickets), not a grid.", "",
          "## 2. The union of the settings", "",
          f"{chk['entries']:,} archived entries ({len(archive)} files x 1,933 (board, configuration) pairs) reduce to **{chk['union']:,} distinct settings** of the contest. Duplicates removed:", ""]
    cnt_b = Counter()
    for k, bs in chk["boards_of"].items():
        cnt_b[bs] += 1
    L += [table(["boards that hold the setting (older data)", "distinct settings"], [[", ".join(k), n] for k, n in sorted(cnt_b.items())]), "",
          "A setting of the telemetry-only methods without a prior blend is on the boards B and C (204 settings: 180 similarity + 24 classifier configurations); 1,933 - 204 = 1,729 distinct (board-scope, configuration) pairs. "
          "The device-scope board Cd is kept apart: it scores the same methods on other validation tickets, so its 813 settings are 813 further settings (candidates ending `_device`).", "",
          "By candidate of `configs/contests/fix_classifier.yaml`:", ""]
    L += [table(["candidate", "settings from the earlier study (older data)"], [[c, n] for c, n in sorted(chk["by_candidate"].items())]), "",
          f"{len(chk['overlap_with_current'])} of the {chk['union']:,} are also settings that the contest already had before this step (the first plan or EXTENDED_GRIDS): "
          + ", ".join(f"`{k.split('|')[0]}` {json.dumps(g['params'], sort_keys=True)}" for k in chk["overlap_with_current"] for g in settings_with_ids(cfg) if g["key"] == k) + ". They exist once and carry the versions v4, v5 and current in `FIX_GRID_UNION.csv`.", "",
          "The plan's \"15 similarity measures, 26 classifiers\": the files hold 15 similarity measures (3 Jaccard, 3 distances, 3 PCA, importance, 2 NCA, 3 random-forest proximity) and **24** telemetry classifier configurations "
          "(floor 1, Gaussian NB 1, logistic regression 6, random forest 8, extra trees 4, boosting 4) plus 11 text classifier configurations (logistic regression 8, complement NB 3). "
          "**The 26 is a stale number in a docstring**: `_archive/old_src/orion_ew/selection/root_cause.py:5` says \"26 classifier configurations\" while `TELEMETRY_CLASSIFIERS` (`explain/memory.py:275`) holds 24; "
          "the later code audit lists it as an error (`_archive/docs_old/full_report/B02_code_tuning.md:838`, `A03_tuning_studies.md:1088`, `A04_research_and_ticket_side.md:1755`, `A05_safeguards_config_results.md:983`: \"has 24\"), and the plan copied it "
          "(`_archive/AG2_partial/PLAN.md.pre_AG4:479`). All 24 + 11 are built.", ""]
    # results per version
    L += ["## 3. Old results of each version", ""]
    reps = {"v4": ROOT / "_archive" / REPRESENTATIVE["v4"], "v5": ROOT / "_archive" / REPRESENTATIVE["v5"]}
    reps["v5.1"] = ROOT / "_archive/outputs/tuning_v5.1/7_root_cause_results.json"
    reps["v5-smoke"] = ROOT / "_archive/outputs/tuning_v5_smoke/7_root_cause_results.json"
    for ver, path in reps.items():
        body = archive[path]
        L += [f"### {ver} (older data): `{path.relative_to(ROOT).as_posix()}`", "", OLD,
              f"Development folds {', '.join(body['dev_weeks'])}; report fold: {body['test_week']}. Selection: highest mean macro-F1 among the configurations whose development top-1 and top-3 accuracy reach the class-prior floor's.", ""]
        for b in BOARDS:
            rows_b = body["boards"][b]
            ex = body["extra"][b]
            L += [f"**Board {BOARD_TEXT[b]}**, {len(rows_b)} settings, constraint met: {ex['constraint_met']}. Winner: `{ex['chosen']}`.", ""]
            L += [table(["rule (older data)", "setting", "dev macro-F1", "dev top-1", "dev top-3", "report macro-F1", "report top-1", "report top-3"],
                        [[name, f"`{r['label']}`", f3(r["dev_macro_f1"]), pc(r["dev_acc1"]), pc(r["dev_acc3"]), f3(r["test_macro_f1"]), pc(r["test_acc1"]), pc(r["test_acc3"])] for name, r in ex["rules"].items()]), ""]
            best: Dict[str, Dict[str, Any]] = OrderedDict()
            for r in sorted(rows_b, key=lambda r: -r["dev_macro_f1"]):
                best.setdefault(r["family"], r)
            L += [f"Best setting of each method family on board {b} (older data):", "",
                  table(["family", "best setting", "dev macro-F1", "dev top-1", "dev top-3", "report macro-F1", "report top-3", "settings in the family"],
                        [[fam, f"`{r['label']}`", f3(r["dev_macro_f1"]), pc(r["dev_acc1"]), pc(r["dev_acc3"]), f3(r["test_macro_f1"]), pc(r["test_acc3"]), sum(1 for x in rows_b if x["family"] == fam)]
                         for fam, r in best.items()]), ""]
            top = sorted(rows_b, key=lambda r: -r["dev_macro_f1"])[:10]
            L += [f"Ten best settings on board {b} by development macro-F1 (older data):", "",
                  table(["setting", "dev macro-F1", "dev top-1", "dev top-3", "report macro-F1"], [[f"`{r['label']}`", f3(r["dev_macro_f1"]), pc(r["dev_acc1"]), pc(r["dev_acc3"]), f3(r["test_macro_f1"])] for r in top]), ""]
        fs = body["extra"].get("feature_sets", {})
        L += [f"Feature-set study (older data, not part of the 1,933): {fs.get('n_cases')} cases with extra-table data; adopted extra tables: {fs.get('adopt') or 'none'}; winner `{fs.get('winner')}`.", ""]
    # the other runs
    L += ["### The other runs of the same grid (older data)", "", OLD, "",
          table(["file", "version", "incidents", "board B winner", "board C winner", "board Cd winner"],
                [[f"`{p.relative_to(ROOT).as_posix()}`", version_of(p), f"{sum(b['class_counts'].values()):,}", f"`{b['extra']['B']['chosen']}`", f"`{b['extra']['C']['chosen']}`", f"`{b['extra']['Cd']['chosen']}`"]
                 for p, b in archive.items()]), "",
          "## 4. The single likely-fix results of v5 and v5.3 (older data)", "", OLD, ""]
    rows = []
    for name in ("v5", "v5.3"):
        d = json.loads((ROOT / "_archive" / "reports_old" / name / "ticket_side" / "results.json").read_text(encoding="utf-8"))["likely_fix"]
        rows.append([f"`_archive/reports_old/{name}/ticket_side/results.json`", name, d["classes"], f"{d['train_tickets']:,}", f"{d['score_tickets']:,}", f3(d["macro_f1"]), pc(d["top1_accuracy"]), pc(d["top3_accuracy"]),
                     pc(d["baseline_top1_accuracy"])])
    L += [table(["file (older data)", "version", "classes", "training tickets", "scored tickets (W40-W41)", "macro-F1", "top-1", "top-3", "always the most common fix: top-1"], rows), "",
          "## 5. The feature-set study (older data), built in STEP 3C", "", OLD, "",
          f"Each file also holds `feature_set_rows`: {chk['fs_entries'] // len(archive)} rows = 11 feature sets x 33 method settings (9 methods of the panel `FS_PANEL`: nearest past incidents with NCA 10 dims k 3 uniform, NCA 30 dims k 10, "
          "Manhattan k 10, importance-weighted k 10, random-forest proximity leaf 5 k 20, all by similarity except the first; random forest, logistic regression C 0.1, boosting, and the floor; each with the prior blends 0, 0.2, 0.4, 0.6; "
          "the floor has no blend), on the device-scope cases that have extra-table data. A feature set is a set of inputs: the 135 core inputs (15 readings x 9 summaries), the 28 extra metrics (28 x 9 summaries) of eight groups, or both. "
          f"They are the `feature_set` setting of the candidates `*_device_extra` ({chk['fs_union']} distinct settings: the floor method of the 11 sets is one setting; {chk['fs_union'] - 1} = 11 x 32). "
          "Inputs: `src/ew/classifiers/fix_extra.py` (daily values from the raw tables of `data/raw/orion`, one window per case row).", ""]
    for ver, path in reps.items():
        fs = archive[path]["extra"]["feature_sets"]
        best = fs["best_per_set"]
        L += [f"### {ver} (older data): `{path.relative_to(ROOT).as_posix()}`", "",
              f"{fs.get('n_cases')} cases with extra data of {fs.get('n_cases_all')} device-scope cases; adopted extra tables: {fs.get('adopt') or 'none'}; winner `{fs.get('winner')}`; gain over base {f3(fs.get('gain'))}. "
              "Best setting of each feature set (floor rule: top-1 and top-3 not below the floor's):", "",
              table(["feature set", "best setting", "dev macro-F1", "dev top-1", "dev top-3", "report macro-F1", "report top-3"],
                    [[name, f"`{r['label']}`", f3(r["dev_macro_f1"]), pc(r["dev_acc1"]), pc(r["dev_acc3"]), f3(r["test_macro_f1"]), pc(r["test_acc3"])] for name, r in best.items() if r]), ""]
    L += ["## 6. Not built from the earlier study", "",
          "- Reference-incident quality (`ref_p5`, `ref_hit3`) was a second metric of the earlier study; this contest decides by macro-F1 with a top-3 floor only.", ""]
    return "\n".join(L)


def main() -> None:
    archive = load_archive()
    cfg = contest_cfg()
    chk = check(archive, cfg)
    n = write_csv(archive, cfg)
    OUT_MD.write_text(results_md(archive, cfg), encoding="utf-8")
    print(f"files {len(archive)}; union {chk['union']}; feature-set union {chk['fs_union']}; contest settings {chk['grid']} (csv rows {n}); marked {chk['marked']}; overlap with the current plan {len(chk['overlap_with_current'])}")


if __name__ == "__main__":
    main()
