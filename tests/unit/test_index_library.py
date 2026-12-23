"""AG8 decision 5: the index study uses hnswlib when it is installed, faiss-cpu is acceptable when it is not, and with neither installed the study is "not measured"
and says why. The check reads the environment only; the result is saved as a table and the decision of the vectordb contest carries it."""

from __future__ import annotations

import importlib.util
import json

import pandas as pd
import pytest

from ew.core import config, paths
from ew.explain import index_library as IL


def cfg_with(*libs):
    cfg = config.load_contest_config("vectordb")
    cfg["vector"]["index_libraries"] = [dict(zip(("name", "package", "module", "study_coded"), lib)) for lib in libs]
    return cfg


def fake_installed(monkeypatch, installed):
    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec", lambda m, *a, **k: object() if m in installed else (None if m in ("hnswlib", "faiss") else real(m, *a, **k)))
    monkeypatch.setattr(IL, "_version", lambda package: "9.9" if package in installed else "")


def test_the_yaml_lists_hnswlib_first_and_faiss_cpu_second():
    libs = config.load_contest_config("vectordb")["vector"]["index_libraries"]
    assert [l["name"] for l in libs] == ["hnswlib", "faiss-cpu"] and [l["study_coded"] for l in libs] == [True, False]


def test_hnswlib_is_used_when_it_is_installed(monkeypatch):
    fake_installed(monkeypatch, {"hnswlib", "faiss"})
    recs = IL.check()
    assert IL.used_library(recs) == "hnswlib" and [r["used"] for r in recs] == [True, False]
    assert recs[0]["version"] == "9.9" and "installed, but the study has no branch" in recs[1]["why"]


def test_faiss_cpu_is_acceptable_when_hnswlib_is_missing_and_its_branch_exists(monkeypatch):
    fake_installed(monkeypatch, {"faiss"})
    recs = IL.check(cfg_with(("hnswlib", "hnswlib", "hnswlib", True), ("faiss-cpu", "faiss", "faiss", True)))
    assert IL.used_library(recs) == "faiss-cpu" and recs[0]["why"] == "not installed" and recs[1]["used"]


def test_with_neither_library_the_study_is_not_measured_and_the_reason_names_both(monkeypatch):
    fake_installed(monkeypatch, set())
    recs = IL.check()
    assert IL.used_library(recs) is None and not any(r["installed"] for r in recs)
    msg = IL.not_measured_reason(recs)
    assert msg.startswith("not measured") and "hnswlib nor faiss-cpu" in msg and "hnswlib: not installed" in msg and "faiss-cpu: not installed" in msg


def test_installed_but_without_a_study_branch_does_not_count(monkeypatch):
    fake_installed(monkeypatch, {"faiss"})
    recs = IL.check()                                     # the real YAML: faiss-cpu is not coded
    assert IL.used_library(recs) is None and recs[1]["installed"] and not recs[1]["used"]


def test_the_check_is_saved_as_a_table(monkeypatch):
    fake_installed(monkeypatch, set())
    IL.write_check()
    t = pd.read_csv(paths.get_table_path("vectordb", "index_library"))
    assert list(t.columns) == IL.COLUMNS and list(t["library"]) == ["hnswlib", "faiss-cpu"] and not t["used"].any()


def test_the_vectordb_decision_carries_the_library_and_the_reason_when_nothing_ran(monkeypatch):
    from ew.explain import vector as VC
    fake_installed(monkeypatch, set())
    rules = {"metric": "recall_at_10", "margin": 0.006}
    from ew.contest.store import ResultStore
    rows = ResultStore("vectordb").compact()
    out = VC.decide_vector("vectordb", rows, "dev", rules)
    rec = json.loads(out.read_text())
    assert rec["status"] == "not measured" and rec["index_library"] is None and "hnswlib nor faiss-cpu" in rec["reason"]
    assert paths.get_table_path("vectordb", "index_library").is_file()


@pytest.mark.skipif(importlib.util.find_spec("hnswlib") is not None or importlib.util.find_spec("faiss") is not None, reason="a library is installed here")
def test_in_this_environment_neither_library_is_installed_so_the_study_is_not_measured():
    recs = IL.check()
    assert IL.used_library(recs) is None
