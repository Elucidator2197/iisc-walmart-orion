"""The report builder on synthetic results (AG8, gate G7). Every test runs on a temporary root: the `built_report` fixture copies the fake results of
tests/fixtures/report_root.py and the report built from them (once per session) into it; nothing real is read or written. Rows count by status, the way the fake
rows' fake hashes allow (`report_root.counted_by_status`)."""

import json
import os

import pandas as pd
import pytest

from ew.core import config, paths
from ew.report import command, manifest as MF, registry, verify as VF
from ew.report.cell import is_number_text
from ew.report.sources import Sources
from tests.fixtures import report_root

NOT_BUILT = {"feature_list", "linking_funnel", "feature_construction", "permutation_importance", "feature_drift"}
BANNED = "base" + "line"                  # the word rule 8 forbids, written in two pieces so that no file of the project spells it


def build_report(scale="full"):
    cfg = config.load_section("report")
    return command.build(scale, src=Sources(scale, cfg["report"], reasons_of=report_root.counted_by_status), cfg=cfg)


def report_out(scale="full"):
    """The outcome of the report already on disk (the manifest and the G7 check it saved)."""
    check = pd.read_csv(paths.get_report_check_path(scale), dtype=str, keep_default_na=False)
    return command.Outcome(MF.read(scale), check, [])


def read_item(item, scale="full"):
    base = paths.get_report_dir(scale)
    data = pd.read_csv(base / item["data_file"], dtype=str, keep_default_na=False)
    side = pd.read_csv(base / item["keys_file"], dtype=str, keep_default_na=False)
    return data, side


def table(table_id):
    return pd.read_csv(paths.get_report_table_path(table_id), dtype=str, keep_default_na=False)


def numeric_cells(data):
    return {(str(i), c) for i in data.index for c in data.columns if data.at[i, c].strip() and is_number_text(data.at[i, c])}


def test_every_item_is_built_or_says_why(built_report):
    out, cfg = report_out(), config.load_section("report")
    m = out.manifest
    assert set(m["status"]) <= {MF.BUILT, MF.NOT_BUILT}, m[~m["status"].isin([MF.BUILT, MF.NOT_BUILT])][["id", "status", "reason"]]
    not_built = set(m[m["status"] == MF.NOT_BUILT]["id"])
    assert not_built == NOT_BUILT, m[m["status"] == MF.NOT_BUILT][["id", "reason"]]
    assert all(m[m["status"] == MF.NOT_BUILT]["reason"].str.len() > 20)
    assert len(m) == len(cfg["tables"]) + len(cfg["figures"])
    assert not (out.check["status"] == "fail").any()
    assert registry.problems(cfg) == []


def test_g7_every_numeric_cell_has_a_sidecar_entry(built_report):
    built_items = report_out().manifest[report_out().manifest["status"] == MF.BUILT]
    assert len(built_items) >= 30
    total = 0
    for _, item in built_items.iterrows():
        data, side = read_item(item)
        cells = numeric_cells(data)
        entries = set(zip(side["row"], side["column"]))
        assert cells == entries, f"{item['id']}: cells without an entry {sorted(cells - entries)[:3]}, entries without a cell {sorted(entries - cells)[:3]}"
        assert (side["keys"] != "").all(), item["id"]
        total += len(cells)
        assert int(item["numeric_cells"]) == len(cells)
    assert total > 1000


def test_every_citation_names_a_counted_row_or_a_file(built_report):
    out = report_out()
    src = Sources("full", reasons_of=report_root.counted_by_status)
    kinds = {"row": 0, "file": 0, "csv": 0}
    for _, item in out.manifest[out.manifest["status"] == MF.BUILT].iterrows():
        _, side = read_item(item)
        scales = tuple(item["scales"].split(";"))
        for keys in side["keys"]:
            for key in keys.split(";"):
                if key.startswith("file:"):
                    kinds["file"] += 1
                    assert src.json_file(key[5:].partition("#")[0]) is not None
                elif key.startswith("csv:"):
                    kinds["csv"] += 1
                    assert src.csv_file(key[4:]) is not None
                else:
                    kinds["row"] += 1
                    store = key.rsplit(":", 1)[0]
                    frames = [src.locked(only_ok=False)] if store == src.locked_store() else [src.everything(store, s) for s in scales]
                    rows = pd.concat([f for f in frames if len(f)])
                    hit = rows[rows["cite"] == key]
                    assert len(hit) == 1, key
                    assert hit.iloc[0]["status"] == "ok" or item["uses"] in ("stored", "record"), key
    assert kinds["row"] > 1000 and kinds["file"] > 0 and kinds["csv"] > 0


def test_a_smoke_row_is_never_in_a_full_report(built_report):
    w = report_root.Writer()
    pc, day, y = report_root.fold_rows("2026-W39")
    s = report_root.scores(y, 3.0, 1)
    preds = pd.DataFrame({"pc_key": pc, "ref_day": day, "label": y, "score": s})
    w.add("predictor", "xgboost", {"smoke_only": True}, "2026-W39", 0, report_root.layer_metrics(y, s, 0), preds, scale="smoke")
    src = Sources("full", reasons_of=report_root.counted_by_status)
    assert "xgboost" not in set(src.counted("predictor")["candidate"])
    assert "xgboost" not in set(src.everything("predictor")["candidate"])
    assert "xgboost" in set(Sources("smoke", reasons_of=report_root.counted_by_status).counted("predictor")["candidate"])
    out = build_report()
    assert out.ok
    for _, item in out.manifest[out.manifest["status"] == MF.BUILT].iterrows():
        data, _ = read_item(item)
        assert "xgboost" not in " ".join(data.astype(str).to_numpy().ravel()), item["id"]


def test_a_smoke_report_goes_to_its_own_folders(built_report):
    out = build_report("smoke")
    built_ids = set(out.manifest[out.manifest["status"] == MF.BUILT]["id"])
    assert built_ids == {"vector_database", "data_problems"}, "the fake results hold no smoke rows: only the tables that read files (the library check, the EDA checks) can be built"
    assert paths.get_report_manifest_path("smoke").parent.name == "_smoke"
    assert paths.get_results_doc_path("smoke").is_file() and paths.get_results_doc_path("smoke").parent.name == "_smoke"
    assert paths.get_report_manifest_path("full").is_file(), "the full report was not touched"
    smoke_text = paths.get_results_doc_path("smoke").read_text(encoding="utf-8")
    assert "Scale of this report: smoke." in smoke_text and "only show that the code runs and are not results" in smoke_text
    assert "This is a smoke report" not in paths.get_results_doc_path("full").read_text(encoding="utf-8")
    assert out.ok


def test_a_rebuild_on_the_same_results_changes_nothing(built_report):
    base = paths.get_reports_dir().parent

    def snapshot():
        return {str(p): (p.stat().st_mtime_ns, p.stat().st_size) for sub in ("reports", "docs") for p in (base / sub).rglob("*") if p.is_file()}
    before = snapshot()
    assert len(before) > 60
    assert build_report().ok
    assert snapshot() == before


def test_results_md_lists_every_item_and_holds_the_tables(built_report):
    out, cfg = report_out(), config.load_section("report")
    text = paths.get_results_doc_path("full").read_text(encoding="utf-8")
    assert text.startswith("# Results")
    for e in cfg["tables"] + cfg["figures"]:
        assert f"`{e['id']}`" in text
    assert text.count("Not built:") == len(NOT_BUILT)
    for _, item in out.manifest[(out.manifest["status"] == MF.BUILT) & (out.manifest["kind"] == "table")].iterrows():
        data, _ = read_item(item)
        assert "| " + " | ".join(data.iloc[0].astype(str)) + " |" in text, item["id"]
    assert "reports/tables/" in text.replace("\\", "/")
    assert BANNED not in text.lower()


def test_missing_results_are_not_built_not_invented(temp_root):
    out = build_report()
    assert not out.problems and out.ok
    assert set(out.manifest["status"]) == {MF.NOT_BUILT}
    assert (out.manifest["reason"].str.len() > 10).all()
    assert not list(paths.get_report_tables_dir().glob("*.csv")) if paths.get_report_tables_dir().exists() else True


def test_the_ticket_side_table_names_the_simple_rule_when_it_wins(built_rule):
    out = build_report()
    assert out.ok
    data = table("ticket_side")
    fix = data[data["task"] == "Fix class of a ticket"]
    assert list(fix["role"]) == ["winner", "simple rule", "best other method"]
    assert fix.iloc[0]["method"] == "most_common_fix" and fix.iloc[0]["mcnemar_p"].startswith("n/a")
    assert is_number_text(fix.iloc[2]["mcnemar_p"])
    issue = data[data["task"] == "Issue type of an alert"]
    assert list(issue["role"]) == ["winner", "simple rule"] and issue.iloc[1]["method"] == "most common class"
    locked = out.manifest[out.manifest["id"] == "locked_test"].iloc[0]
    assert locked["status"] == MF.NOT_BUILT and "have not run" in locked["reason"]


def test_the_ticket_side_table_tests_the_winner_against_the_simple_rule(built_report):
    data = table("ticket_side")
    fix = data[data["task"] == "Fix class of a ticket"]
    assert list(fix["role"]) == ["winner", "simple rule"]
    assert fix.iloc[0]["method"] == "text_logistic" and is_number_text(fix.iloc[0]["mcnemar_p"])
    assert float(fix.iloc[0]["top1"]) > float(fix.iloc[1]["top1"])


def test_a_failed_row_is_listed_but_never_counted(built_report):
    status = table("status_counts").set_index("contest")
    assert status.loc["calibration", "skipped"] != "-" and status.loc["calibration", "counted"] != status.loc["calibration", "stored"]
    cal = table("calibration")
    assert set(cal["folds"]) == {"3"}, "the first fold cannot be calibrated: its rows are skipped and not counted"
    vdb = table("vector_database")
    study = vdb[vdb["part"] == "index study"]
    assert len(study) == 1 and study.iloc[0]["status"].startswith("not measured: no HNSW job ran")
    assert (study.iloc[0][["recall_at_10", "p95_query_ms"]] == "n/a").all()
    assert set(vdb[vdb["part"] == "index library"]["method"]) == {"hnswlib", "faiss-cpu"}


def test_the_dev_to_full_check_marks_a_family_whose_first_place_changed(built_report):
    d = table("dev_to_full")
    verdict = {(r.contest, r.family): r.verdict for r in d.itertuples()}
    assert verdict[("gap", "gap_forest")] == "dev screen not trusted"
    assert verdict[("window", "window_forest")] == "dev screen not trusted"
    assert verdict[("predictor", "logistic_regression")] == "trusted"
    assert verdict[("fusion", "average")] == "pending full scale"
    assert (d["verdict"] != "").all()


def test_layers_beside_simple_rules_and_the_sequence_note(built_report):
    m = table("measures_per_layer")
    assert list(m["kind"]).count("layer") == 6 and list(m["kind"]).count("reference") == 4
    seq = m[m["layer"].str.startswith("Sequence")].iloc[0]
    assert "restricted, matched, not served" in seq["note"]
    assert (m["layer"] == "A+B").any() and is_number_text(m[m["layer"] == "A+B"].iloc[0]["roc_auc"])
    assert BANNED not in " ".join(m.astype(str).to_numpy().ravel()).lower()


def test_significance_pairs_layers_on_shared_rows(built_report):
    s = table("significance")
    a_vs_b = s[s["comparison"] == "A against B"]
    assert list(a_vs_b["fold"]) == report_root.FOLDS + ["all folds"]
    one = a_vs_b.iloc[0]
    assert float(one["auc_a"]) - float(one["auc_b"]) == pytest.approx(float(one["difference"]), abs=2e-4)
    assert float(a_vs_b.iloc[-1]["ci_low"]) <= float(a_vs_b.iloc[-1]["mean_gain"]) <= float(a_vs_b.iloc[-1]["ci_high"])


def test_the_locked_test_table_lists_every_model_and_the_statement(built_report):
    out = report_out()
    item = out.manifest[out.manifest["id"] == "locked_test"].iloc[0]
    assert item["status"] == MF.BUILT
    d = table("locked_test")
    assert list(d["model"]) == ["B", "A+B", "A", "B", "A+B", "A"] and list(d["set"]) == ["locked test"] * 3 + ["live check"] * 3
    assert d.iloc[1]["status"].startswith("skipped: A+B was not adopted") and d.iloc[1]["roc_auc"] == "n/a"
    assert all(s.startswith("sha256:") for s in d["frozen_model"])
    assert "scored on these weeks once, on 23 Oct 2026" in item["note"]
    text = paths.get_results_doc_path("full").read_text(encoding="utf-8")
    assert "scored on these weeks once, on 23 Oct 2026" in text


def test_the_config_lists_are_checked_before_anything_is_built():
    cfg = config.load_section("report")
    assert registry.problems(cfg) == []
    bad = {**cfg, "figures": [e for e in cfg["figures"] if e["thesis"] != "T42 figure 7"] + [dict(cfg["figures"][0])],
           "tables": cfg["tables"] + [{"id": "x", "title": "x", "builder": "no_such_builder", "thesis": ""}]}
    problems = registry.problems(bad)
    assert any("thesis figure 7 has no entry" in p for p in problems)
    assert any("listed twice" in p for p in problems)
    assert any("no_such_builder" in p for p in problems)
    refused = command.build("full", cfg=bad)
    assert refused.problems and not refused.ok and refused.manifest.empty
    assert any("problem" in line for line in command.summary(refused, "full"))


def test_the_thesis_items_are_all_listed_once():
    cfg = config.load_section("report")
    th = cfg["report"]["thesis"]
    assert sorted(registry.thesis_numbers(cfg["figures"], th["figure_prefix"])) == list(range(1, int(th["figures"]) + 1))
    assert sorted(registry.thesis_numbers(cfg["tables"], th["table_prefix"])) == list(range(1, int(th["tables"]) + 1))
    assert BANNED not in (paths.get_root() / "configs" / "report.yaml").read_text(encoding="utf-8").lower()


# ---------------------------------------------------------------------------------------------- G7 refuses what it must refuse
def verify_again(scale="full"):
    return VF.verify(scale, Sources(scale, reasons_of=report_root.counted_by_status), MF.read(scale))


def first_built(manifest, table_id):
    return manifest[manifest["id"] == table_id].iloc[0]


def rewrite(path, fn):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    fn(df)
    df.to_csv(path, index=False, lineterminator="\n")


def test_g7_passes_on_what_the_builder_wrote(built_report):
    chk = verify_again()
    assert VF.passed(chk) and (chk["status"] == "ok").sum() == (report_out().manifest["status"] == MF.BUILT).sum()
    assert (chk[chk["status"] == "ok"]["rederived"].astype(int) > 0).sum() > 15, "most items repeat an operation on the stored rows"


def test_g7_refuses_a_number_without_a_sidecar_entry(built_report):
    item = first_built(report_out().manifest, "measures_per_layer")
    rewrite(paths.get_report_dir() / item["keys_file"], lambda d: d.drop(index=3, inplace=True))
    chk = verify_again()
    bad = chk[(chk["status"] == "fail") & (chk["id"] == "measures_per_layer")]
    assert len(bad) >= 2 and bad["reason"].str.contains("has no sidecar entry").any()
    assert not VF.passed(chk)


def test_g7_refuses_a_number_typed_into_a_table(built_report):
    item = first_built(report_out().manifest, "calibration")
    rewrite(paths.get_report_dir() / item["data_file"], lambda d: d.__setitem__("role", ["12.5"] * len(d)))
    chk = verify_again()
    assert ((chk["id"] == "calibration") & (chk["status"] == "fail") & chk["reason"].str.contains("no sidecar entry")).any()


def test_g7_refuses_a_number_changed_after_the_sidecar_was_written(built_report):
    item = first_built(report_out().manifest, "measures_per_layer")
    rewrite(paths.get_report_dir() / item["data_file"], lambda d: d.__setitem__("roc_auc", ["0.9999"] * len(d)))
    chk = verify_again()
    assert ((chk["id"] == "measures_per_layer") & (chk["status"] == "fail") & chk["reason"].str.contains("but the sidecar says")).any()


def test_g7_refuses_a_key_that_names_no_row_or_a_row_that_does_not_count(built_report):
    out = report_out()
    item = first_built(out.manifest, "measures_per_layer")
    rewrite(paths.get_report_dir() / item["keys_file"], lambda d: d.__setitem__("keys", d["keys"].str.replace("predictor:", "predictor:ffffffffffffffff;predictor:", n=1, regex=False)))
    assert ((verify_again()["reason"]).str.contains("no stored row predictor:ffffffffffffffff")).any()
    skipped = Sources("full", reasons_of=report_root.counted_by_status).everything("calibration")
    skipped = skipped[skipped["status"] == "skipped"].iloc[0]["cite"]
    item2 = first_built(out.manifest, "calibration")
    rewrite(paths.get_report_dir() / item2["keys_file"], lambda d: d.__setitem__("keys", d["keys"] + ";" + skipped))
    assert ((verify_again()["reason"]).str.contains("does not count")).any()


def test_g7_repeats_the_operation_on_the_stored_rows(built_report):
    """A stored metric changed after the report was built: the number in the table no longer follows from its rows."""
    rows = Sources("full", reasons_of=report_root.counted_by_status).counted("predictor")
    row = rows[rows["candidate"] == "dummy_prior"].iloc[0]
    part = paths.get_row_part_path("predictor", row["key"])
    body = json.loads(part.read_text(encoding="utf-8"))
    metrics = json.loads(body["metrics_json"])
    metrics["roc_auc"] = 0.123456
    body["metrics_json"] = json.dumps(metrics)
    part.write_text(json.dumps(body), encoding="utf-8")
    chk = verify_again()
    assert ((chk["status"] == "fail") & chk["reason"].str.contains("over the cited rows is")).any()


def test_g7_repeats_the_operation_on_a_csv_and_a_json_file(built_report):
    eda = paths.get_results_dir() / "eda" / "log_availability_by_label.csv"
    rewrite(eda, lambda d: d.__setitem__("gap_counts", [0.5] * len(d)))
    kg = paths.get_results_dir() / "kg" / "winner.json"
    body = json.loads(kg.read_text(encoding="utf-8"))
    body["settings"][1]["mcnemar_p"] = 0.5
    kg.write_text(json.dumps(body), encoding="utf-8")
    chk = verify_again()
    assert ((chk["id"] == "data_problems") & (chk["status"] == "fail")).any()
    assert ((chk["id"] == "kg_methods") & (chk["status"] == "fail") & chk["reason"].str.contains("holds")).any()


def test_an_orphan_file_is_reported_and_left_in_place(built_report):
    stray = paths.get_report_tables_dir() / "old_table.csv"
    stray.write_text("a\n1\n", encoding="utf-8")
    chk = verify_again()
    assert ((chk["status"] == "orphan") & (chk["id"] == "tables/old_table.csv")).any()
    assert stray.is_file() and VF.passed(chk)
