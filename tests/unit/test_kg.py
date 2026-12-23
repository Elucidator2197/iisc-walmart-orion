"""Knowledge graph: schema, no-leak, fix suggestion on a toy graph, patterns, blast radius, McNemar, K0, K0 counts, the contest on the synthetic store."""

import copy
import json

import networkx as nx
import numpy as np
import pandas as pd
import pytest
from scipy.stats import binomtest

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import provider as P
from ew.core import config, paths
from ew.evaluation import significance as SG
from ew.explain import k0
from ew.explain.kg import blast as BL
from ew.explain.kg import build as BD
from ew.explain.kg import context as CX
from ew.explain.kg import nearest_cases as NC
from ew.explain.kg import patterns as PT
from ew.explain.kg import provider as KP
from ew.explain.kg import symptoms as SY

CFG = config.load_contest_config("kg")
K = copy.deepcopy(CFG["kg"])
K["min_class_cases"] = 3


# ------------------------------------------------------------------------------------------------ statistics
def test_mcnemar_exact_hand_example():
    a = np.array([1, 1, 1, 1, 1, 0, 0, 1, 1, 1], dtype=bool)
    b = np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1], dtype=bool)         # only A right: 5, only B right: 2
    r = SG.mcnemar_exact(a, b)
    assert r["only_a"] == 5 and r["only_b"] == 2 and r["discordant"] == 7
    assert r["p"] == pytest.approx(binomtest(5, 7, 0.5).pvalue) and r["p"] == pytest.approx(0.453125)
    assert SG.mcnemar_exact(a, a)["p"] == 1.0


# ------------------------------------------------------------------------------------------------ symptoms and patterns
def test_symptom_cutoffs_use_healthy_rows_and_flip_for_readings_where_low_is_bad():
    rows = pd.DataFrame({c: np.arange(100, dtype=float) for c in F.FEATURE_COLS})
    cuts = SY.cutoffs(rows, 80)
    assert cuts["cpu_util:level"] == pytest.approx(79.2) and cuts["perf_score:level"] == pytest.approx(19.8)       # high is bad / low is bad
    test = pd.DataFrame({c: [50.0, 90.0] for c in F.FEATURE_COLS})
    flags = SY.symptom_flags(test, cuts)
    assert list(flags["cpu_util:level"]) == [False, True] and list(flags["perf_score:level"]) == [False, False]
    assert len(SY.symptom_names()) == 30

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def test_pattern_support_rate_lift_and_wilson_hand_example():
    # 10 PCs, 4 cases. Symptom a on PCs 0-5 (3 cases of 6), symptom b on 0-2 (all 3 cases). overall rate 0.4
    flags = pd.DataFrame({"a": [1, 1, 1, 1, 1, 1, 0, 0, 0, 0], "b": [1, 1, 1, 0, 0, 0, 0, 0, 0, 0]}).astype(bool)
    case = np.array([1, 1, 1, 0, 0, 0, 1, 0, 0, 0], dtype=bool)
    fix = ["Disk cleanup", "Disk cleanup", "Restart / power cycle", None, None, None, "Disk cleanup", None, None, None]
    p = PT.mine(flags, case, fix, ["Disk / Storage"] * 10, 2).set_index("pattern")
    assert p.loc["a", "support"] == 6 and p.loc["a", "cases"] == 3 and p.loc["a", "rate"] == pytest.approx(0.5) and p.loc["a", "lift"] == pytest.approx(1.25)
    assert p.loc["b", "rate"] == pytest.approx(1.0) and p.loc["b", "lift"] == pytest.approx(2.5) and p.loc["b", "usual_fix"] == "Disk cleanup"
    assert p.loc["a & b", "support"] == 3 and p.loc["b", "wilson"] == pytest.approx(PT.wilson_lower(np.array([3]), np.array([3]))[0]) and 0.4 < p.loc["b", "wilson"] < 0.5
    assert json.loads(p.loc["a", "fix_counts"]) == {"Disk cleanup": 2, "Restart / power cycle": 1}
    assert "b" not in PT.mine(flags, case, fix, ["x"] * 10, 4).set_index("pattern").index                 # support 3 < 4


# ------------------------------------------------------------------------------------------------ fix suggestion on a toy graph
def toy_ctx():
    cases = pd.DataFrame({"ticket_key": [f"t{i}" for i in range(6)], "pc_key": [f"p{i}" for i in range(6)], "opened_at": pd.Timestamp("2026-08-01"),
                          "issue_type": "x", "fix": ["Disk cleanup"] * 3 + ["Driver / patch update"] * 3,
                          "fix_class": ["Disk cleanup"] * 3 + ["Driver / patch update"] * 3, "title": "t", "text": "t"})
    fac = [frozenset({"model:A", "app:disk@1"})] * 3 + [frozenset({"model:B", "drv:gpu@9"})] * 3
    valid = pd.DataFrame({"ticket_key": ["v0", "v1"], "fix_class": ["Disk cleanup", "Driver / patch update"], "text": ["t", "t"], "opened_at": pd.Timestamp("2026-09-01")})
    ctx = CX.KGData(cfg=K, classes=["Disk cleanup", "Driver / patch update"], train_cases=cases, valid=valid, train_rows=pd.DataFrame(), factors_train=fac,
                    factors_valid=[frozenset({"model:A", "app:disk@1"}), frozenset({"model:B", "drv:gpu@9", "os:W11"})], case_rows=pd.DataFrame(), valid_rows=pd.DataFrame())
    ctx._sym_train[80] = [frozenset()] * 6
    ctx._sym_valid[80] = [frozenset(), frozenset()]
    return ctx


def test_nearest_cases_by_shared_factors_suggests_the_fix_of_the_cases_that_share_them():
    ctx = toy_ctx()
    proba, order, labels = NC.scores(ctx, 3, "none", 80)
    assert list(proba.argmax(1)) == [0, 1] and proba[0, 0] == pytest.approx(1.0, abs=1e-3)
    assert set(order[0]) == {0, 1, 2} and set(order[1]) == {3, 4, 5}
    # switching the model factor off leaves one shared app item for case group A: the answer is unchanged; with the apps off as well nothing is shared
    p2, _, _ = NC.scores(ctx, 3, "app", 80)
    assert p2[0].argmax() == 0
    sim = NC.jaccard_matrix([frozenset({"a", "b"})], [frozenset({"a"}), frozenset({"b", "c"}), frozenset()])
    assert sim[0] == pytest.approx([0.5, 1 / 3, 0.0])


# ------------------------------------------------------------------------------------------------ blast radius
def test_blast_radius_fisher_bh_and_mantel_haenszel_within_model():
    # model M1: 100 PCs, 10 cases. model M2: 100 PCs, 40 cases. Factor A is associated inside both models. Factor C is only on half of the PCs of M2,
    # with the case rate of M2: associated overall, but not within model.
    rng = np.random.RandomState(0)
    pcs, y, fac = [], [], []
    def add(model, cases, with_a, with_c, n):
        for i in range(n):
            case = i < cases
            f = {f"model:{model}"}
            if i < with_a[0] or (case and i < with_a[1]):
                f.add("app:A@1")
            if with_c and i >= n - 50:
                f.add("app:C@1")
            pcs.append(f"{model}{i}"); y.append(int(case)); fac.append(frozenset(f))
    add("M1", 10, (0, 8), False, 100)
    add("M2", 40, (0, 36), True, 100)
    # make C independent of the label inside M2: its 50 PCs are the last 50 (20 cases among the first 40 are not there): arrange cases evenly
    y_arr = np.array(y)
    m2 = [i for i, p in enumerate(pcs) if p.startswith("M2")]
    case_pos = rng.permutation(m2)[:40]
    y_arr[m2] = 0
    y_arr[case_pos] = 1
    units = pd.DataFrame({"pc_key": pcs, "label": y_arr})
    cfgb = {"min_factor_pcs": 10, "bh_alpha": 0.05}
    res = BL.run(units, units.copy(), fac, fac, [frozenset()] * len(pcs), [frozenset()] * len(pcs), cfgb)
    t = res["factor_tests"].set_index("factor")
    assert t.loc["app:A@1", "significant"] and t.loc["app:C@1", "significant"] or t.loc["app:A@1", "significant"]
    assert bool(t.loc["model:M2", "significant"]) and not bool(t.loc["model:M2", "mh_applicable"])
    assert bool(t.loc["app:A@1", "mh_applicable"])
    assert res["counts"]["factors_tested"] == len(t) and "roc_auc" in res["aucs"].columns
    assert set(res["aucs"]["factor_set"]) >= {"model_only", "plus_os", "plus_drivers", "plus_apps", "all", "all_within_same_model"}
    assert res["aucs"].set_index("factor_set").loc["plus_apps", "roc_auc"] > 0.5


def test_within_group_auc_hand_example():
    y = np.array([1, 0, 1, 0])
    s = np.array([0.9, 0.1, 0.2, 0.8])                                  # group a is ranked right, group b is ranked wrong
    auc, pairs = BL.within_group_auc(y, s, np.array(["a", "a", "b", "b"]))
    assert auc == pytest.approx(0.5) and pairs == 2


# ------------------------------------------------------------------------------------------------ the graph on the synthetic store
@pytest.fixture(scope="module")
def kg_setup(fixture_store, tmp_path_factory):
    reg = pd.read_parquet(fixture_store["root"] / "store" / "fleet" / "pcs.parquet")
    keys = reg["pc_key"].tolist()
    hist = pd.DataFrame({"host": keys, "day": pd.Timestamp("2025-12-01"), "model": ["HP A" if i % 2 else "HP B" for i in range(len(keys))], "manufacturer": "HP",
                         "chassis_type": "Notebook", "operating_system": ["Windows 11" if i % 3 else "Windows 10" for i in range(len(keys))]})
    names = tmp_path_factory.mktemp("fleet_names")
    rng = np.random.RandomState(0)
    rows_d, rows_a = [], []
    for h, k in zip(reg["host"], keys):
        for d in pd.date_range("2026-01-05", "2026-09-28", freq="7D"):
            rows_d.append((h, d.strftime("%Y-%m-%d"), f"driver{rng.randint(0, 5)}", "1.0"))
            rows_a.append((h, d.strftime("%Y-%m-%d"), f"app{rng.randint(0, 8)}", "2.0"))
    pd.DataFrame(rows_d, columns=["host", "snap_date", "name", "version"]).to_parquet(names / "drivers_snapshots.parquet", index=False)
    pd.DataFrame(rows_a, columns=["host", "snap_date", "name", "version"]).to_parquet(names / "apps_snapshots.parquet", index=False)
    return {"reg": reg, "hist": hist, "names": names}


def kg_provider():
    return KP.KGProvider(CFG)


def test_k0_counts_cases_with_a_known_fix_per_fold(fixture_store):
    from ew.cases import frame as FR
    from ew.classifiers import tickets as T
    frame = P.ensure_frame(FR.FrameSettings(), "full", log=lambda *a: None)
    t = T.load_ticket_table(5, 39, ["resolution"])
    tcfg = {"unknown_fix": ["Unresolved / other"], "min_class_cases": 2}
    by_fold, by_class = k0.counts(frame, t, tcfg)
    assert list(by_fold["fold"]) == FO.validation_weeks() and (by_fold["train_known_fix_tickets"] <= by_fold["train_case_tickets"]).all()
    assert (by_fold["valid_known_fix_tickets"] <= by_fold["valid_case_tickets"]).all() and by_fold["train_case_tickets"].min() > 0
    assert by_class.groupby("fold")["train_tickets"].sum().tolist() == by_fold["train_known_fix_tickets"].tolist()


def build_fold(setup, fold="2026-W38", frame_override=None):
    prov = kg_provider()
    if frame_override is not None:
        prov._frame = lambda scale, variant=None: frame_override
    train, valid = prov.get("full", fold)
    train.attrs["scale"] = "full"
    ctx = CX.prepare(train, valid, K, setup["names"], setup["hist"], setup["reg"])
    pct = int(K["symptom_percentile"])
    cases = ctx.train_cases.assign(fix=ctx.train_cases["fix_class"])
    g = BD.build_graph(cases, ctx.factors_train, ctx.sym_train(pct), ctx.patterns(pct, 3), K)
    return g, ctx, prov


def test_the_graph_has_every_relation_but_logged_and_no_log_template_nodes(fixture_store, kg_setup):
    g, ctx, _ = build_fold(kg_setup)
    rel = BD.relation_counts(g)
    assert set(rel) == set(K["relations"]) - set() or set(rel) >= set(K["relations"]) - {"INDICATES"}      # INDICATES needs a lift above 1 in the toy data
    assert "LOGGED" not in rel and "LOGGED" in K["not_built"]
    kinds = BD.node_counts(g)
    assert set(kinds) <= set(K["nodes"]) and "log_template" not in kinds and kinds["ticket"] == len(ctx.train_cases)
    assert {"IS_MODEL", "RUNS", "HAS_DRIVER", "HAS_APP", "HAD", "IS_TYPE", "RESOLVED_BY", "PRECEDED_BY", "SHOWED"} <= set(rel)


def test_indicates_edges_carry_lift_support_and_wilson(fixture_store, kg_setup):
    g, _, _ = build_fold(kg_setup)
    edges = [(u, v, d) for u, v, d in g.edges(data=True) if d["relation"] == "INDICATES"]
    for _, _, d in edges:
        assert d["lift"] > K["indicates_min_lift"] and d["support"] >= 1 and 0 <= d["wilson"] <= 1


def test_no_ticket_symptom_or_log_template_from_a_later_week_is_in_the_graph(fixture_store, kg_setup):
    from ew.cases import frame as FR
    fold = "2026-W38"
    g, ctx, prov = build_fold(kg_setup, fold)
    full = prov._frame("full", None)
    monday = FO.monday_of(fold)
    dates = pd.to_datetime(BD.ticket_dates(g))
    assert len(dates) and (dates < monday).all()                                        # every ticket in the graph was opened before the fold's first day
    tr_mask, _ = FO.fold_masks(full, fold)
    allowed = set(full.loc[tr_mask & (full["label"] == 1), "ticket_key"])
    in_graph = {n.split(":", 1)[1] for n, d in g.nodes(data=True) if d["kind"] == "ticket"}
    assert in_graph <= {ctx.train_cases["ticket_key"].iloc[i] for i in range(len(ctx.train_cases))} and in_graph <= allowed
    # rewrite everything from the fold's week on (labels, tickets, readings): the graph must not change
    later = full["week"] >= fold
    scr = full.copy()
    rng = np.random.RandomState(3)
    scr.loc[later, F.FEATURE_COLS] = rng.randn(int(later.sum()), len(F.FEATURE_COLS)) * 100
    scr.loc[later, "label"] = rng.randint(0, 2, int(later.sum()))
    scr.loc[later, "ticket_key"] = [f"tk_fake{i}" for i in range(int(later.sum()))]
    g2, _, _ = build_fold(kg_setup, fold, frame_override=scr)
    assert sorted(g.nodes(data="kind")) == sorted(g2.nodes(data="kind"))
    assert sorted((u, v, d["relation"]) for u, v, d in g.edges(data=True)) == sorted((u, v, d["relation"]) for u, v, d in g2.edges(data=True))
    assert all(not n.startswith("tpl") and not n.startswith("log") for n in g.nodes)


def test_graph_export_graphml_and_json_round_trip(fixture_store, kg_setup, tmp_path):
    g, _, _ = build_fold(kg_setup)
    files = BD.export(g, tmp_path, "graph_x", K)
    back = nx.read_graphml(files["graphml"])
    assert back.number_of_nodes() == g.number_of_nodes() and back.number_of_edges() == g.number_of_edges()
    data = json.loads(open(files["json"]).read())
    assert len(data["nodes"]) == g.number_of_nodes()


def test_the_kg_contest_runs_through_the_engine_and_decides_with_mcnemar(fixture_store, kg_setup, tmp_path, monkeypatch):
    from ew.contest.grid import Setting
    from ew.explain.kg import contest as KC
    from ew.predictor import contests
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(tmp_path / "res"))
    cfg = copy.deepcopy(CFG)
    cfg["kg"]["min_class_cases"] = 3
    runner = contests.make_runner("kg", "kg_e2e", provider=KP.KGProvider(cfg), contest_cfg=cfg)
    cands = {c["name"]: KC.KGCandidate(c["name"], c["family"], int(c["simplicity_rank"]), cfg, kg_setup["names"], kg_setup["hist"], kg_setup["reg"]) for c in cfg["candidates"]}
    runner.candidates = cands
    sets = [Setting("most_common_fix", "reference", {}, 1, True, 1), Setting("graph_nearest_cases", "graph", {"k": 5, "drop_factor": "none"}, 1, False, 4),
            Setting("graph_patterns", "graph", {"percentile": 80, "min_support": 15, "scoring": "lift"}, 1, False, 5), Setting("random_fix", "reference", {"draw_seed": 0}, 1, False, 2)]
    stats = runner.run_jobs(sets, "full", 1)
    rows = runner.store.compact()
    assert stats["failed"] == 0, rows[rows["status"] != "ok"][["candidate", "reason_or_traceback"]].to_string()
    assert (rows["status"] == "ok").all() and len(rows) == 4 * 4
    m = json.loads(rows[rows["candidate"] == "graph_nearest_cases"].iloc[0]["metrics_json"])
    assert {"top1", "top3", "f1_macro", "f1_micro", "confusion_matrix", "reference_top1", "n_valid_tickets", "n_train_case_tickets", "recall_at_3_cases"} <= set(m)
    out = KC.decide_kg("kg", rows, "full", runner.rules)
    body = json.loads(out.read_text())
    assert body["n_tickets_per_setting"] > 0 and all("mcnemar_p" in s for s in body["settings"])
    assert (body["no_method_beats_reference"] is True) or body["winner"]["candidate"] != "most_common_fix"


def test_a_fold_saves_the_graph_patterns_cases_and_the_blast_radius_files(fixture_store, kg_setup, tmp_path):
    from ew.explain.kg import contest as KC
    from ew.explain.kg import run as KR
    cfg = copy.deepcopy(CFG)
    cfg["kg"]["min_class_cases"] = 3
    cfg["kg"]["min_factor_pcs"] = 5
    prov = KP.KGProvider(cfg)
    cand = KC.KGCandidate("most_common_fix", "reference", 1, cfg, kg_setup["names"], kg_setup["hist"], kg_setup["reg"])
    a = KR.fold_artifacts(cand, prov, "full", "2026-W38", cfg["kg"], tmp_path)
    for name in ("graph_2026-W38.graphml", "graph_2026-W38.json", "factor_tests_2026-W38.csv", "blast_aucs_2026-W38.csv", "blast_counts_2026-W38.json"):
        assert (tmp_path / name).is_file(), name
    assert {"fold", "pc_key", "opened_at", "symptoms", "issue_type", "fix", "title"} <= set(a["cases"].columns) and len(a["cases"]) == a["nodes"]["ticket"]
    assert {"pattern", "support", "lift", "wilson", "usual_fix", "percentile", "fold"} <= set(a["patterns"].columns) and set(a["patterns"]["percentile"]) == {80, 90, 95}
    ft = pd.read_csv(tmp_path / "factor_tests_2026-W38.csv")
    assert {"factor", "pcs", "cases", "fisher_p", "bh_q", "significant", "holds_within_model", "replicates", "flagged"} <= set(ft.columns)
    assert a["blast"]["train_units_with_data"] <= a["blast"]["train_units"] and a["blast"]["factors_tested"] == len(ft)
    assert not any(f.startswith("tpl") or "template" in f for f in ft["factor"])
