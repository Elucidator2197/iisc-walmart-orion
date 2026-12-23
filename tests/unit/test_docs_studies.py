"""Tests of docs/STUDIES.md (AG8): one entry per contest of run_order, the question, the method (counts from the contest YAML), the result, the decision and the reason (read from
the winner file), every number recorded in docs/STUDIES.keys.csv with the file and pointer it came from, and a check that reads each one again. All on a temporary root with
winner files written by the tests; the real results/ and docs/ are never written. The last test reads copies of the real smoke winner files to prove every reader fits the
shape the contests really write."""

from __future__ import annotations

import copy
import json
import re
import shutil
import time

import pandas as pd
import pytest

from ew.core import config, paths
from ew.report import docs_readers as DR
from ew.report import docs_studies as DS

REAL_RESULTS = paths.get_root() / "results"
ORDER = [e["contest"] for e in config.load_project_config()["run_order"]]


def write_winner(contest, body, scale="full"):
    path = paths.get_winner_path(contest, scale)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def predictor_body(mean=0.8951905626134301, rule="tie_kept_top"):
    return {"setting": {"candidate": "logistic_regression", "family": "logistic_regression", "reference": False,
                        "params": {"C": 0.1, "class_weight": "balanced", "penalty": "l1", "hidden": [64, 32], "profile_codes": False}},
            "runner_up": {"candidate": "xgboost", "mean_metric": 0.8701234}, "rule": rule, "tie_flag": True,
            "numbers": {"mean_metric": mean, "fold_scores": {"2026-W38": 0.84, "2026-W39": 0.95}, "seeds": [0]}}


def detector_body():
    return {"winner": {"candidate": "ocsvm", "setting": {"gamma": "scale", "nu": 0.01}, "mean_metric": 0.8103448275862069, "fold_scores": {"2026-W39": 0.81}, "seeds": [0],
                       "reference": False},
            "top3": [{"candidate": "ocsvm"}, {"candidate": "iforest"}, {"candidate": "lof"}], "rule": "highest_mean", "tie_flag": False}


def fusion_body():
    return {"best_fusion_all_rows": {"setting": {"inputs": "top3", "method": "average"},
                                     "all_rows": {"mean_auc": 0.81, "mean_best_single_auc": 0.80, "gain": 0.01, "better_folds": 1, "folds": 4, "passed": False}},
            "passed_all_rows": False, "rule": {"min_gain": 0.02, "folds_better": 3}, "note": "one population"}


def gap_body():
    entry = lambda gap, mean, ref: {"setting": {"design": "r1", "gap_days": gap, "model": "reference"}, "mean_metric": mean, "reference": ref}      # noqa: E731
    return {"designs": {"r1": {"all": [entry(1, 0.9487, False), entry(3, 0.9483, True)], "reference": entry(3, 0.9483, True),
                               "rule": "switching_failed_kept_reference (gain=0.000442087, folds_better=1)", "gain_of_winner_over_reference": 0.0}},
            "default_changed": False, "note": "the agent never changes the default; the user decides"}


@pytest.fixture()
def written(temp_root):
    """Winner files of five contests (three shapes of selector/detector, a dict rule, a design study) on the temporary root; the other contests have none."""
    write_winner("predictor", predictor_body())
    write_winner("metric_detectors", detector_body())
    write_winner("fusion", fusion_body())
    write_winner("gap", gap_body())
    return temp_root


def keys():
    return pd.read_csv(paths.get_studies_keys_path("full"), dtype=str, keep_default_na=False)


def studies_by_name(scale="full"):
    return {s.contest: s for s in DS.build(scale)}


# ---------------------------------------------------------------------------------------------------- the words and the list of studies
def test_configs_studies_has_an_entry_for_every_contest_of_run_order_and_nothing_else():
    assert DS.problems() == []
    assert list(DS.settings()["studies"]) == [c for c in ORDER if c in DS.settings()["studies"]] and set(DS.settings()["studies"]) == set(ORDER)


def test_a_missing_entry_an_extra_entry_an_unknown_reader_and_a_digit_are_problems():
    cfg = copy.deepcopy(DS.settings())
    del cfg["studies"]["gap"]
    cfg["studies"]["no_such_contest"] = dict(cfg["studies"]["window"])
    cfg["studies"]["window"]["reader"] = "no_such_reader"
    cfg["studies"]["kg"]["question"] = "Is the top 3 better?"
    cfg["studies"]["macs"]["decides"] = ""
    text = " | ".join(DS.problems(cfg))
    assert "gap is in run_order but has no entry" in text and "no_such_contest has an entry" in text and "unknown reader 'no_such_reader'" in text
    assert "kg: the question holds a digit" in text and "macs: no decides" in text


def test_no_word_of_configs_studies_holds_a_digit():
    cfg = DS.settings()
    for contest, e in cfg["studies"].items():
        for k in ("title", "question", "decides"):
            assert not re.search(r"\d", e[k]), (contest, k)
    assert not any(re.search(r"\d", w) for w in cfg["rule_words"].values())


# ---------------------------------------------------------------------------------------------------- a study that has no winner file is not run
def test_a_contest_without_a_winner_file_is_listed_as_not_run_and_nothing_is_filled_in(temp_root):
    got = studies_by_name()
    assert list(got) == ORDER and {s.status for s in got.values()} == {DS.NOT_RUN}
    s = got["gap"]
    assert "not run at this scale" in s.result and "winner.json" in s.result and s.decision.startswith("none yet") and s.reason == "no rule has been applied yet"
    assert s.method and {k[1] for k in s.keys} == {"method"}                      # only the counts of the YAML are known


def test_the_unwritten_documents_are_all_not_run_and_their_check_passes(temp_root):
    info = DS.write("full")
    assert info["studies"] == len(ORDER) and info["read"] == 0 and info["not_run"] == len(ORDER) and info["unreadable"] == 0
    assert DS.verify("full") == []
    index = pd.read_csv(paths.get_studies_index_path("full"), dtype=str, keep_default_na=False)
    assert list(index["study"]) == ORDER and set(index["status"]) == {DS.NOT_RUN}


# ---------------------------------------------------------------------------------------------------- reading winner files
def test_a_selector_winner_is_read_into_result_decision_and_reason(written):
    s = studies_by_name()["predictor"]
    metric = config.load_contest_config("predictor")["metric"]
    assert s.status == DS.READ
    assert (f"winner logistic_regression (logistic_regression), setting C=0.1, class_weight=balanced, hidden=(64 32), penalty=l1, profile_codes=false, "
            f"mean {metric} 0.8952 over 2 fold(s); runner-up xgboost 0.8701; tie flag: yes") == s.result
    assert s.decision.startswith(DS.settings()["studies"]["predictor"]["decides"]) and s.decision.endswith("Outcome: logistic_regression is chosen")
    assert s.reason == DS.settings()["rule_words"]["tie_kept_top"] + ": tie_kept_top"


def test_a_detector_winner_names_the_best_three(written):
    s = studies_by_name()["metric_detectors"]
    assert s.status == DS.READ and "best three: ocsvm, iforest, lof" in s.result and "setting gamma=scale, nu=0.01" in s.result
    assert s.decision.endswith("Outcome: ocsvm is the best detector") and s.reason.endswith("highest_mean")


def test_a_rule_given_as_thresholds_is_written_out_with_its_numbers(written):
    s = studies_by_name()["fusion"]
    assert s.status == DS.READ
    assert "only under the add-on or switching rule: a gain of at least 0.0200 and better in at least 3 folds" in s.reason
    assert "best fusion: average on top3; mean ROC-AUC 0.8100, best single detector 0.8000, gain 0.0100, better in 1 of 4 fold(s)" in s.result


def test_a_rule_text_with_numbers_keeps_them_and_records_each(written):
    s = studies_by_name()["gap"]
    assert s.status == DS.READ
    assert "the challenger did not pass the switching rule, so the reference stays: switching_failed_kept_reference (gain=0.000442087, folds_better=1)" in s.reason
    rows = [k for k in s.keys if k[1] == "reason" and k[5].startswith("token")]
    assert [(k[3], k[5]) for k in rows if "rule" in k[5]] == [("0.000442087", "token0:designs.r1.rule"), ("1", "token1:designs.r1.rule")]


def test_the_numbers_of_a_setting_are_recorded_also_inside_a_list(written):
    s = studies_by_name()["predictor"]
    got = {k[5]: k[3] for k in s.keys if k[5].startswith("setting.params")}
    assert got == {"setting.params.C": "0.1", "setting.params.hidden[0]": "64", "setting.params.hidden[1]": "32"}


def test_the_counts_of_the_method_come_from_the_contest_yaml(temp_root):
    s = studies_by_name()["predictor"]
    cfg = config.load_contest_config("predictor")
    from ew.contest.grid import expand_grid
    settings = expand_grid(cfg)
    assert f"the YAML lists {len({x.candidate_name for x in settings})} candidate entries in {len({x.family for x in settings})} families and {len(settings)} settings" in s.method
    assert f"({sum(1 for x in settings if x.tier == 1)} in the first tier, {sum(1 for x in settings if x.tier == 2)} in the second tier;" in s.method
    assert not re.search(r"\bTier\b", s.method)


def test_a_count_of_one_is_written_in_the_singular(monkeypatch):
    monkeypatch.setattr(DS, "grid_counts", lambda cfg: {"candidates": 1, "families": 1, "total": 1, "tier1": 1, "tier2": 0})
    cfg = {"metric": "roc_auc", "selection": {"margin": 0.006}}
    text = DS.method_sentence(DR.Recorder("x", "configs/contests/x.yaml", cfg, "roc_auc"), cfg)
    assert text.startswith("the YAML lists 1 candidate entry in 1 family and 1 setting (1 in the first tier, 0 in the second tier;")
    assert DR.plural(1, "family", "families") == "family" and DR.plural(0, "family", "families") == "families" and DR.plural(2, "family", "families") == "families"


def test_a_winner_file_of_an_unknown_shape_is_unreadable_and_says_why(temp_root):
    write_winner("predictor", {"unexpected": 1})
    got = studies_by_name()
    assert got["predictor"].status == DS.UNREADABLE and "cannot read" in got["predictor"].result and "KeyError" in got["predictor"].result
    assert got["gap"].status == DS.NOT_RUN
    info = DS.write("full")
    assert info["unreadable"] == 1 and info["not_run"] == len(ORDER) - 1


# ---------------------------------------------------------------------------------------------------- the document and its check
def test_the_document_lists_every_study_in_order_with_the_five_parts(written):
    DS.write("full")
    doc = paths.get_studies_doc_path("full").read_text(encoding="utf-8")
    heads = re.findall(r"^## `([^`]+)`: ", doc, re.M)
    assert heads == ORDER
    for label in ("**Question.**", "**Method.**", "**Result.**", "**Decision.**", "**Reason.**"):
        assert doc.count(label) == len(ORDER), label
    assert "| `predictor` |" in doc and "| read |" in doc and "| not run |" in doc
    assert "Scale of this document: full." in doc and ("base" + "line") not in doc.lower()


def test_every_number_written_in_a_read_study_is_recorded_and_the_check_passes(written):
    DS.write("full")
    assert DS.unrecorded("full") == [] and DS.verify("full") == []
    k = keys()
    assert set(k["study"]) == set(ORDER)                                          # every study has recorded numbers (at least the counts of its method)
    assert set(k.columns) == set(DR.KEY_COLUMNS) and (k["source"] != "").all() and (k["pointer"] != "").all()
    assert {"configs/contests/predictor.yaml", "results/predictor/winner.json"} <= set(k["source"])
    index = pd.read_csv(paths.get_studies_index_path("full"), dtype=str, keep_default_na=False)
    counts = k.groupby("study").size()
    assert all(int(r.numbers) == counts[r.study] for r in index.itertuples(index=False))
    assert dict(zip(index["study"], index["status"]))["predictor"] == DS.READ


def test_a_number_added_to_the_document_by_hand_is_found(written):
    DS.write("full")
    path = paths.get_studies_doc_path("full")
    doc = path.read_text(encoding="utf-8")
    assert "over 2 fold(s)" in doc
    path.write_text(doc.replace("over 2 fold(s)", "over 3 fold(s)", 1), encoding="utf-8")
    found = DS.verify("full")
    assert any("predictor: the number 3 written in the result is not recorded" in f for f in found)
    assert any("predictor: 1 recorded number(s) are not in the document any more" in f for f in found)


def test_a_changed_winner_file_is_found_by_the_check(written):
    DS.write("full")
    write_winner("predictor", predictor_body(mean=0.5))
    found = DS.verify("full")
    assert any("predictor" in f and "the document says 0.8952" in f and "results/predictor/winner.json #numbers.mean_metric" in f for f in found), found


def test_a_changed_count_of_a_yaml_is_found_by_the_check(written):
    DS.write("full")
    path = paths.get_studies_keys_path("full")
    k = keys()
    row = k.index[(k["study"] == "predictor") & (k["pointer"] == "grid:total")][0]
    k.loc[row, "text"] = str(int(k.loc[row, "text"]) + 1)
    path.write_text(k.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    assert any("predictor / settings listed" in f and "says otherwise" in f for f in DS.verify("full"))


def test_a_pointer_that_names_nothing_is_found_by_the_check(written):
    DS.write("full")
    path = paths.get_studies_keys_path("full")
    k = keys()
    row = k.index[(k["study"] == "predictor") & (k["pointer"] == "numbers.mean_metric")][0]
    k.loc[row, "pointer"] = "numbers.no_such_field"
    path.write_text(k.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    assert any("cannot be read again (KeyError)" in f for f in DS.verify("full"))


def test_a_missing_file_of_the_document_is_a_failure(temp_root):
    assert len(DS.verify("full")) == 3 and all("does not exist" in f for f in DS.verify("full"))


def test_a_second_write_changes_nothing_and_leaves_the_files_as_they_were(written):
    first = DS.write("full")
    assert first["changed"] is True
    files = [paths.get_studies_doc_path("full"), paths.get_studies_keys_path("full"), paths.get_studies_index_path("full")]
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in files]
    time.sleep(0.02)
    assert DS.write("full")["changed"] is False
    assert [(p.read_bytes(), p.stat().st_mtime_ns) for p in files] == before


def test_a_smoke_document_reads_the_smoke_winner_and_goes_to_its_own_folder(temp_root):
    write_winner("predictor", predictor_body(), scale="smoke")
    DS.write("smoke")
    doc = temp_root / "docs" / "_smoke" / "STUDIES.md"
    assert doc.is_file() and not (temp_root / "docs" / "STUDIES.md").exists()
    assert "winner_smoke.json" in doc.read_text(encoding="utf-8") and "only show that the code runs" in doc.read_text(encoding="utf-8")
    assert DS.verify("smoke") == []
    assert (temp_root / "docs" / "_smoke" / "STUDIES.keys.csv").is_file() and (temp_root / "docs" / "_smoke" / "STUDIES.index.csv").is_file()


def test_the_paragraphs_of_a_document_are_split_by_study(written):
    DS.write("full")
    got = DS.paragraphs(paths.get_studies_doc_path("full").read_text(encoding="utf-8"))
    assert list(got) == ORDER and set(got["predictor"]) == {"method", "result", "decision", "reason"}
    assert got["predictor"]["result"].startswith("winner logistic_regression")


# ---------------------------------------------------------------------------------------------------- the readers on the shapes the contests really write
def _real_smoke_winners():
    return sorted(REAL_RESULTS.glob("*/winner_smoke.json"))


@pytest.mark.skipif(not list(REAL_RESULTS.glob("*/winner_smoke.json")), reason="no smoke winner files in results/ yet (make smoke)")
def test_every_reader_reads_the_real_smoke_winner_files_and_every_number_is_recorded(temp_root):
    """Copies of the real winner_smoke.json files go to the temporary root; none may be unreadable and every number must be recorded and check."""
    for f in _real_smoke_winners():
        target = paths.get_results_dir(f.parent.name) / f.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    got = studies_by_name("smoke")
    unreadable = {c: s.result for c, s in got.items() if s.status == DS.UNREADABLE}
    assert unreadable == {}
    assert sum(s.status == DS.READ for s in got.values()) == len(_real_smoke_winners())
    DS.write("smoke")
    assert DS.verify("smoke") == []
    for s in got.values():
        if s.status == DS.READ:
            assert s.result and s.decision and s.reason, s.contest
