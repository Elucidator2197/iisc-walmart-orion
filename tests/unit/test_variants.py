"""The variants contest (PLAN 7.6, decision 9). The rule is checked on hand-worked examples (B kept; A+B adopted; A adopted; A+B and A both fail; A+B not adopted; a
missing fold), the winner file is written with the key `served`, and the candidate reads the saved predictions of a source winner and agrees with the ROC-AUC the
source row stored. Everything runs on a temporary results folder; nothing is trained."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ew.cases import frame as FR
from ew.contest import results, variants as V
from ew.contest.candidate import Skip
from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.evaluation import metrics as M
from ew.predictor import variant_candidates as VC

CFG = config.load_contest_config("variants")
VCFG = CFG["variants"]
ADDON = {"min_gain": 0.02, "folds_better": 3}
SWITCH = {"min_gain": 0.008, "folds_better": 3}
FOLDS = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]


def entry(scores, pr=None):
    fs = dict(zip(FOLDS, scores))
    pr = pr if pr is not None else [0.05] * 4
    return {"fold_scores": fs, "folds": FOLDS, "seeds": [0], "mean_metric": float(np.mean(scores)), "complete": True,
            "beside": {"pr_auc": {"fold_scores": dict(zip(FOLDS, pr)), "mean": float(np.mean(pr))},
                       "recall_at_50": {"fold_scores": {}, "mean": 0.1}, "precision_at_50": {"fold_scores": {}, "mean": 0.1}}}


def shifted(base, delta):
    return [b + d for b, d in zip(base, delta if isinstance(delta, list) else [delta] * len(base))]


B = [0.780, 0.770, 0.790, 0.790]


def rules(entries):
    return V.apply_rules(entries, FOLDS, VCFG, ADDON, SWITCH)


# ---------------------------------------------------------------------------------------------- the rule on hand-worked examples
def test_the_yaml_names_the_three_variants_and_their_sources():
    assert VCFG["default"] == "B" and VCFG["add_on_variant"] == "A+B" and VCFG["switching_variant"] == "A"
    assert VCFG["sources"] == {"B": "predictor", "A+B": "a_plus_b", "A": "fusion"}
    assert [s.candidate_name for s in expand_grid(CFG)] == ["B", "A+B", "A"]


def test_b_is_kept_when_neither_rule_passes():
    """A+B gains +0.0100 (needs +0.02) and A gains +0.0050 (needs +0.008), both better on 4 of 4 folds: B stays."""
    r = rules({"B": entry(B), "A+B": entry(shifted(B, 0.010)), "A": entry(shifted(B, 0.005))})
    assert r["served"] == "B"
    ab, a = r["decisions"]
    assert ab["variant"] == "A+B" and ab["status"] == "failed" and ab["gain"] == pytest.approx(0.010) and ab["better_folds"] == 4
    assert a["variant"] == "A" and a["against"] == "B" and a["status"] == "failed" and a["gain"] == pytest.approx(0.005)


def test_a_plus_b_is_adopted_when_it_gains_002_and_is_better_on_3_of_4_folds():
    r = rules({"B": entry(B), "A+B": entry(shifted(B, 0.025)), "A": entry(shifted(shifted(B, 0.025), 0.004))})
    assert r["served"] == "A+B"
    assert r["decisions"][0]["passed"] and r["decisions"][0]["better_folds"] == 4
    assert r["decisions"][1]["against"] == "A+B" and not r["decisions"][1]["passed"]            # A is judged against the current choice, here A+B


def test_the_add_on_rule_needs_3_folds_even_when_the_mean_gain_is_large():
    ab = shifted(B, [0.09, 0.04, -0.005, -0.005])                       # mean +0.0300, better on 2 of 4 folds
    r = rules({"B": entry(B), "A+B": entry(ab), "A": None})
    assert r["served"] == "B" and r["decisions"][0]["gain"] == pytest.approx(0.0300) and r["decisions"][0]["better_folds"] == 2


def test_a_is_adopted_over_b_by_the_switching_rule():
    r = rules({"B": entry(B), "A+B": entry(shifted(B, 0.010)), "A": entry(shifted(B, 0.020))})
    assert r["served"] == "A" and r["decisions"][0]["status"] == "failed" and r["decisions"][1]["passed"] and r["decisions"][1]["against"] == "B"


def test_a_replaces_a_plus_b_at_exactly_the_switching_threshold_on_3_of_4_folds():
    ab = shifted(B, 0.025)
    a = shifted(ab, [0.012, 0.012, 0.012, -0.004])                      # mean +0.0080 over A+B, better on 3 of 4 folds
    r = rules({"B": entry(B), "A+B": entry(ab), "A": entry(a)})
    assert r["served"] == "A" and r["decisions"][1]["gain"] == pytest.approx(0.008) and r["decisions"][1]["better_folds"] == 3


def test_a_plus_b_and_a_both_fail_just_below_their_thresholds():
    r = rules({"B": entry(B), "A+B": entry(shifted(B, 0.019)), "A": entry(shifted(B, 0.007))})
    assert r["served"] == "B" and [d["passed"] for d in r["decisions"]] == [False, False]
    assert "B is served" in r["reason"] and "rule failed" in r["reason"]


def test_a_gain_with_too_few_better_folds_fails_the_switching_rule():
    a = shifted(B, [0.09, 0.04, -0.005, -0.005])
    r = rules({"B": entry(B), "A+B": None, "A": entry(a)})
    assert r["served"] == "B" and r["decisions"][1]["better_folds"] == 2 and not r["decisions"][1]["passed"]


def test_without_an_a_plus_b_winner_it_is_reported_as_not_adopted_and_b_stays():
    r = rules({"B": entry(B), "A+B": None, "A": entry(shifted(B, 0.001))})
    d = r["decisions"][0]
    assert r["served"] == "B" and d["status"] == "not adopted" and d["passed"] is False and "not adopted" in d["reason"] and "B stays" in d["reason"]


def test_a_can_still_replace_b_when_a_plus_b_is_not_adopted():
    r = rules({"B": entry(B), "A+B": None, "A": entry(shifted(B, 0.02))})
    assert r["served"] == "A" and r["decisions"][0]["status"] == "not adopted" and r["decisions"][1]["passed"]


def test_a_variant_without_a_counted_result_for_every_fold_is_not_judged():
    a = entry(shifted(B, 0.03))
    del a["fold_scores"]["2026-W39"]
    r = rules({"B": entry(B), "A+B": None, "A": a})
    assert r["served"] == "B" and r["decisions"][1]["status"] == "not judged" and "2026-W39" in r["decisions"][1]["reason"]


def test_nothing_is_served_when_b_has_no_complete_result():
    assert rules({"B": None, "A+B": None, "A": None})["served"] is None
    b = entry(B)
    del b["fold_scores"]["2026-W36"]
    assert rules({"B": b, "A+B": None, "A": None})["served"] is None


def test_the_measures_beside_the_rule_metric_are_compared_and_a_different_order_is_stated():
    a_plus_b = entry(shifted(B, 0.010), pr=[0.09] * 4)                   # A+B is ahead by ROC-AUC
    b = entry(B, pr=[0.04] * 4)                                          # and by PR-AUC; Recall@50 and Precision@50 tie (0.1 each)
    r = rules({"B": b, "A+B": a_plus_b, "A": None})
    assert r["disagreement"] == []                                       # no pair is reversed (a tie is not a disagreement)
    b2 = entry(B, pr=[0.20] * 4)                                         # PR-AUC puts B first, ROC-AUC puts A+B first
    r2 = rules({"B": b2, "A+B": a_plus_b, "A": None})
    assert [d["measure"] for d in r2["disagreement"]] == ["pr_auc"]
    assert r2["disagreement"][0]["text"] == "PR-AUC orders the variants B > A+B; ROC-AUC orders them A+B > B. The rule does not change (PLAN 7.6)."
    assert r2["served"] == "B"                                           # the rule does not change: +0.0100 is below +0.02
    assert r2["orders"]["roc_auc"] == ["A+B", "B"] and r2["orders"]["pr_auc"] == ["B", "A+B"]


# ---------------------------------------------------------------------------------------------- winner.json from rows
def rows_for(scale, values, seeds=(0,)):
    """Counted rows of the variants contest: values = {variant: [auc per fold]} (a variant not listed has no row)."""
    out = []
    for name, aucs in values.items():
        for f, auc in zip(FOLDS, aucs):
            for s in seeds:
                out.append({"scale": scale, "status": "ok", "candidate": name, "fold": f, "seed": s,
                            "metrics_json": json.dumps({"roc_auc": auc, "pr_auc": 0.05, "recall_at_50": 0.1, "precision_at_50": 0.02})})
    return pd.DataFrame(out)


def test_decide_variants_writes_the_served_variant_for_the_full_scale():
    rows = rows_for("full", {"B": B, "A+B": shifted(B, 0.025), "A": shifted(B, 0.001)}, seeds=(0, 1, 2))
    path = V.decide_variants("variants", rows, "full", {"metric": "roc_auc", "addon": ADDON, "switching": SWITCH}, CFG)
    assert path == paths.get_winner_path("variants", "full") and path.name == "winner.json"
    body = json.loads(path.read_text())
    assert body["served"] == "A+B" and body["scale"] == "full" and body["not_for_freeze"] is False
    assert body["variants"]["B"]["source_contest"] == "predictor" and body["variants"]["B"]["seeds"] == [0, 1, 2]
    assert body["variants"]["A+B"]["mean_roc_auc"] == pytest.approx(np.mean(shifted(B, 0.025)))
    assert [d["variant"] for d in body["decisions"]] == ["A+B", "A"]
    from ew.serving import version
    assert version.served_variant() == "A+B"                               # serving reads the same file


def test_decide_variants_for_smoke_writes_winner_smoke_json_not_for_a_freeze():
    smoke_folds = V.expected_folds(CFG, "smoke")
    assert smoke_folds == ["2026-W39"]
    rows = pd.DataFrame([{"scale": "smoke", "status": "ok", "candidate": "B", "fold": "2026-W39", "seed": 0,
                          "metrics_json": json.dumps({"roc_auc": 0.7, "pr_auc": 0.1, "recall_at_50": 0.0, "precision_at_50": 0.0})}])
    path = V.decide_variants("variants", rows, "smoke", {"metric": "roc_auc", "addon": ADDON, "switching": SWITCH}, CFG)
    body = json.loads(path.read_text())
    assert path.name == "winner_smoke.json" and body["not_for_freeze"] is True and body["served"] == "B"
    assert body["decisions"][0]["status"] == "not adopted" and body["decisions"][1]["status"] == "not adopted"


def test_decide_variants_with_no_rows_serves_nothing():
    empty = rows_for("full", {})
    path = V.decide_variants("variants", empty, "full", {"metric": "roc_auc", "addon": ADDON, "switching": SWITCH}, CFG)
    assert json.loads(path.read_text())["served"] is None


# ---------------------------------------------------------------------------------------------- the candidate and the provider
def make_world(tmp_path, monkeypatch, n=60, weeks=("2026-W38", "2026-W39")):
    """A tiny frame (attributes only), the saved predictions of a fake winner of the predictor contest, and the monkeypatched winner lookup."""
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    rng = np.random.RandomState(0)
    rows = []
    for w in weeks:
        for i in range(n):
            rows.append({"pc_key": f"pc{i}", "ref_day": pd.Timestamp("2026-09-20") + pd.Timedelta(days=int(w[-2:]) - 38), "week": w,
                         "weight": 1.0 + (i % 3), "known_problem": i % 11 == 0, "ticket_opened": pd.NaT, "label": int(i % 6 == 0)})
    frame = pd.DataFrame(rows)
    fp = paths.get_cases_dir() / "frame_R1_smoke.parquet"
    fp.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(fp, index=False)
    src_rows, scores = [], {}
    for w in weeks:
        f = frame[frame["week"] == w]
        s = f["label"].to_numpy() * 0.6 + rng.rand(len(f))
        key = f"key-{w}"
        pd.DataFrame({"row_key": key, "pc_key": f["pc_key"], "ref_day": f["ref_day"].astype(str), "label": f["label"], "score": s}).pipe(
            lambda d: (paths.get_predictions_dir("predictor").mkdir(parents=True, exist_ok=True), d.to_parquet(paths.get_prediction_path("predictor", key), index=False)))
        src_rows.append({"key": key, "candidate": "random_forest", "fold": w, "seed": 0, "frame_hash": "fh", "code_hash": "ch",
                         "params_json": json.dumps({"setting": {"n_estimators": 5}}), "metrics_json": json.dumps({"roc_auc": M.roc_auc(f["label"], s)})})
        scores[w] = s
    src = pd.DataFrame(src_rows)
    body = {"setting": {"candidate": "random_forest", "family": "random_forest", "params": {"n_estimators": 5}, "reference": False}, "scale": "smoke"}
    monkeypatch.setattr(VC, "source_winner", lambda contest, scale: (body, "") if contest == "predictor" else
                        (({"adopted": False, "part1": {}}, "not adopted: no score set passed the add-on rule in the test of the A+B contest") if contest == "a_plus_b" else (None, f"the winner file of {contest} at scale {scale} does not exist")))
    monkeypatch.setattr(results, "chosen_rows", lambda contest, scale, body=None, hashes=True: src if contest == "predictor" else pd.DataFrame())
    return frame, src, scores


def valid_of(frame, week, scale="smoke"):
    v = frame[frame["week"] == week].reset_index(drop=True)
    v.attrs["scale"] = scale
    return v


def test_the_candidate_scores_the_saved_predictions_and_agrees_with_the_source_row(tmp_path, monkeypatch):
    frame, src, scores = make_world(tmp_path, monkeypatch)
    cand = VC.make_variant_candidates(CFG)["B"]
    preds, m, resolved = cand.fit_score(valid_of(frame, "2026-W39").iloc[0:0], valid_of(frame, "2026-W39"), {"variant": "B"}, 0)
    f = frame[frame["week"] == "2026-W39"]
    assert m["roc_auc"] == pytest.approx(M.roc_auc(f["label"], scores["2026-W39"])) and m["matches_source"] is True
    assert m["source_contest"] == "predictor" and m["source_row_key"] == "key-2026-W39" and m["rows_missing"] == 0
    assert {"recall_at_50", "precision_at_50", "pr_auc"} <= set(m)
    assert list(preds.columns) == ["pc_key", "ref_day", "label", "score"] and len(preds) == len(f)
    assert resolved["source_contest"] == "predictor" and resolved["source_seed"] == 0 and resolved["source_setting"] == {"n_estimators": 5}


def test_a_seed_the_winner_did_not_run_is_a_skipped_job_with_the_reason(tmp_path, monkeypatch):
    frame, _, _ = make_world(tmp_path, monkeypatch)
    cand = VC.make_variant_candidates(CFG)["B"]
    with pytest.raises(Skip, match="seed 1.*ran seeds \\[0\\]"):
        cand.fit_score(valid_of(frame, "2026-W39").iloc[0:0], valid_of(frame, "2026-W39"), {"variant": "B"}, 1)


def test_a_plus_b_without_a_winner_is_skipped_as_not_adopted(tmp_path, monkeypatch):
    frame, _, _ = make_world(tmp_path, monkeypatch)
    cand = VC.make_variant_candidates(CFG)["A+B"]
    with pytest.raises(Skip, match="not adopted"):
        cand.fit_score(valid_of(frame, "2026-W39").iloc[0:0], valid_of(frame, "2026-W39"), {"variant": "A+B"}, 0)


def test_the_provider_returns_the_frame_rows_of_the_fold_and_an_empty_train_table(tmp_path, monkeypatch):
    frame, _, _ = make_world(tmp_path, monkeypatch)
    train, valid = VC.VariantsProvider(CFG).get("smoke", "2026-W39")
    assert len(train) == 0 and len(valid) == int((frame["week"] == "2026-W39").sum()) and valid.attrs["scale"] == "smoke"
    assert {"pc_key", "ref_day", "week", "weight", "known_problem", "ticket_opened", "label"} <= set(valid.columns)


def test_the_frame_hash_follows_the_rows_of_the_source_winners(tmp_path, monkeypatch):
    frame, src, _ = make_world(tmp_path, monkeypatch)
    h1 = VC.VariantsProvider(CFG).frame_hash("smoke")
    assert h1 == VC.VariantsProvider(CFG).frame_hash("smoke") and len(h1) == 64
    changed = src.assign(key=src["key"] + "x")
    monkeypatch.setattr(results, "chosen_rows", lambda contest, scale, body=None, hashes=True: changed if contest == "predictor" else pd.DataFrame())
    assert VC.VariantsProvider(CFG).frame_hash("smoke") != h1                    # a source that is run again makes the variants rows stale


def test_the_contest_runs_end_to_end_on_a_temporary_root(tmp_path, monkeypatch):
    """Rows for B (ok), A+B (skipped: not adopted) and A (skipped: no winner); winner_smoke.json serves B; every row is stored with its predictions."""
    from ew.predictor import contests
    frame, _, _ = make_world(tmp_path, monkeypatch)
    runner = contests.make_runner("variants", run_id="variants_test")
    st = runner.run_jobs(expand_grid(runner.contest_cfg), "smoke", 1)
    rows = runner._finish("smoke", 1, st["stopped"])
    by = rows.set_index("candidate")
    assert st["ran"] == 1 and st["skipped"] == 2 and by.loc["B", "status"] == "ok"
    assert by.loc["A+B", "status"] == "skipped" and "not adopted" in by.loc["A+B", "reason_or_traceback"]
    assert by.loc["A", "status"] == "skipped" and "does not exist" in by.loc["A", "reason_or_traceback"]
    assert json.loads(by.loc["B", "metrics_json"])["matches_source"] is True and paths.get_prediction_path("variants", by.loc["B", "key"]).is_file()
    V.decide_variants("variants", rows, "smoke", runner.rules, runner.contest_cfg)
    assert json.loads(paths.get_winner_path("variants", "smoke").read_text())["served"] == "B"
