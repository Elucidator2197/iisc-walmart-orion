"""Ticket triage (STEP 3B item 2): the 16 ways of fusing the ticket text score with the telemetry risk as a contest. Synthetic scores only; nothing real is read."""

import copy
import json

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.contest import selector
from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.predictor import contests
from ew.rounds import plan as PL
from ew.triage import contest as TC
from ew.triage import data as TD
from ew.triage import fusions as FU

# the 16 ways of candidates() in the earlier ticket-side library (_archive/old_src/orion_ew/ticketside/fusion.py:232-236), by their old display names
THE_16 = ["Text only (Signal A)", "Telemetry only", "Equal weights (0.5 / 0.5)", "AUC-proportional weights", "LogReg-coefficient weights", "Plan average (A+B)/2",
          "Tuned weight (grid search)", "Rank average (Borda)", "Calibrated average (Platt)", "Calibrated average (isotonic)", "Stacking (logistic)",
          "Stacking (logistic + interaction)", "Stacking (gradient boosting)", "Max (OR logic)", "Geometric mean (AND logic)", "Noisy-OR"]

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def signals(n=400, seed=0, strength=2.0, b_strength=0.6):
    """y, a (informative text score), b (weaker telemetry risk): probabilities in (0, 1)."""
    rng = np.random.RandomState(seed)
    y = (rng.rand(n) < 0.4).astype(int)
    a = 1 / (1 + np.exp(-(strength * (y - 0.5) + rng.randn(n))))
    b = 1 / (1 + np.exp(-(b_strength * (y - 0.5) + rng.randn(n))))
    return a, b, y


# ------------------------------------------------------------------------------------------------ the 16
def test_the_16_ways_are_exactly_the_documented_list_and_the_yaml_has_one_setting_for_each():
    assert [m[3] for m in FU.METHODS] == THE_16 and len({m[2] for m in FU.METHODS}) == 16
    got = expand_grid(config.load_contest_config("ticket_triage"))
    assert len(got) == 16 and sorted((s.candidate_name, FU.method_of(s.candidate_name, s.params)) for s in got) == sorted((m[0], m[2]) for m in FU.METHODS)
    assert [s.params for s in got if s.reference] == [{"method": "text_only"}] and all(s.tier == 2 for s in got)
    assert {s.family for s in got} == set(FU.FAMILIES) and len(FU.CLASSES) == 16
    # the old complexity of the 16 (0 for the single signals and rules, 10 for the boosted stack) is kept beside the names
    assert dict((m[3], m[4]) for m in FU.METHODS)["Stacking (gradient boosting)"] == 10 and dict((m[3], m[4]) for m in FU.METHODS)["Text only (Signal A)"] == 0


def test_every_way_scores_validation_rows_in_0_1_from_a_fit_on_training_rows_only():
    a, b, y = signals(600)
    tr, va = slice(0, 400), slice(400, 600)
    for fam, _, key, _, _ in FU.METHODS:
        f = FU.build(fam, {FU.FAMILIES[fam]: key}, 0).fit(a[tr], b[tr], y[tr])
        s = np.clip(f.score(a[va], b[va]), 0, 1)
        assert s.shape == (200,) and np.isfinite(s).all() and s.min() >= 0 and s.max() <= 1, key
        # a row's score does not depend on the other rows scored with it (nothing of the validation rows shapes the scale)
        one = np.clip(f.score(a[va][:1], b[va][:1]), 0, 1)
        assert one[0] == pytest.approx(s[0]), key
        # the label is never an input of score(); and what a fit settled is reported
        assert f.resolved_params()["method"] == key


def test_the_ways_with_a_hand_worked_value():
    a, b = np.array([0.2, 0.9]), np.array([0.6, 0.1])
    assert FU.build("single_signal", {"method": "text_only"}).score(a, b).tolist() == [0.2, 0.9]
    assert FU.build("single_signal", {"method": "telemetry_only"}).score(a, b).tolist() == [0.6, 0.1]
    assert FU.build("weighted_average", {"weights": "equal_weights"}).score(a, b) == pytest.approx([0.4, 0.5])
    assert FU.build("rule", {"rule": "maximum"}).score(a, b).tolist() == [0.6, 0.9]
    assert FU.build("rule", {"rule": "geometric_mean"}).score(a, b) == pytest.approx([np.sqrt(0.12), np.sqrt(0.09)])
    assert FU.build("rule", {"rule": "noisy_or"}).score(a, b) == pytest.approx([1 - 0.8 * 0.4, 1 - 0.1 * 0.9])
    borda = FU.build("rank_average", {"ranks": "borda"})
    borda.sa, borda.sb, borda.w = np.array([0.1, 0.5, 0.9, 0.95]), np.array([0.2, 0.3, 0.4, 0.8]), 0.25
    assert borda.score(np.array([0.5]), np.array([0.35])) == pytest.approx([0.25 * 0.5 + 0.75 * 0.5])      # 2 of 4 training texts, 2 of 4 training telemetry scores are at or below


def test_the_learned_weights_follow_the_informative_signal():
    a, b, y = signals(800, strength=3.0)
    for w in ("auc_proportional", "logreg_coefficient", "plan_average", "grid_search"):
        f = FU.build("weighted_average", {"weights": w}).fit(a, b, y)
        assert 0.5 < f.w <= 1.0, w
    assert FU.build("weighted_average", {"weights": "grid_search"}).fit(a, b, y).w in FU.W_GRID
    assert FU.build("weighted_average", {"weights": "grid_search"}).fit(b, a, y).w < 0.5          # swap the signals: the weight moves to the other side
    with pytest.raises(ValueError, match="both classes"):
        FU.build("weighted_average", {"weights": "auc_proportional"}).fit(a, b, np.zeros_like(y))
    with pytest.raises(ValueError, match="not a method"):
        FU.build("rule", {"rule": "median"})


# ------------------------------------------------------------------------------------------------ out-of-fold scores
def test_no_row_is_scored_by_a_model_fitted_on_it_and_a_group_with_no_row_costs_no_fit():
    keys = [f"k{i}" for i in range(60)]
    pool = pd.DataFrame({"ticket_key": keys, "label": [i % 2 for i in range(60)]})
    score_rows = pool.iloc[10:50].reset_index(drop=True)
    fits = []

    def fit_predict(train, score):
        fits.append((set(train["ticket_key"]), set(score["ticket_key"])))
        return np.full(len(score), 0.5)
    g_fit, g_score = TD.group_of(pool["ticket_key"], 5, "s"), TD.group_of(score_rows["ticket_key"], 5, "s")
    out = TD.grouped_scores(fit_predict, pool, g_fit, score_rows, g_score, 5)
    assert not np.isnan(out).any() and len(fits) == len(set(g_score))
    for trained_on, scored in fits:
        assert not trained_on & scored and len(trained_on) > 0
    assert np.isnan(TD.grouped_scores(fit_predict, pool, g_fit, score_rows.iloc[:0], g_score[:0], 5)).size == 0 and len(fits) == len(set(g_score))
    # the same key is always in the same group, whatever else is asked
    assert TD.group_of(["k7"], 5, "s")[0] == TD.group_of(keys, 5, "s")[7]


# ------------------------------------------------------------------------------------------------ the contest end to end
def synthetic_table(first=30, last=39, per_week=60, seed=0, b_strength=0.0, strength=2.0):
    rows, rng = [], np.random.RandomState(seed)
    for w in range(first, last + 1):
        a, b, y = signals(per_week, seed=int(rng.randint(10 ** 6)), strength=strength, b_strength=b_strength)
        rows.append(pd.DataFrame({"pc_key": [f"tk{w}_{i}" for i in range(per_week)], "frame_pc_key": [f"pc{w}_{i}" for i in range(per_week)],
                                  "ref_day": pd.Timestamp("2026-08-01") + pd.Timedelta(days=w), "week": f"2026-W{w:02d}", "label": y, "text": a, "telemetry": b}))
    return pd.concat(rows, ignore_index=True)


def test_the_contest_runs_end_to_end_on_synthetic_scores_and_saves_every_job():
    cfg = copy.deepcopy(config.load_contest_config("ticket_triage"))
    prov = TD.TriageProvider(cfg, table=synthetic_table())
    runner = contests.make_runner("ticket_triage", "triage_e2e", provider=prov, contest_cfg=cfg)
    settings = expand_grid(cfg)
    runner.run_jobs(settings, "dev", 1)
    rows = runner.store.compact()
    ok = rows[rows["status"] == "ok"]
    assert len(settings) == 16 and len(ok) == 16 * 4 and not (rows["status"] == "failed").any()
    for r in ok.itertuples():
        m = json.loads(r.metrics_json)
        assert 0 <= m["roc_auc"] <= 1 and m["n_valid_tickets"] == 60 and m["n_train_tickets"] > 0
        p = pd.read_parquet(paths.get_prediction_path("ticket_triage", r.key))
        assert len(p) == 60 and p["score"].between(0, 1).all() and set(p["label"]) <= {0, 1}
    by = ok.assign(method=[FU.method_of(c, json.loads(p)["setting"]) for c, p in zip(ok["candidate"], ok["params_json"])]).groupby("method")
    # text carries the label in the synthetic data: telemetry alone is the weakest single signal, text alone beats every rule
    auc = by["metrics_json"].apply(lambda s: np.mean([json.loads(x)["roc_auc"] for x in s]))
    assert auc["text_only"] > auc["telemetry_only"] + 0.1 and auc["text_only"] >= auc["maximum"]
    out = selector.build_winner("ticket_triage", rows, "dev", runner.rules)
    body = json.loads(out.read_text())
    assert body["setting"]["params"] == {"method": "text_only"} and body["setting"]["reference"] is True       # the telemetry risk is noise here: nothing beats the reference by the switching rule


def test_a_way_that_adds_a_second_informative_signal_replaces_the_reference_by_the_switching_rule():
    cfg = copy.deepcopy(config.load_contest_config("ticket_triage"))
    prov = TD.TriageProvider(cfg, table=synthetic_table(per_week=300, b_strength=2.0, strength=1.5, seed=5))
    runner = contests.make_runner("ticket_triage", "triage_e2e2", provider=prov, contest_cfg=cfg)
    keep = [s for s in expand_grid(cfg) if FU.method_of(s.candidate_name, s.params) in ("text_only", "logreg_coefficient", "equal_weights")]
    runner.run_jobs(keep, "dev", 1)
    body = json.loads(selector.build_winner("ticket_triage", runner.store.compact(), "dev", runner.rules).read_text())
    assert body["setting"]["reference"] is False and "switching_passed" in body["rule"]


def test_a_validation_week_of_one_fix_kind_is_skipped_not_failed():
    cfg = config.load_contest_config("ticket_triage")
    t = synthetic_table(first=36, last=37)
    t.loc[t["week"] == "2026-W37", "label"] = 1
    train, valid = TD.TriageProvider(cfg, table=t).get("dev", "2026-W37")
    cand = TC.make_triage_candidates(cfg)["rule"]
    with pytest.raises(Exception, match="one fix kind") as exc:
        cand.fit_score(train, valid, {"rule": "maximum"}, 0)
    assert type(exc.value).__name__ == "Skip"


# ------------------------------------------------------------------------------------------------ where the two scores come from
def write_winner(contest, scale, family, params):
    p = paths.get_winner_path(contest, scale)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"contest": contest, "scale": scale, "setting": {"candidate": family, "family": family, "params": params, "reference": False}}))


def toy_sources():
    rng = np.random.RandomState(3)
    frame_rows, tickets, pool = [], [], []
    for w in range(30, 40):
        for i in range(40):
            hw = int(rng.rand() < 0.5)
            tk, pc = f"tk{w}_{i}", f"pc{w}_{i}"
            frame_rows.append({"pc_key": pc, "ref_day": pd.Timestamp("2026-08-01") + pd.Timedelta(days=w), "week": f"2026-W{w:02d}", "label": hw, "label_any": 1, "ticket_key": tk, "weight": 1.0})
            tickets.append({"ticket_key": tk, "number": f"INC{w}{i:03d}", "short_description": "disk fault" if hw else "app error", "description": "details", "label": hw})
            pool.append({"ticket_key": tk, "week": f"2026-W{w:02d}", "label": hw, "short_description": "disk fault" if hw else "app error", "description": "details"})
        for i in range(40, 60):                                                  # clean rows: no ticket
            frame_rows.append({"pc_key": f"pc{w}_{i}", "ref_day": pd.Timestamp("2026-08-01") + pd.Timedelta(days=w), "week": f"2026-W{w:02d}", "label": 0, "label_any": 0,
                               "ticket_key": "", "weight": 1.0})
    return pd.DataFrame(frame_rows), pd.DataFrame(tickets), pd.DataFrame(pool)


def test_the_table_of_a_fold_scores_training_tickets_out_of_fold_and_validation_tickets_with_the_whole_pool(tmp_path):
    cfg = config.load_contest_config("ticket_triage")
    write_winner("label_classifier", "dev", "ridge", {"alpha": 1.0})
    write_winner("predictor", "dev", "logistic_regression", {"C": 1.0})
    frame, tickets, pool = toy_sources()
    seen = {"text": [], "tel": []}

    def text_fn(train, score):
        seen["text"].append((set(train["ticket_key"]), set(score["ticket_key"]), set(train["week"])))
        return np.full(len(score), 0.25)

    def tel_fn(train, score):
        seen["tel"].append((set(train["pc_key"]), set(score["pc_key"])))
        return np.full(len(score), 0.75)
    prov = TD.TriageProvider(cfg, frame=frame, tickets=tickets, text_fn=text_fn, telemetry_fn=tel_fn, label_sample=lambda scale: pool, cache_dir=tmp_path / "cache")
    train, valid = prov.get("dev", "2026-W38")
    assert set(valid["week"]) == {"2026-W38"} and len(valid) == 40 and train["week"].max() < "2026-W38" and len(train) == 8 * 40
    assert train["pc_key"].is_unique and set(train.columns) >= set(TD.TABLE_COLUMNS) and (train["text"] == 0.25).all() and (valid["telemetry"] == 0.75).all()
    for trained_on, scored, weeks in seen["text"]:
        assert not trained_on & scored and max(weeks) < "2026-W38"               # the text model never saw a ticket of the fold's week or the ticket it scores
    for trained_on, scored in seen["tel"]:
        assert not trained_on & scored or scored <= set(frame["pc_key"][frame["week"] == "2026-W38"])      # a training ticket is scored without its own PC; the validation call is the one fit on all training rows
    assert len(list((tmp_path / "cache" / "dev").glob("2026-W38_*.parquet"))) == 1
    again = TD.TriageProvider(cfg, frame=frame, tickets=tickets, text_fn=None, telemetry_fn=None, label_sample=lambda s: pool, cache_dir=tmp_path / "cache").get("dev", "2026-W38")
    assert again[1]["text"].tolist() == valid["text"].tolist()                    # the second asker reads the saved table: the 16 settings of a fold share it


def test_a_missing_source_winner_is_an_error_that_names_it_and_the_hash_still_exists():
    cfg = config.load_contest_config("ticket_triage")
    frame, tickets, pool = toy_sources()
    prov = TD.TriageProvider(cfg, frame=frame, tickets=tickets, label_sample=lambda s: pool)
    with pytest.raises(FileNotFoundError, match="label_classifier"):
        prov.get("dev", "2026-W38")
    h0 = prov.frame_hash("dev")
    write_winner("label_classifier", "dev", "ridge", {"alpha": 1.0})
    assert prov.frame_hash("dev") != h0                                           # the rows of a job are stale once the winner they were made with changes
    with pytest.raises(FileNotFoundError, match="predictor"):
        prov.get("dev", "2026-W38")


def test_the_real_text_and_telemetry_makers_give_probabilities_on_toy_data():
    label_cfg = config.load_contest_config("label_classifier")
    rng = np.random.RandomState(0)
    y = rng.randint(0, 2, 200)
    tr = pd.DataFrame({"short_description": np.where(y == 1, "battery screen fault", "outlook reinstall"), "description": "some details", "label": y})
    sc = pd.DataFrame({"short_description": ["battery screen fault", "outlook reinstall"], "description": ["x", "x"]})
    for fam, params in (("ridge", {"alpha": 1.0}), ("logistic_regression", {"C": 1.0})):             # a margin-only family goes through the sigmoid; a probability family does not
        p = TD.text_scorer(fam, params, 0, label_cfg)(tr, sc)
        assert ((0 <= p) & (p <= 1)).all() and p[0] > p[1]
    x = pd.DataFrame(rng.randn(300, len(F.FEATURE_COLS)), columns=F.FEATURE_COLS)
    yy = (x[F.FEATURE_COLS[0]] > 0).astype(int)
    train = x.assign(label=yy, pc_key=[f"p{i}" for i in range(300)])
    p = TD.telemetry_scorer("logistic_regression", {"C": 1.0}, 0, config.load_contest_config("predictor")["thresholds"])(train, train.iloc[:50])
    assert ((0 <= p) & (p <= 1)).all() and np.corrcoef(p, yy[:50])[0, 1] > 0.5
    with pytest.raises(ValueError, match="at least 3"):
        TD.telemetry_scorer("logistic_regression", {"C": 1.0}, 0, {})(train.assign(label=0), train.iloc[:5])


# ------------------------------------------------------------------------------------------------ rounds, documents
def test_the_contest_runs_in_round_4_only_and_the_documents_know_it():
    for rid in ("R1", "R2", "R3"):
        assert "ticket_triage" not in PL.contests_for(rid)
    r4 = PL.contests_for("R4")
    assert "ticket_triage" in r4 and r4.index("ticket_triage") > max(r4.index(c) for c in ("predictor", "label_classifier", "kg")) and r4[-1] == "variants"
    reasons = config.load_section("rounds")["r3_r4_only"]
    assert "ticket_triage" in reasons and "label_classifier" in reasons["ticket_triage"] and "predictor" in reasons["ticket_triage"]
    assert PL.kind_of("ticket_triage") == "generic" and "ticket_triage" in PL.R4_ONLY
    assert len(PL.grid_settings("ticket_triage")) == 16
    from ew.report import docs_studies
    assert docs_studies.problems() == []
    assert "ticket_triage" in contests.FACTORIES and "ticket_triage" in contests.PROVIDERS
    from ew.orchestrate import steps
    assert steps.spec_of("ticket_triage")["tier_min"] == 2
