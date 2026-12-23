"""The small pieces that guard gate G7 (AG8), tested alone: the Cell and Table rules (a number needs the rows it comes from), the number format and the precision-aware
comparison, the CSV and JSON citations, the means over seeds and folds, the file writer and the bootstrap intervals. Nothing here reads or writes results/."""

import time

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from ew.evaluation import significance as SG
from ew.report import aggregate as AG
from ew.report import files as FL
from ew.report import intervals as IV
from ew.report import write as W
from ew.report.cell import cell, format_number, is_number_text, matches_text, number
from ew.report.table import SIDECAR_COLUMNS, Table, render_markdown


# ------------------------------------------------------------------------------------------------ number text
def test_format_number():
    assert format_number(7, 4) == "7"
    assert format_number(0.1234567, 4) == "0.1235"
    assert format_number(50.0, 0) == "50"
    assert format_number(0.04, 1) == "0.0"
    assert format_number(0.0, 4) == "0.0000"
    assert format_number(0.0001, 4) == "0.0001", "exactly the last decimal is still fixed notation"
    assert format_number(7.45e-09, 4) == "7.45e-09", "a small p-value is not shown as zero"
    assert format_number(-7.45e-09, 4) == "-7.45e-09"
    assert format_number(0.00009, 4) == "9.00e-05"
    assert format_number(-0.00001, 3) == "0.000", "no negative zero"
    assert format_number(0.00001, 1) == "0.0", "a cell with its own decimals stays in fixed notation"


def test_matches_text_compares_at_the_precision_shown():
    assert matches_text("0.1235", 0.1234567) and not matches_text("0.1236", 0.1234567)
    assert matches_text("0.12", 0.1234567)
    assert matches_text("7.45e-09", 7.4513e-09) and not matches_text("7.46e-09", 7.4513e-09)
    assert matches_text("0.0", 0.04) and matches_text("50", 50.0) and matches_text("50", 50)
    assert matches_text("0.000", -0.00001)
    assert not matches_text("n/a", 0.5) and not matches_text("", 0.5) and not matches_text("nan", 0.5)


def test_what_reads_as_a_number():
    assert all(is_number_text(t) for t in ("0", "-3", "0.5", "1e-9", "7.45e-09", " 12 "))
    assert not any(is_number_text(t) for t in ("", "n/a", "W39", "2026-W39", "nan", "inf", "-inf", None))


# ------------------------------------------------------------------------------------------------ Cell
def test_a_cell_needs_rows_a_known_operation_and_a_finite_number():
    c = cell(np.float64(0.5), ["a:1", "a:2", "a:1"], "how", "mean_rows", "m")
    assert c.keys == ("a:1", "a:2") and type(c.value) is float
    assert type(cell(np.int64(3), ["a:1"], "n", "count").value) is int
    assert cell(1, ["a:1"], "x", "csv_count").op == "csv_count"
    with pytest.raises(ValueError, match="no key given"):
        cell(1, [], "x")
    with pytest.raises(ValueError, match="unknown operation"):
        cell(1, ["a:1"], "x", "median", "m")
    with pytest.raises(ValueError, match="needs a metric"):
        cell(1, ["a:1"], "x", "mean_rows")
    for bad in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(ValueError):
            cell(bad, ["a:1"], "x")
    for bad in (True, np.bool_(True), "0.5", None):
        with pytest.raises(TypeError):
            number(bad)


# ------------------------------------------------------------------------------------------------ Table
def test_a_table_refuses_a_bare_number_and_text_that_reads_as_one():
    t = Table("t", "T")
    for bad in (3, 0.5, np.float64(0.5), np.int64(2), True):
        with pytest.raises(TypeError, match="needs the rows it comes from"):
            t.add(x=bad)
    for text in ("0.5", " 12 ", "-3", "1e-9"):
        with pytest.raises(ValueError, match="reads as a number"):
            t.add(x=text)
    t.add(x="n/a", y=None, z="W39", w="2026-W39", v="nan", u="inf")
    assert t.rows[-1]["y"] == "" and not t.numeric_cells()


def test_the_sidecar_has_one_line_per_numeric_cell():
    t = Table("t", "T", "note")
    t.add(name="a", value=cell(0.123456, ["c:1", "c:2"], "mean of two", "mean_rows", "roc_auc"), n=cell(7, ["c:1"], "count", "count"))
    t.add(name="b", value=cell(2.5, ["c:3"], "one row", "value", "seconds", decimals=1), n=None)
    df, side = t.frame(4), t.sidecar(4)
    assert list(df.columns) == ["name", "value", "n"]
    assert list(df["value"]) == ["0.1235", "2.5"] and list(df["n"]) == ["7", ""]
    assert list(side.columns) == SIDECAR_COLUMNS
    assert side[["row", "column", "value", "keys"]].values.tolist() == [["0", "value", "0.1235", "c:1;c:2"], ["0", "n", "7", "c:1"], ["1", "value", "2.5", "c:3"]]
    assert t.numeric_cells() == 3 and t.cited() == ["c:1", "c:2", "c:3"]
    assert not t.empty() and Table("e", "E").empty()


def test_a_table_cites_counted_or_stored_rows_only():
    with pytest.raises(ValueError):
        Table("t", "T", uses="everything")
    assert Table("t", "T", scales=("dev", "full")).scales == ("dev", "full") and Table("t", "T").scales == ()


def test_markdown_rendering_cuts_rows_and_escapes_pipes():
    df = pd.DataFrame({"a": ["x|y", "2", "3"], "b": ["p\nq", "5", "6"]})
    lines = render_markdown(df, 2)
    assert lines[:3] == ["| a | b |", "|---|---|", "| x/y | p q |"] and len(lines) == 4
    assert len(render_markdown(df)) == 5
    assert render_markdown(pd.DataFrame()) == ["(no rows)"]


# ------------------------------------------------------------------------------------------------ CSV and JSON citations
def test_csv_operations():
    df = pd.DataFrame({"n": ["3", "-7", "x", ""], "flag": ["True", "false", "TRUE", "no"], "kind": ["a", "b", "a", "a"]})
    assert FL.csv_value(df, "csv_count") == 4 and FL.csv_value(df, "csv_count", "kind=a") == 3
    assert FL.csv_value(df, "csv_true", "flag") == 2
    assert FL.csv_value(df, "csv_max", "n") == 3.0 and FL.csv_value(df, "csv_min", "n") == -7.0 and FL.csv_value(df, "csv_max_abs", "n") == 7.0
    assert FL.csv_value(pd.DataFrame({"n": ["x", ""]}), "csv_max", "n") is None
    with pytest.raises(ValueError, match="unknown CSV operation"):
        FL.csv_value(df, "csv_median", "n")


def test_a_csv_cell_cites_its_file():
    df = pd.DataFrame({"n": ["3", "5"]})
    c = FL.csv_cell(df, "eda/x.csv", "csv_max", "n", "the largest")
    assert c.keys == ("csv:eda/x.csv",) and c.value == 5.0 and c.op == "csv_max" and c.metric == "n"
    assert FL.csv_cell(df, "eda/x.csv", "csv_count", "", "rows").value == 2
    assert FL.csv_cell(None, "eda/x.csv", "csv_max", "n", "x") is None
    assert FL.csv_cell(df, "eda/x.csv", "csv_max", "missing", "x") is None
    assert FL.csv_cell(pd.DataFrame({"n": [""]}), "eda/x.csv", "csv_max", "n", "x") is None


def test_pointer_values():
    obj = {"a": {"b": [10, {"c": 2.5}]}, "m": [[1, 2], [3, 4]]}
    assert FL.pointer_value(obj, "a.b[0]") == 10 and FL.pointer_value(obj, "a.b[1].c") == 2.5 and FL.pointer_value(obj, "m[1][0]") == 3
    for bad in ("a.x", "a.b[5]", "a.b[0].c", "z"):
        with pytest.raises((KeyError, IndexError, TypeError)):
            FL.pointer_value(obj, bad)
    with pytest.raises(KeyError, match="bad pointer segment"):
        FL.pointer_value(obj, "a..b")


def test_a_file_cell_refuses_what_is_not_a_finite_number():
    obj = {"p": 0.04, "n": 3, "flag": True, "text": "x", "nan": float("nan"), "inf": float("inf"), "items": [{"v": 1.5}]}
    c = FL.file_cell(obj, "kg/winner.json", "p", "the p-value")
    assert c.keys == ("file:kg/winner.json#p",) and c.op == "file" and c.metric == "p" and c.value == 0.04
    assert FL.file_cell(obj, "kg/winner.json", "items[0].v", "x").value == 1.5 and FL.file_cell(obj, "kg/winner.json", "n", "x").value == 3
    for pointer in ("flag", "text", "nan", "inf", "missing", "items[3].v"):
        assert FL.file_cell(obj, "kg/winner.json", pointer, "x") is None, pointer


# ------------------------------------------------------------------------------------------------ means over seeds and folds
def stored(spec):
    """[(fold, seed, metrics)] as the frame the report reads (ew.report.sources.Sources.counted)."""
    return pd.DataFrame([{"fold": f, "seed": s, "cite": f"c:{i}", "m": m, "seconds": 1.0 + i, "candidate": "x", "sid": "{}", "family": "f", "setting": {}, "ref": False, "rank": 0}
                         for i, (f, s, m) in enumerate(spec)])


def test_a_setting_is_the_mean_over_folds_of_the_mean_over_seeds():
    df = stored([("W1", 0, {"roc_auc": 0.6}), ("W1", 1, {"roc_auc": 0.8}), ("W2", 0, {"roc_auc": 0.5})])
    c = AG.mean_cell(df, "roc_auc")
    assert c.value == pytest.approx(0.6), "the fold W1 counts once (0.7), not twice; the mean over rows would be 0.6333"
    assert c.keys == ("c:0", "c:1", "c:2") and c.op == "mean_folds" and c.metric == "roc_auc" and "2 fold(s)" in c.how


def test_a_row_without_a_value_is_left_out_and_not_cited():
    df = stored([("W1", 0, {"roc_auc": 0.6}), ("W2", 0, {}), ("W3", 0, {"roc_auc": float("nan")}), ("W4", 0, {"roc_auc": True}), ("W5", 0, {"roc_auc": 0.8})])
    c = AG.mean_cell(df, "roc_auc")
    assert c.value == pytest.approx(0.7) and c.keys == ("c:0", "c:4")
    assert AG.mean_cell(df, "missing_metric") is None and AG.mean_cell(df.iloc[1:4], "roc_auc") is None


def test_a_metric_can_be_a_dotted_path_a_column_or_a_difference():
    df = stored([("W1", 0, {"tier_high": {"tp": 4}, "roc_auc": 0.9, "best": 0.6}), ("W2", 0, {"tier_high": {"tp": 6}, "roc_auc": 0.7, "best": 0.7})])
    assert AG.mean_cell(df, "tier_high.tp").value == pytest.approx(5.0)
    assert AG.mean_cell(df, "roc_auc - best").value == pytest.approx(0.15)
    assert AG.mean_cell(df, "roc_auc - missing") is None
    r = next(df.itertuples(index=False))
    assert AG.value_of(r, "col.seconds") == 1.0 and AG.value_of(df.iloc[1], "col.seconds") == 2.0 and AG.value_of(r, "roc_auc + best") == pytest.approx(1.5)


def test_means_of_counts_are_written_with_fewer_decimals():
    count = sorted(AG.COUNT_METRICS)[0]
    assert AG.decimals_for(count) == AG.COUNT_DECIMALS
    assert AG.decimals_for("roc_auc") is None and AG.decimals_for(f"{count} - roc_auc") is None
    df = stored([("W1", 0, {count: 3}), ("W2", 0, {count: 4})])
    assert AG.mean_cell(df, count).decimals == AG.COUNT_DECIMALS and AG.mean_cell(df, count, decimals=0).decimals == 0


def test_sums_counts_and_extremes_cite_every_row_they_use():
    df = stored([("W1", 0, {"n": 3}), ("W2", 0, {"n": 4}), ("W3", 0, {"n": 10})])
    s = AG.sum_cell(df, "n")
    assert s.value == 17 and type(s.value) is int and s.keys == ("c:0", "c:1", "c:2") and s.op == "sum"
    assert AG.count_cell(df, "rows").value == 3 and AG.count_cell(df.iloc[:0], "rows") is None and AG.count_cell(None, "rows") is None
    top, low = AG.extreme_cell(df, "n", "max"), AG.extreme_cell(df, "n", "min")
    assert (top.value, low.value) == (10, 3) and top.op == "max" and low.op == "min" and len(top.keys) == 3
    one = AG.value_cell(df.iloc[1], "n")
    assert one.value == 4 and one.keys == ("c:1",) and one.op == "value"
    assert AG.mean_rows_cell(df, "n").value == pytest.approx(17 / 3) and AG.mean_rows_cell(df, "zzz") is None


def test_the_order_of_settings_follows_the_selector():
    rows = []
    for sid, rank, value in (("b", 2, 0.7), ("a", 2, 0.7), ("c", 1, 0.7), ("d", 0, 0.5)):
        for fold in ("W1", "W2"):
            rows.append({"fold": fold, "seed": 0, "cite": f"{sid}:{fold}", "m": {"roc_auc": value}, "candidate": "x", "sid": sid, "family": "f", "setting": {"k": sid}, "ref": sid == "d", "rank": rank})
    stats = AG.setting_stats(pd.DataFrame(rows), "roc_auc")
    assert [s["sid"] for s in stats] == ["c", "a", "b", "d"], "higher mean first; a tie goes to the simpler setting (lower rank), then to the setting text"
    assert AG.best_setting(pd.DataFrame(rows), "roc_auc")["sid"] == "c" and AG.best_setting(pd.DataFrame(rows).iloc[:0], "roc_auc") is None
    assert AG.setting_stats(pd.DataFrame(), "roc_auc") == []
    assert AG.setting_text({}) == "(default)" and AG.setting_text({"b": [1, 2], "a": None, "c": True}) == "a=none, b=(1 2), c=true"


def test_the_seed_of_a_curve_is_the_named_one_or_the_lowest():
    df = stored([("W1", 1, {}), ("W1", 2, {}), ("W2", 2, {})])
    assert set(AG.first_seed(df, 2)["seed"]) == {2} and set(AG.first_seed(df, 0)["seed"]) == {1}


# ------------------------------------------------------------------------------------------------ writing
def test_a_file_is_replaced_only_when_its_content_changed(tmp_path):
    p = tmp_path / "sub" / "t.csv"
    assert W.write_if_changed(p, "a\n1\n") is True and p.read_text() == "a\n1\n"
    first = p.stat().st_mtime_ns
    time.sleep(0.02)
    assert W.write_if_changed(p, b"a\n1\n") is False and p.stat().st_mtime_ns == first
    assert W.write_if_changed(p, "a\n2\n") is True and p.read_text() == "a\n2\n"
    assert [x.name for x in p.parent.iterdir()] == ["t.csv"], "no temporary file is left behind"
    assert W.csv_bytes(pd.DataFrame({"a": ["1"]})) == b"a\n1\n"


def test_the_table_files_say_what_the_manifest_records(tmp_path):
    t = Table("t", "T")
    t.add(a="x", n=cell(3, ["c:1"], "n", "count"))
    t.add(a="y", n=cell(4, ["c:1", "c:2"], "n", "count"))
    info = W.write_table_files(t, tmp_path / "t.csv", tmp_path / "t.keys.csv", 4)
    assert (info["rows"], info["numeric_cells"], info["cited_rows"], info["changed"]) == (2, 2, 2, True)
    assert (tmp_path / "t.csv").read_text() == "a,n\nx,3\ny,4\n" and (tmp_path / "t.keys.csv").read_text().splitlines()[0] == ",".join(SIDECAR_COLUMNS)
    assert W.write_table_files(t, tmp_path / "t.csv", tmp_path / "t.keys.csv", 4)["changed"] is False


# ------------------------------------------------------------------------------------------------ intervals
def data(seed, n=400, shift=1.0):
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.2).astype(int)
    return y, rng.normal(size=n) + shift * y


def scores_of(fold, y, s, ids=None, contest="c"):
    ids = ids if ids is not None else pd.MultiIndex.from_arrays([[f"pc{i}" for i in range(len(y))], ["2026-01-01"] * len(y)])
    return IV.FoldScores(fold, f"{contest}:{fold}", fold, contest, np.asarray(y, int), np.asarray(s, float), ids)


def test_the_interval_of_a_fold_is_repeatable_and_holds_the_auc():
    y, s = data(1)
    a, b = IV.fold_interval(scores_of("F1", y, s)), IV.fold_interval(scores_of("F1", y, s))
    assert a == b, "the same rows and the settings of configs/evaluation.yaml give the same interval"
    assert a["auc"] == pytest.approx(roc_auc_score(y, s)) and a["ci_low"] < a["auc"] < a["ci_high"]
    other = IV.fold_interval(scores_of("F1", *data(2, shift=0.2)))
    assert other["auc"] < a["auc"]


def test_the_interval_of_the_mean_averages_the_draws_of_the_folds():
    f1, f2 = scores_of("F1", *data(1)), scores_of("F2", *data(2, shift=0.5))
    m = IV.mean_interval({"F1": f1, "F2": f2})
    assert m["auc"] == pytest.approx((f1.auc + f2.auc) / 2) and m["folds"] == 2 and m["cites"] == ["c:F1", "c:F2"]
    mean = SG.interval((SG.bootstrap_auc_samples(f1.y, f1.s) + SG.bootstrap_auc_samples(f2.y, f2.s)) / 2)
    assert m["ci_low"] == pytest.approx(mean["ci_low"]) and m["ci_high"] == pytest.approx(mean["ci_high"])
    assert IV.mean_interval({}) is None


def test_two_layers_are_compared_on_the_rows_both_scored():
    y, s = data(3)
    ids = pd.MultiIndex.from_arrays([[f"pc{i}" for i in range(len(y))], ["d"] * len(y)])
    a = scores_of("F1", y, s + 0.5 * y, ids, "A")
    order = np.random.default_rng(9).permutation(300)                      # the other layer scored the first 300 rows only, in another order
    b = scores_of("F1", y[:300][order], s[:300][order], ids[:300][order], "B")
    out = IV.paired({"F1": a}, {"F1": b})
    one = out["folds"][0]
    assert (one["rows"], one["cases"]) == (300, int(y[:300].sum()))
    assert one["auc_a"] == pytest.approx(roc_auc_score(y[:300], (s + 0.5 * y)[:300])) and one["auc_b"] == pytest.approx(roc_auc_score(y[:300], s[:300]))
    assert one["diff"] == pytest.approx(one["auc_a"] - one["auc_b"]) and 0.0 <= one["p_value"] <= 1.0 and one["cites"] == ["A:F1", "B:F1"]
    total = out["overall"]
    assert total["folds"] == 1 and total["better_folds"] == 1 and total["ci_low"] <= total["mean_gain"] <= total["ci_high"] and total["cites"] == ["A:F1", "B:F1"]


def test_a_fold_without_shared_rows_or_with_one_class_is_left_out():
    y, s = data(4)
    ids = pd.MultiIndex.from_arrays([[f"pc{i}" for i in range(len(y))], ["d"] * len(y)])
    disjoint = pd.MultiIndex.from_arrays([[f"other{i}" for i in range(len(y))], ["d"] * len(y)])
    only_negatives = np.flatnonzero(y == 0)[:60]
    out = IV.paired({"F1": scores_of("F1", y, s, ids, "A"), "F2": scores_of("F2", y, s, ids, "A"), "F3": scores_of("F3", y, s, ids, "A"), "F4": scores_of("F4", y, s, ids, "A")},
                    {"F1": scores_of("F1", y, s, ids, "B"), "F2": scores_of("F2", y, s, disjoint, "B"),
                     "F3": scores_of("F3", y[only_negatives], s[only_negatives], ids[only_negatives], "B")})
    assert [p["fold"] for p in out["folds"]] == ["F1"], "F2 shares no row, F3 shares rows of one class only, F4 has no second layer"
    assert out["folds"][0]["diff"] == pytest.approx(0.0) and out["overall"]["better_folds"] == 0
    assert IV.paired({}, {}) == {"folds": [], "overall": None}
