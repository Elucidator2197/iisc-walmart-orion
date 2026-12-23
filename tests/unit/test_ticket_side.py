"""Ticket side: label classifier (unseen templates), fix classifier, K0, vector database, retrieval metrics, duplicate groups (hand examples)."""

import copy
import json

import numpy as np
import pandas as pd
import pytest

from ew.classifiers import fix_text as FT
from ew.classifiers import label_data as LD
from ew.classifiers import label_text as LT
from ew.core import config, paths
from ew.explain import duplicates as DU
from ew.explain import retrieval as RT
from ew.explain import vector as VC


# ------------------------------------------------------------------------------------------------ label classifier
def label_table(n_per_week=120, seed=0):
    rng = np.random.RandomState(seed)
    rows = []
    for w in range(35, 40):
        for i in range(n_per_week):
            hw = rng.rand() < 0.5
            letters = "abcdefghijklmnop"
            tmpl = f"catalogue item {letters[rng.randint(0, 16)]}{letters[rng.randint(0, 16)]} template" if rng.rand() < 0.5 else "free " + "".join(rng.choice(list(letters), 7))
            word = "replace battery screen hardware" if hw else "reinstall software license outlook"
            rows.append({"number": f"INC{w}{i:04d}", "ticket_key": f"tk_{w}_{i}", "opened_at": pd.Timestamp("2026-08-24") + pd.Timedelta(weeks=w - 35, days=int(rng.randint(0, 5))),
                         "short_description": f"{tmpl} {word}", "description": f"details {word} {rng.randint(0, 1000)}", "resolution": "Hardware replaced / repaired" if hw else "Software fix / reinstall"})
    return pd.DataFrame(rows)

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def label_provider():
    cfg = copy.deepcopy(config.load_contest_config("label_classifier"))
    cfg["text"]["sample"] = 400
    t = label_table()
    t["label"] = LD.label_of(t["resolution"])
    t["week"] = LD.week_of(t["opened_at"])
    t["template"] = t["short_description"].str.lower().str.replace(r"\d+", "#", regex=True)
    return LD.LabelProvider(cfg, t), cfg


def test_hardware_and_software_fixes_are_labelled_and_other_fixes_are_not():
    r = pd.Series(["Hardware replaced / repaired", "Software fix / reinstall", "Unresolved / other", "Network fix", "Reimage / rebuild"])
    assert list(LD.label_of(r)) == [1, 0, -1, -1, 1]


def test_no_template_is_in_both_the_training_and_the_validation_tickets():
    prov, _ = label_provider()
    for fold in ("2026-W36", "2026-W38"):
        train, valid = prov.get("dev", fold)
        assert len(train) and len(valid)
        assert not set(train["template"]) & set(valid["template"])
        assert (train["week"] < fold).all() and (valid["week"] == fold).all()


def test_the_contest_metric_is_the_roc_auc_on_the_unseen_template_tickets():
    from sklearn.metrics import roc_auc_score
    prov, cfg = label_provider()
    cand = LT.LabelTextCandidate("ridge", 1, cfg)
    train, valid = prov.get("dev", "2026-W37")
    preds, m, resolved = cand.fit_score(train, valid, {"alpha": 1.0, "ngram_range": [1, 1], "min_df": 1, "sublinear_tf": True}, 0)
    assert m["roc_auc"] == pytest.approx(roc_auc_score(preds["label"], preds["score"]))     # computed on exactly the saved validation rows
    assert m["n_valid_tickets"] == len(valid) == len(preds) and m["roc_auc"] > 0.9
    assert sum(sum(r) for r in m["confusion_matrix"]) == len(valid) and "clf__alpha" in resolved
    # a classifier that only memorises templates scores worse on unseen ones than on a random split: the contest uses the unseen ones
    weak = cand.fit_score(train, valid.assign(short_description="zzz", description="zzz"), {"alpha": 1.0, "ngram_range": [1, 1], "min_df": 1, "sublinear_tf": True}, 0)[1]
    assert weak["roc_auc"] < m["roc_auc"]


def test_the_label_grid_has_264_runs_plus_three_embedding_settings_all_tier_1():
    """The first plan's 267 settings are Tier 1 and still the first of their families; EXTENDED_GRIDS added Tier 2 settings and LightGBM (3 Tier 1 settings)."""
    from ew.contest.grid import expand_grid
    g = expand_grid(config.load_contest_config("label_classifier"))
    t1 = [s for s in g if s.tier == 1]
    assert len(t1) == 270 and sum(s.candidate_name not in ("minilm_logistic", "lightgbm") for s in t1) == 264 and sum(s.candidate_name == "lightgbm" for s in t1) == 3
    assert len({s.candidate_name for s in g}) == 9


# ------------------------------------------------------------------------------------------------ fix classifier
def fix_pool():
    rng = np.random.RandomState(1)
    rows = []
    for i in range(300):
        kind = i % 3
        fix = ("Disk cleanup", "Restart / power cycle", "Driver / patch update")[kind]
        words = ("disk space low drive full", "laptop will not boot power off", "keyboard dock monitor hardware fault")[kind]
        rows.append({"number": f"INC{i:05d}", "ticket_key": f"tk{i}", "short_description": f"{words} {i}", "description": words + " details", "resolution": fix,
                     "fixed_at": pd.Timestamp("2026-08-01") + pd.Timedelta(hours=i), "nn_eligible": i % 2 == 0, "has_telemetry": i % 4 == 0,
                     "opened_at": pd.Timestamp("2026-08-01") + pd.Timedelta(hours=i - 5), "ref_day": "2026-08-01"})
    t = pd.DataFrame(rows)
    from ew.cases import features as F
    for c in F.FEATURE_COLS:
        t[c] = rng.randn(len(t))
    return t


def test_small_fix_classes_are_merged_and_the_reference_is_the_most_common_class():
    y = pd.Series(["a"] * 20 + ["b"] * 17 + ["c"] * 3 + ["d"] * 2)
    classes, lab = FT.merged_classes(y, 15, "Other fix")
    assert classes == ["Other fix", "a", "b"] and (lab == "Other fix").sum() == 5


def test_every_fix_candidate_scores_every_class_and_the_reference_is_in_the_report():
    cfg = copy.deepcopy(config.load_contest_config("fix_classifier"))
    cfg["tickets"]["min_class_cases"] = 5

    class Store:
        def get(self, numbers, texts_fn):
            return np.array([np.eye(8)[int(n[3:]) % 3] + 0.01 * np.random.RandomState(int(n[3:])).randn(8) for n in numbers], dtype="float32")
    pool = fix_pool()
    train, valid = pool.iloc[:240].copy(), pool.iloc[240:].copy()
    for name, params in [("most_common_fix", {}), ("text_logistic", {"C": 1, "class_weight": "none"}), ("text_ridge", {"alpha": 1}), ("text_linear_svm", {"C": 0.3}),
                         ("nearest_tickets", {"k": 5, "weighting": "similarity"}), ("hybrid_text_telemetry", {"alpha": 0.7})]:
        fam = next(c["family"] for c in cfg["candidates"] if c["name"] == name)
        cand = FT.FixCandidate(name, fam, 1, cfg, store=Store())
        preds, m, _ = cand.fit_score(train, valid, params, 0)
        assert len(preds) == len(valid) and m["n_classes"] == 3 and 0 <= m["top1"] <= m["top3"] <= 1
        assert "reference_top1" in m and sum(sum(r) for r in m["confusion_matrix"]) == len(valid)
        if name not in ("most_common_fix",):
            assert m["top1"] > m["reference_top1"] + 0.3, name                       # the toy words separate the three fixes


def test_top3_floor_a_candidate_below_the_reference_top3_cannot_win(tmp_path):
    from ew.contest import selector
    rows = []
    for cand, f1, t3 in (("most_common_fix", 0.10, 0.80), ("text_ridge", 0.40, 0.70), ("text_logistic", 0.35, 0.90)):
        for fold in ("2026-W36", "2026-W37", "2026-W38", "2026-W39"):
            rows.append({"key": f"{cand}{fold}", "candidate": cand, "family": cand, "scale": "full", "status": "ok", "fold": fold, "seed": 0, "stage": 1, "tier": 1, "frame_hash": "h", "code_hash": "c",
                         "params_json": json.dumps({"setting": {"x": cand}, "reference": cand == "most_common_fix", "simplicity_rank": 1 if cand == "most_common_fix" else 2}),
                         "metrics_json": json.dumps({"f1_macro": f1, "top3": t3, "reference_top3": 0.8})})
    out = FT.decide_fix("fix_classifier", pd.DataFrame(rows), "full", {"metric": "f1_macro", "margin": 0.006, "switching": {"min_gain": 0.008, "folds_better": 3}})
    body = json.loads(out.read_text())
    assert body["winner"]["candidate"] == "text_logistic" and body["top3_floor"] == pytest.approx(0.8)
    assert {s["candidate"]: s["passes_floor"] for s in body["settings"]}["text_ridge"] is False


# ------------------------------------------------------------------------------------------------ vector database
def test_qdrant_recalls_exact_search_on_1000_synthetic_vectors_at_default_settings(tmp_path):
    from qdrant_client import QdrantClient
    rng = np.random.RandomState(0)
    pool = rng.randn(1000, 32).astype("float32")
    pool /= np.linalg.norm(pool, axis=1, keepdims=True)
    q = pool[:50] + 0.05 * rng.randn(50, 32).astype("float32")
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    truth, tsc = VC.exact_topk(q, pool, 10)
    client = QdrantClient(location=":memory:")
    cfg = config.load_contest_config("vectordb")
    VC.build_collection(client, "tickets", pool, [{"number": str(i)} for i in range(1000)], cfg["vector"]["defaults"])
    hits = [[h[0] for h in VC.query(client, "tickets", v, 10, None)] for v in q]
    recall = np.mean([len(set(h) & set(t)) / 10 for h, t in zip(hits, truth)])
    assert recall == pytest.approx(1.0) and client.get_collection("tickets").points_count == 1000


def test_exact_search_hand_example():
    pool = np.array([[1, 0], [0, 1], [0.6, 0.8], [-1, 0]], dtype="float32")
    idx, sc = VC.exact_topk(np.array([[1, 0]], dtype="float32"), pool, 3)
    assert list(idx[0]) == [0, 2, 1] and sc[0] == pytest.approx([1.0, 0.6, 0.0])


def test_vector_grid_has_the_55_hnsw_settings_the_defaults_and_the_qdrant_server_entry():
    from ew.contest.grid import expand_grid
    g = expand_grid(config.load_contest_config("vectordb"))
    h = [s for s in g if s.candidate_name == "hnsw"]
    assert len(h) == 55 and sum(s.tier == 1 for s in h) == 13 and sum(bool(s.reference) for s in h) == 1
    t1 = [s.params for s in h if s.tier == 1 and not s.reference]
    assert {p["m"] for p in t1} == {16, 32} and {p["ef_construct"] for p in t1} == {128, 256} and {p["quantization"] for p in t1} == {"none"}
    assert {p["search_ef"] for p in t1} == {32, 64, 128}
    assert [s.candidate_name for s in g if s.candidate_name != "hnsw"] == ["qdrant_server"]


def vector_fixture(tmp_path):
    from ew.explain.embed import EmbeddingStore
    rng = np.random.RandomState(2)
    n = 400
    meta = pd.DataFrame({"number": [f"INC{i:05d}" for i in range(n)], "opened_at": pd.Timestamp("2026-08-26") + pd.to_timedelta(rng.randint(0, 24 * 7 * 3, n), unit="h")})
    iso = meta["opened_at"].dt.isocalendar()
    meta["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    emb = rng.randn(n, 16).astype("float16")
    emb = (emb / np.linalg.norm(emb.astype("float32"), axis=1, keepdims=True)).astype("float16")
    np.save(tmp_path / "e.npy", emb)
    meta.to_parquet(tmp_path / "m.parquet", index=False)
    cfg = copy.deepcopy(config.load_contest_config("vectordb"))
    store = EmbeddingStore(cfg["embeddings"], cache_dir=tmp_path / "cache", saved_file=tmp_path / "e.npy", saved_meta=tmp_path / "m.parquet")
    return cfg, meta, store


def test_without_hnswlib_the_index_study_rows_are_skipped_and_the_qdrant_server_is_not_measured(tmp_path, monkeypatch):
    import importlib.util
    from ew.contest.grid import Setting
    from ew.explain import hnsw_index as HI
    from ew.predictor import contests
    cfg, meta, store = vector_fixture(tmp_path)
    runner = contests.make_runner("vectordb", "vec_e2e", provider=VC.VectorProvider(cfg, meta, store), contest_cfg=cfg)
    runner.candidates = {"hnsw": HI.HNSWCandidate("hnsw", 1, cfg, store), "qdrant_server": HI.QdrantServerCandidate("qdrant_server", 2, cfg)}
    sets = [Setting("hnsw", "hnsw", {"m": 16, "ef_construct": 128, "quantization": "none", "search_ef": 64}, 1, False, 1),
            Setting("qdrant_server", "qdrant_server", {"server": "qdrant"}, 1, False, 2)]
    runner.run_jobs(sets, "dev", 1, seeds=[0])
    rows = runner.store.compact()
    q = rows[rows["candidate"] == "qdrant_server"]
    assert (q["status"] == "skipped").all() and q["reason_or_traceback"].str.contains("not measured").all()
    h = rows[rows["candidate"] == "hnsw"]
    if importlib.util.find_spec("hnswlib") is None:
        assert (h["status"] == "skipped").all() and h["reason_or_traceback"].str.contains("hnswlib").all()
        out = VC.decide_vector("vectordb", rows, "dev", runner.rules)
        assert json.loads(out.read_text())["status"] == "not measured"
    else:
        ok = h[h["status"] == "ok"]                       # with the library installed a fold that has queries is scored; a fold with no validation row is 'not judged', not a failure
        assert len(ok) >= 1 and json.loads(ok.iloc[0]["metrics_json"])["recall_at_10"] > 0.5
        assert h[h["status"] != "ok"]["reason_or_traceback"].str.startswith("not judged").all() and not (h["status"] == "failed").any()


def test_the_hnsw_study_recalls_exact_search_when_hnswlib_is_available(tmp_path):
    pytest.importorskip("hnswlib")
    from ew.explain import hnsw_index as HI
    cfg, meta, store = vector_fixture(tmp_path)
    prov = VC.VectorProvider(cfg, meta, store)
    train, valid = prov.get("dev", "2026-W37")
    cand = HI.HNSWCandidate("hnsw", 1, cfg, store)
    for q in ("none", "scalar_int8"):
        preds, m, _ = cand.fit_score(train, valid, {"m": 16, "ef_construct": 200, "quantization": q, "search_ef": 128}, 0)
        assert m["recall_at_10"] > 0.9 and m["index_used"] == "hnswlib" and m["p95_query_ms"] >= 0


def test_scalar_int8_rounding_keeps_a_vector_within_one_level():
    from ew.explain.hnsw_index import int8_round
    x = np.array([[0.0, 1.0], [0.5, 0.25], [1.0, 0.0]], dtype="float32")
    lo, hi = x.min(axis=0), x.max(axis=0)
    r = int8_round(x, lo, hi)
    assert np.abs(r - x).max() <= (hi - lo).max() / 255 / 2 + 1e-6 and r[0, 0] == 0.0 and r[2, 0] == 1.0


# ------------------------------------------------------------------------------------------------ retrieval
def test_retrieval_metrics_hand_example():
    # query 1: right at rank 2; query 2: right at rank 1 and 3; query 3: nothing right
    rel = np.array([[0, 1, 0, 0, 0], [1, 0, 1, 0, 0], [0, 0, 0, 0, 0]], dtype=bool)
    pq = RT.per_query(rel)
    assert pq["mrr"] == pytest.approx([0.5, 1.0, 0.0]) and pq["recall_at_1"] == pytest.approx([0, 1, 0]) and pq["recall_at_3"] == pytest.approx([1, 1, 0])
    assert pq["precision_at_3"] == pytest.approx([1 / 3, 2 / 3, 0.0]) and pq["recall_at_5"].mean() == pytest.approx(2 / 3)


def test_embeddings_are_adopted_only_if_they_beat_tfidf_on_both_mrr_and_precision_at_3():
    def rows(emb_mrr, emb_p3):
        out = []
        for cand, mrr, p3 in (("embedding_cosine", emb_mrr, emb_p3), ("tfidf_cosine", 0.5, 0.3), ("random_past_ticket", 0.1, 0.1)):
            out.append({"key": cand, "candidate": cand, "family": cand, "scale": "full", "status": "ok", "fold": "2026-W36", "seed": 0, "stage": 1, "tier": 1, "frame_hash": "h", "code_hash": "c",
                        "params_json": json.dumps({"setting": {"method": cand}, "reference": False, "simplicity_rank": 1}), "metrics_json": json.dumps({"mrr": mrr, "precision_at_3": p3})})
        return pd.DataFrame(out)
    rules = {"metric": "mrr", "margin": 0.006, "switching": {"min_gain": 0.008, "folds_better": 3}}
    both = json.loads(RT.decide_retrieval("retrieval", rows(0.6, 0.4), "full", rules).read_text())
    one = json.loads(RT.decide_retrieval("retrieval", rows(0.6, 0.2), "full", rules).read_text())
    assert both["embeddings_adopted_over_tfidf"] is True and one["embeddings_adopted_over_tfidf"] is False and one["serving_choice"] == "tfidf_cosine"


# ------------------------------------------------------------------------------------------------ duplicate groups
def test_leader_clustering_hand_example():
    # unit vectors: tickets 0, 1 close (cos 0.98); 2 is orthogonal; 3 close to 0 but opened 5 days later (outside a 3-day window); 4 close to 2
    e = np.array([[1, 0], [0.98, np.sqrt(1 - 0.98 ** 2)], [0, 1], [1, 0], [0.05, np.sqrt(1 - 0.05 ** 2)]], dtype="float32")
    t = np.array(["2026-09-01T00:00", "2026-09-01T10:00", "2026-09-01T11:00", "2026-09-06T00:00", "2026-09-06T01:00"], dtype="datetime64[m]")
    g = DU.leader_groups(e, t, 0.9, 3, batch=2)
    assert g[0] == g[1] == 0 and g[2] == 2 and g[3] == 3 and g[4] == 2 + 0 or g[4] == 4
    assert g[1] == g[0] and g[3] != g[0]                                     # the late ticket does not join the old group
    g_wide = DU.leader_groups(e, t, 0.9, 10, batch=2)
    assert g_wide[3] == g_wide[0]                                            # with a 10-day window it joins


def test_pair_measures_hand_example():
    table = pd.DataFrame({"number": ["A", "B", "C", "D"], "parent_incident": ["P", "P", "", ""], "problem_id": ["", "", "", ""],
                          "resolution": ["x", "x", "x", "y"], "opened_at": pd.to_datetime(["2026-09-01"] * 4)})
    pairs = DU.truth_pairs(table, 3)
    assert pairs == {(0, 1)}
    # groups: {A, B} and {C, D}: one within-group pair is linked of two (precision 0.5), the linked pair is found (recall 1), F1 2/3
    m = DU.pair_measures(np.array([0, 0, 2, 2]), table, pairs)
    assert m["pair_precision"] == pytest.approx(0.5) and m["pair_recall"] == pytest.approx(1.0) and m["pair_f1"] == pytest.approx(2 / 3)
    assert m["share_grouped"] == 1.0 and m["group_size_median"] == 2.0 and m["merged_triage_steps"] == 2
    assert m["purity"] == pytest.approx(0.5)                                 # pairs: (A,B) same fix, (C,D) different -> 1 of 2


def test_templated_tickets_are_left_out_by_the_cut():
    t = pd.DataFrame({"short_description": ["Whole unit replacement 1"] * 12 + ["printer 4 broken"], "opened_at": pd.Timestamp("2026-09-01")})
    assert DU.templated(t, 10).sum() == 12 and DU.templated(t, 20).sum() == 0


def test_duplicate_grid_is_324_tier_1_settings_plus_the_tier_2_methods():
    from ew.contest.grid import expand_grid
    g = expand_grid(config.load_contest_config("duplicates"))
    t1 = [s for s in g if s.tier == 1]
    assert len(t1) == 324 and len({s.candidate_name for s in t1}) == 1                      # Tier 1 is the first plan's; EXTENDED_GRIDS added Tier 2 settings only
    assert len(g) - len(t1) >= 9 + 18 and all(s.tier == 2 for s in g[324 + 9 + 18:])
    assert {s.params["threshold"] for s in t1} == {0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975}


def test_average_link_and_knn_graph_group_close_tickets():
    e = np.array([[1, 0], [0.99, np.sqrt(1 - 0.99 ** 2)], [0, 1], [0.02, np.sqrt(1 - 0.02 ** 2)]], dtype="float32")
    t = np.array(["2026-09-01T00:00", "2026-09-01T01:00", "2026-09-01T02:00", "2026-09-01T03:00"], dtype="datetime64[m]")
    a = DU.average_link_groups(e, t, 0.9, 3, 100)
    k = DU.knn_graph_groups(e, t, 1, 0.9, 3, 100)
    for g in (a, k):
        assert g[0] == g[1] and g[2] == g[3] and g[0] != g[2]
