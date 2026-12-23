"""Block 2 of step 22-W: the knowledge-graph world of 21-L (GraphH, saved LTRH rankers) extended to the tickets opened from 7 Sep 2026, so that the graph of every test Saturday is rebuilt from the tickets
resolved before it. Nothing is trained or tuned: the 41 fix types are the saved centres of kg_v2 (results/kg_v2/fixtypes/centroids.npy), a new close note is embedded with the same all-MiniLM-L6-v2 model and joins its
nearest saved centre (FAISS, exact); the 205 teams, the PageRank setting, the B2 / B3 settings and the two LightGBM rankers are the saved ones (results/kgh_v1/alerts_w15/).

What is added to the old table (results/kg_v1/tickets/tickets.parquet, tickets opened before 7 Sep):
  - the P tickets opened from 7 Sep (structured fields from the weekly ticket files W37-W44),
  - for the tickets of the 8 issues that were not yet resolved on 7 Sep or opened later: the close note (memory only, never written), its fix type, and "has text" (the rule of kg_v1.embed: any of short description,
    description or close note not empty), which makes a resolved ticket a possible past ticket exactly as before.
The rows of the old table keep their place and their stored fix types, so the graph of any validation Saturday is the graph of 21-L.
Family signals (the 12 reading families of mixed_v2): the stored family scores end on 6 Sep, so for a test Saturday the PC's "unusual now" links and the family seeds of a query do not exist, and a ticket opened
after 6 Sep has no family state. `now_families=False` does the same on a validation Saturday (the like-for-like reference); the 21-Q3 ablation of the PC-to-family links found no change (0.0).
"""

from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import kgh
from ew.compare_v1 import kgw as KW
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.frame_v3b import settings as FS
from ew.kg import graph as G0
from ew.kg import query as QU
from ew.kg import settings as KS
from ew.kg import tickets as T1
from ew.kg_v2 import fixtypes as FX2
from ew.kg_v2 import settings as KS2
from ew.kg_v2 import targets as TG2

NOTE_ONLY = ["FT02", "FT33", "FT39", "FT06", "FT38", "FT32", "FT35", "FT12", "FT21"]      # the nine note-only types of 21-Q3 item 2 (named there on validation)
END_OLD = KS.END_VAL
LAST_WEEK = 44
TEXT = ["short_description", "description", "close_notes"]
FIELDS = ["close_code", "resolution", "u_resolution_type", "category", "subcategory", "assignment_group", "state"]


class NullWhy:
    """No family signal at all (every PC-day has none)."""

    def top2(self, pc_key, day):
        return np.full((len(np.asarray(pc_key)), 2), -1, dtype=np.int64)


def _read_text(tks: set, weeks, log) -> Dict[str, str]:
    """{tk: close note} and has-text flags for the wanted tickets (memory only)."""
    ts = paths.get_ticket_store()
    note, has_text = {}, {}
    cols = ["number", "short_description", "description", "close_notes"]
    for w in weeks:
        f = ts / f"2026-W{w:02d}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f, columns=cols)
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        d = d[d["tk"].isin(tks)]
        parts = [T1.clean(d[c]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip() for c in TEXT]
        for tk, a, b, c in zip(d["tk"], *parts):
            if tk in has_text:
                continue
            has_text[tk] = bool(a or b or c)
            note[tk] = c
    return note, has_text


def _structured_new(P_new: pd.DataFrame, log) -> pd.DataFrame:
    ts = paths.get_ticket_store()
    want = set(P_new["tk"])
    cols = ["number"] + FIELDS + ["cause", "u_workaround", "u_possible_root_cause", "close_notes"]
    parts = []
    for w in range(37, LAST_WEEK + 1):
        f = ts / f"2026-W{w:02d}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f, columns=cols)
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        parts.append(d[d["tk"].isin(want)].drop(columns=["number"]))
    S_ = pd.concat(parts, ignore_index=True).drop_duplicates("tk")
    out = P_new.merge(S_, on="tk", how="left")
    out["has_close_notes"] = T1.clean(out["close_notes"]).notna()
    out["has_cause"] = T1.clean(out["cause"]).notna()
    out["has_workaround"] = T1.clean(out["u_workaround"]).notna()
    out["has_root_cause"] = T1.clean(out["u_possible_root_cause"]).notna()
    for c in ("close_code", "resolution", "u_resolution_type", "category", "subcategory", "assignment_group"):
        out[c] = T1.clean(out[c])
    log(f"new tickets opened from 7 Sep: {len(out):,}; with a structured row in the weekly files: {int(out['state'].notna().sum()):,}")
    return out


def build_table(log=KS.log):
    """The extended ticket table and its labels. Returns (t, fix_clean labels, team labels (blanked outside the 205), fix_new_info)."""
    t0 = time.time()
    old = pd.read_parquet(KS.sub("tickets") / "tickets.parquet")
    n_old = len(old)
    P = FS.load_population()
    P["opened"] = pd.to_datetime(P["opened"])
    P["resolved"] = pd.to_datetime(P["resolved"])
    new = P[(P["opened"] >= END_OLD) & ~P["tk"].isin(set(old["tk"]))].copy()
    new = _structured_new(new, log)
    keep = [c for c in old.columns if c in new.columns]
    t = pd.concat([old[keep], new[keep]], ignore_index=True)
    for c in ("opened", "resolved"):
        t[c] = pd.to_datetime(t[c]).astype("datetime64[ns]")
    vi = pd.read_parquet(KS.sub("vectors") / "vector_index_full.parquet")
    has_vec = np.zeros(len(t), bool)
    has_vec[vi["row"].to_numpy()] = True
    target = t["any_target"].to_numpy(bool)
    res = t["resolved"].notna().to_numpy()
    # tickets of the 8 issues, resolved, without a stored vector or fix type: their text is read now
    need = target & res & ~has_vec
    tks = set(t["tk"].to_numpy()[need])
    note, has_text = _read_text(tks, range(5, LAST_WEEK + 1), log)
    rows_need = np.flatnonzero(need)
    ht = np.array([has_text.get(tk, False) for tk in t["tk"].to_numpy()[rows_need]])
    has_vec[rows_need[ht]] = True
    log(f"extended table {len(t):,} rows ({n_old:,} old + {len(new):,} new); tickets of the 8 issues resolved and without a stored vector: {len(rows_need):,}; with some text (possible past tickets): {int(ht.sum()):,}")
    # fix types: stored for the old rows, the nearest SAVED centre for the others
    names = TG2.fixtype_names()
    name_of = {int(i): n for i, n in zip(names["fixtype"], names["name"])}
    c50 = [name_of[i] for i in sorted(name_of)]
    a = pd.read_parquet(KS2.sub("fixtypes") / "assignments.parquet")
    fix = np.full(len(t), None, dtype=object)
    fix[a["row"].to_numpy()] = [name_of[int(x)] for x in a["fixtype"]]
    stored = np.flatnonzero(np.array([x is not None for x in fix]))
    cent = np.load(KS2.sub("fixtypes") / "centroids.npy").astype(np.float32)
    store = algos.build("vector_store", "faiss_flat", None, KS2.SEED).fit(cent, np.arange(len(cent), dtype=np.int64), {"day": np.zeros(len(cent))})
    emb = algos.build("embedder", "minilm", None, KS2.SEED).fit()
    # gate 1: the same model and the same saved centres give the stored type for old close notes
    rng = np.random.RandomState(0)
    samp = rng.choice(stored, size=min(600, len(stored)), replace=False)
    note_old, _ = _read_text(set(t["tk"].to_numpy()[samp]), range(5, 37), log)
    keys = [tk for tk in t["tk"].to_numpy()[samp] if len(note_old.get(tk, "")) >= 3]
    V = emb.encode([note_old[tk] for tk in keys])
    ids, _ = store.search(V.astype(np.float32), 1)
    row_of = pd.Series(np.arange(len(t)), index=t["tk"].to_numpy())
    same = int(sum(c50[int(i)] == fix[int(row_of[tk])] for i, tk in zip(ids[:, 0], keys)))
    gate = {"old_close_notes_re_embedded": len(keys), "same_fix_type_as_stored": same}
    log(f"gate: {same} of {len(keys)} old close notes re-embedded join the stored fix type")
    # the new assignments (outcome labels: only a resolved ticket with a note of 3 or more characters)
    todo = [r for r in rows_need if len(note.get(t["tk"].iat[r], "")) >= 3]
    Vn = np.zeros((len(todo), 384), dtype=np.float32)
    for a0 in range(0, len(todo), 2000):
        Vn[a0:a0 + 2000] = emb.encode([note[t["tk"].iat[r]] for r in todo[a0:a0 + 2000]])
    ids, sims = store.search(Vn, 1)
    for r, i in zip(todo, ids[:, 0]):
        fix[r] = c50[int(i)]
    info = {"tickets_of_the_8_issues_resolved_without_stored_type": int(len(rows_need)), "with_a_close_note_assigned": int(len(todo)), "median_cosine_to_centre": float(np.median(sims[:, 0])) if len(todo) else float("nan"),
            "share_cosine_0.5_or_more": float((sims[:, 0] >= 0.5).mean()) if len(todo) else float("nan"), **gate, "seconds": round(time.time() - t0, 1)}
    fix_clean = np.array([None if (x is None or x in KW.GENERIC or not res[i]) else x for i, x in enumerate(fix)], dtype=object)
    fix_all = np.array([x if res[i] else None for i, x in enumerate(fix)], dtype=object)            # with the generic types (the 50), for reports
    # teams: the 205 of the saved world, all other groups are blanked in the graph
    oldt = pd.read_parquet(KS.sub("tickets") / "tickets.parquet", columns=["assignment_group", "any_target", "resolved"])
    cand_old = np.zeros(n_old, bool)
    cand_old[vi["row"].to_numpy()] = True
    cand_old &= oldt["any_target"].to_numpy(bool) & oldt["resolved"].notna().to_numpy()
    teams = sorted(set(x for x in oldt["assignment_group"].to_numpy(dtype=object)[cand_old] if x is not None))
    ag = t["assignment_group"].to_numpy(dtype=object)
    tset = set(teams)
    in_team = np.array([x in tset for x in ag])
    info["teams_saved"] = len(teams)
    info["new_candidates_with_a_team_outside_the_saved_205"] = int((target & res & has_vec & ~in_team & (np.arange(len(t)) >= n_old)).sum())
    t["assignment_group_raw"] = t["assignment_group"]
    t["assignment_group"] = pd.Series(np.where(in_team, ag, None), dtype=object)
    team_lab = np.where(res & target, t["assignment_group_raw"].to_numpy(dtype=object), None)
    return t, fix_clean, fix_all, team_lab, has_vec, teams, info


class XData:
    pass


def world(now_families: bool = True, log=KS.log, con=None):
    """The extended world. `now_families` False: the PC's family links on the day and the families seeded by a query are removed (the stored family scores end on 6 Sep); past tickets keep their stored family state."""
    t, fix_clean, fix_all, team_lab, has_vec, teams, info = build_table(log)
    D = XData()
    D.t = t
    D.target = t["any_target"].to_numpy(bool)
    D.has_vec = has_vec
    D.flags = t[[f"t{i}" for i in range(KS.K)]].to_numpy(bool)
    wk = T1.week_of(t["opened"])
    D.year = t["opened"].dt.year.to_numpy()
    D.wk = np.where(D.year == 2026, wk, 0)
    keep = [c for c in TG2.fixtype_names().sort_values("fixtype")["name"] if c not in KW.GENERIC]
    D.keep = keep
    D.fix = fix_clean
    gid = np.zeros((len(t), KS.K), dtype=np.int64)
    why = QU.Why()
    w = kgh.WorldH.__new__(kgh.WorldH)
    w.log, w.D = log, D
    w.ctx = SimpleNamespace(D=D, gid=gid, why=why)
    w.fix_clean = TG2.Target("fixtype_clean", fix_clean, keep)
    pcs_all = list(dict.fromkeys(t["pc"].to_numpy()[D.target]))
    w.base = G0.Inputs(D, gid, pcs_all, lambda pc_of, sat: why.top2(pc_of, sat), None, log)
    b = w.base
    assert list(b.teams) == list(teams), "team list differs from the saved one"
    w.team_t = TG2.Target("team", team_lab, list(b.teams))
    import copy

    def relabel(lab, classes):
        inp = copy.copy(b)
        inp.fix = lab[b.rows]
        inp.classes = list(classes)
        return inp
    w.inp = {"fixtype": relabel(fix_clean, keep), "team": relabel(team_lab, b.teams)}
    w.target = {"fixtype": w.fix_clean, "team": w.team_t}
    w._ctx, w._graph, w._day, w._graph_h = {}, {}, {}, {}
    w._con = con
    w.half_life_default = 90.0
    w.table, w.fix_all, w.info = t, fix_all, info
    if not now_families:
        w.ctx.why = NullWhy()                                         # day_state reads ctx.why; the ticket states were built above with the stored scores
    return w


def add_pcs(W, pcs: List[str], log=KS.log) -> int:
    """PCs that are no node of the world (no ticket of the 8 issues so far) join the PC list at the end, with the registry model (a model not in the model list gets -1), as in 21-D4."""
    base = W.base
    new = [p for p in dict.fromkeys(pcs) if p not in base.pc_ix]
    if not new:
        return 0
    n_old = len(base.pcs)
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
    mod = reg.reindex(new).astype("object")
    blank = (mod.isna() | (mod.astype(str).str.strip() == "")).to_numpy()
    mix = {m_: i for i, m_ in enumerate(base.models)}
    m_new = np.array([mix.get(x, -1) if not b else -1 for x, b in zip(mod, blank)], dtype=np.int64)
    assert W.inp["fixtype"].pcs is base.pcs and W.inp["team"].pc_ix is base.pc_ix
    base.pcs.extend(new)
    base.pc_ix.update({p: n_old + i for i, p in enumerate(new)})
    ext = np.concatenate([base.model_of, m_new])
    for o in (base, W.inp["fixtype"], W.inp["team"]):
        o.model_of = ext
    W._ctx, W._graph, W._day, W._graph_h = {}, {}, {}, {}
    log(f"world extended: {len(new):,} PCs added at query time ({n_old:,} -> {len(base.pcs):,}); registry model blank {int(blank.sum())}, model name not among the known models {int(((~blank) & (m_new < 0)).sum())}")
    return len(new)


def score(W, Q: pd.DataFrame, meta: dict, boosters: dict, log=KS.log) -> Dict[str, Dict[str, np.ndarray]]:
    """B1, B2, B3 (saved settings), PageRank on GraphH (saved setting) and the saved ranker for the queries Q (pc, issue, day)."""
    from ew.compare_v1 import kg as K
    pr = W.score_pr_h(Q, meta["pagerank_setting"], log)
    out = {}
    for kind in K.KINDS:
        s2, s3 = meta["kinds"][kind]["b2_setting"], meta["kinds"][kind]["b3_setting"]
        b1, b2, b3 = W.score("B1", {}, kind, Q), W.score("B2", s2, kind, Q), W.score("B3", s3, kind, Q)
        F = K.features(None, kind, b1, b2, b3, pr[kind], Q["issue"].to_numpy())
        ltr = boosters[kind].predict(F.reshape(-1, F.shape[2])).reshape(F.shape[0], F.shape[1]).astype(np.float32)
        out[kind] = {"B1": b1, "B2": b2, "B3": b3, "PRH": pr[kind], "LTRH": ltr}
    return out
