"""Alert reasons (Shapley, variant A), the ticket helper, the embedding store, ticket text rules, snapshot windows, the restricted population."""

import copy

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.classifiers import tickets as T
from ew.core import config
from ew.explain import embed as EM
from ew.explain import helper as HP
from ew.explain import reasons as RS
from ew.explain import shapley as SH
from ew.explain.kg import factors as FX
from ew.explain.kg import symptoms as SY

EX = config.load_section("explain")


# ------------------------------------------------------------------------------------------------ Shapley
class Linear:
    """predict_proba-like model whose output is linear in the inputs: its Shapley values are known exactly."""

    def __init__(self, w):
        self.w = np.asarray(w, float)

    def predict_proba(self, z):
        p = z @ self.w
        return np.column_stack([-p, p])


def test_shapley_values_add_up_exactly_and_equal_the_hand_worked_values_for_a_linear_model():
    cols = [f"{m}_{s}" for m in ("perf_score", "cpu_util") for s in ("mean", "slope")] + ["det_a"]
    groups = SH.reading_groups(cols, ["det_a"])
    assert groups == {"perf_score": [0, 1], "cpu_util": [2, 3], "det_a": [4]}
    w = np.array([1.0, 2.0, -1.0, 0.5, 4.0])
    bg = np.zeros((1, 5))                                                   # one background row of zeros: phi_group = sum(w * x) over the group, exactly
    x = np.array([[1.0, 1.0, 2.0, 2.0, 0.5], [0.0, 0.0, 0.0, 0.0, 0.0]])
    res = SH.explain(Linear(w), x, bg, groups, {"permutations": 7, "seed": 1})
    assert res["phi"].iloc[0].to_dict() == pytest.approx({"perf_score": 3.0, "cpu_util": -1.0, "det_a": 2.0})
    assert res["additivity_gap"] < 1e-9 and res["phi"].iloc[1].abs().sum() == 0
    top = SH.top_reasons(res["phi"], 2)
    assert [k for k, _ in top[0]] == ["perf_score", "det_a"]


def test_shapley_reasons_for_b_and_a_plus_b_name_the_detector_score_players():
    cols = [f"{m}_{s}" for m in F.METRICS[:3] for s in ("mean", "slope")] + ["ab_metric__x"]
    rng = np.random.RandomState(0)
    bg = rng.randn(30, len(cols))
    x = bg[:2].copy()
    x[:, -1] += 5
    out = RS.shapley_reasons(Linear(np.r_[np.zeros(6), 1.0]), x, bg, cols, {"permutations": 16, "seed": 0, "top": 2}, "A+B", ["ab_metric__x"])
    assert out[0]["variant"] == "A+B" and out[0]["reasons"][0]["player"] == "ab_metric__x" and out[0]["reasons"][0]["is_detector_score"] is True
    assert out[0]["additivity_gap"] < 1e-9 and out[0]["max_sampling_error"] >= 0


def test_variant_a_reasons_are_the_detectors_that_fired_and_the_readings_beyond_the_healthy_cutoff():
    healthy = pd.DataFrame({c: np.arange(100, dtype=float) for c in F.FEATURE_COLS})
    cuts = SY.cutoffs(healthy, 80)
    row = healthy.iloc[50].copy()
    row["cpu_util_mean"] = 95.0                       # beyond the 80th percentile
    row["perf_score_mean"] = 3.0                      # below the 20th percentile: low is bad
    r = RS.a_reasons(row, {"iforest": 0.9, "pca": 0.2, "zscore": float("nan")}, {"iforest": 0.7, "pca": 0.5, "zscore": 1.0}, cuts, 3)
    assert [d["detector"] for d in r["detectors_fired"]] == ["iforest"] and r["variant"] == "A"
    names = [b["symptom"] for b in r["readings_beyond_healthy"]]
    assert "cpu_util:level" in names and "perf_score:level" in names and r["n_readings_beyond"] == len(names) or r["n_readings_beyond"] >= 2


# ------------------------------------------------------------------------------------------------ embeddings
def test_embedding_store_looks_up_saved_rows_and_embeds_only_the_missing_tickets(tmp_path, monkeypatch):
    saved = np.eye(4, 8, dtype="float16")
    np.save(tmp_path / "e.npy", saved)
    pd.DataFrame({"number": ["A", "B", "C", "D"]}).to_parquet(tmp_path / "m.parquet", index=False)
    cfg = copy.deepcopy(config.load_contest_config("vectordb")["embeddings"])
    store = EM.EmbeddingStore(cfg, cache_dir=tmp_path / "cache", saved_file=tmp_path / "e.npy", saved_meta=tmp_path / "m.parquet")
    asked = []
    monkeypatch.setattr(EM, "encode", lambda texts, cfg=None: (asked.append(list(texts)), np.ones((len(texts), 8), dtype="float16") * 0.5)[1])
    out = store.get(["B", "X", "A", "Y"], lambda miss: [f"text {m}" for m in miss])
    assert asked == [["text X", "text Y"]] and (out[0] == saved[1]).all() and (out[2] == saved[0]).all() and (out[1] == 0.5).all()
    again = EM.EmbeddingStore(cfg, cache_dir=tmp_path / "cache", saved_file=tmp_path / "e.npy", saved_meta=tmp_path / "m.parquet")
    out2 = again.get(["X", "Y"], lambda miss: pytest.fail("embedded again"))
    assert (out2 == 0.5).all() and again.has(["A", "X", "Z"]).tolist() == [True, True, False]


def test_a_saved_file_and_its_metadata_must_have_the_same_length(tmp_path):
    np.save(tmp_path / "e.npy", np.zeros((3, 4), dtype="float16"))
    pd.DataFrame({"number": ["A", "B"]}).to_parquet(tmp_path / "m.parquet", index=False)
    store = EM.EmbeddingStore(config.load_contest_config("vectordb")["embeddings"], cache_dir=tmp_path / "c", saved_file=tmp_path / "e.npy", saved_meta=tmp_path / "m.parquet")
    with pytest.raises(RuntimeError):
        store.lookup(["A"])


def test_embedding_text_is_title_then_the_first_300_characters_of_the_description():
    df = pd.DataFrame({"short_description": ["Title"], "description": ["x" * 400]})
    t = T.embedding_text(df, 300, ". ")[0]
    assert t == "Title. " + "x" * 300


def test_label_only_fields_never_enter_the_model_text():
    df = pd.DataFrame({"short_description": ["a"], "description": ["b"], "close_notes": ["secret fix"]})
    assert T.model_text(df)[0] == "a b" and "secret" not in T.model_text(df)[0]
    assert "close_notes" in T.LABEL_ONLY_FIELDS and "close_notes" not in T.MODEL_TEXT_FIELDS


# ------------------------------------------------------------------------------------------------ factors: only what was seen inside the window
def test_drivers_and_apps_count_only_if_seen_on_a_snapshot_inside_the_window(tmp_path):
    reg = pd.DataFrame({"pc_key": ["pc_1"], "host": ["host1"], "ambiguous": [False]})
    snaps = pd.DataFrame({"host": ["host1"] * 3, "snap_date": ["2026-08-01", "2026-08-20", "2026-09-10"], "name": ["old", "inside", "later"], "version": ["1", "2", "3"]})
    snaps.to_parquet(tmp_path / "drivers_snapshots.parquet", index=False)
    snaps.to_parquet(tmp_path / "apps_snapshots.parquet", index=False)
    end = F.to_day(pd.Timestamp("2026-08-30"))
    rows = pd.DataFrame({"pc_key": ["pc_1"], "end_day": [end]})
    got = FX.snapshot_sets(rows, "drv", 42, tmp_path, reg)[0]
    assert got == frozenset({"drv:old@1", "drv:inside@2"})                     # the snapshot of 10 Sep is after the window end
    assert FX.snapshot_sets(rows.assign(end_day=end + 30), "app", 42, tmp_path, reg)[0] == frozenset({"app:inside@2", "app:later@3"})
    hist = pd.DataFrame({"host": ["pc_1", "pc_1"], "day": pd.to_datetime(["2026-01-01", "2026-09-15"]), "model": ["old model", "new model"],
                         "manufacturer": "x", "chassis_type": "x", "operating_system": ["Windows 10", "Windows 11"]})
    mo = FX.model_os(rows, hist)
    assert mo["model"][0] == "old model" and mo["os"][0] == "Windows 10"      # the model after the window end is not used
    assert FX.factor_sets(rows, 42, tmp_path, hist, reg)[0] >= {"model:old model", "os:Windows 10", "drv:inside@2"}


# ------------------------------------------------------------------------------------------------ the ticket helper
class VecStore:
    def get(self, numbers, texts_fn):
        out = []
        for n in numbers:
            k = int(n[3:]) % 3
            v = np.eye(6)[k] + 0.02 * np.random.RandomState(int(n[3:])).randn(6)
            out.append(v / np.linalg.norm(v))
        return np.array(out, dtype="float32")


def helper_memory():
    rows = []
    for i in range(60):
        k = i % 3
        rows.append({"number": f"INC{i:05d}", "ticket_key": f"tk{i}", "opened_at": pd.Timestamp("2026-08-01") + pd.Timedelta(hours=i), "fixed_at": pd.Timestamp("2026-08-02") + pd.Timedelta(hours=i),
                     "resolution": ("Disk cleanup", "Restart / power cycle", "Driver / patch update")[k], "issue_type": ("Disk / Storage", "Boot / Power", "Hardware Fault")[k],
                     "short_description": f"title {k} {i}", "description": "d", "assignment_group": "g", "u_ci_class_name": "c"})
    return pd.DataFrame(rows)


def test_the_helper_gives_similar_tickets_likely_fix_action_and_the_duplicate_group():
    mem = helper_memory()
    h = HP.TicketHelper(mem, VecStore(), EX["helper"])
    ticket = pd.Series({"number": "INC00300", "ticket_key": "tk300", "opened_at": pd.Timestamp("2026-09-01"), "short_description": "new title 0 300", "description": "d",
                        "assignment_group": "g", "u_ci_class_name": "c"})                       # 300 % 3 == 0: looks like the disk tickets
    open_t = pd.DataFrame([{**ticket.to_dict(), "number": f"INC{303 + 3 * j:05d}", "ticket_key": f"tkx{j}", "opened_at": pd.Timestamp("2026-09-01") + pd.Timedelta(hours=j)} for j in range(3)]
                          + [{**ticket.to_dict(), "number": "INC00301", "ticket_key": "tky", "short_description": "other thing"}])
    out = h.help(ticket, open_t)
    assert len(out["similar_tickets"]) == 3 and out["similar_tickets"][0]["fix"] == "Disk cleanup" and out["similar_tickets"][0]["similarity"] > 0.9
    assert out["likely_fix"][0]["class"] == "Disk cleanup" and out["likely_issue"][0]["class"] == "Disk / Storage" and "disk" in out["suggested_action"].lower()
    assert out["duplicate_group"]["group_size"] >= 4 and "tk300" in out["duplicate_group"]["members"] and "tky" not in out["duplicate_group"]["members"]
    assert out["knowledge_graph"] is None
    assert all(s["ticket_key"] != "tk300" for s in out["similar_tickets"])


def test_the_helper_never_uses_a_ticket_fixed_after_the_ticket_was_opened():
    mem = helper_memory()
    mem.loc[mem["number"] == "INC00000", "fixed_at"] = pd.Timestamp("2026-12-01")
    h = HP.TicketHelper(mem, VecStore(), EX["helper"])
    ticket = pd.Series({"number": "INC00300", "ticket_key": "tk300", "opened_at": pd.Timestamp("2026-09-01"), "short_description": "t", "description": "d"})
    assert "tk0" not in {s["ticket_key"] for s in h.similar(ticket, 40)}
