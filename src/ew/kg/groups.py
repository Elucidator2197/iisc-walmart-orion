"""Incident groups (v3) and the fix-label check (v4) of kg_v1.

Training-week tickets (W22-W31, opened) of one issue are clustered with the `grouper` plug-in (agglomerative, cosine, average linkage). The distance threshold in {0.3, 0.4, 0.5} is chosen on the
training weeks only, by 5-fold-by-week cross-validation: groups are built on eight weeks, each ticket of the two held-out weeks joins its nearest centroid (or has none within the threshold), and the
share of held-out tickets (known fix) whose group's most common fix (among the group's known-fix members) equals their own fix is the score; a ticket without a group, or with a group with no
known fix, is predicted by the issue's most common fix. The chosen threshold builds the final groups on all training tickets; every other ticket with a vector is assigned to the nearest centroid
(its own text only). Words of a group: TF-IDF over the groups of the issue, only dictionary words (lower case, 3+ letters, in /usr/share/dict/words) that appear in at least 20 training tickets.
Texts are read in memory and never written; only counts and words go to the reports.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.kg import embed as EM
from ew.kg import settings as S
from ew.kg import tickets as T

THRESHOLDS = [0.3, 0.4, 0.5]
FOLDS = {"oof1": [22, 23], "oof2": [24, 25], "oof3": [26, 27], "oof4": [28, 29], "oof5": [30, 31]}
MIN_DOCS = 20
NAME_LIKE = {"tam"}                  # found by reading the labels: looks like a surname next to a first name
STOP_EXTRA = {"please", "thank", "thanks", "hello", "regards", "user", "ticket", "issue", "incident", "kindly", "request"}


def gdir():
    return S.sub("groups")


class Data:
    """Tickets with vectors: the target tickets of the 8 issues with their vector, fix class, week."""

    def __init__(self):
        self.t = pd.read_parquet(T.tdir() / "tickets.parquet")
        self.vi = pd.read_parquet(EM.vdir() / "vector_index_full.parquet")
        self.V = np.load(EM.vdir() / "vectors_full.npy")
        wk = T.week_of(self.t["opened"])
        self.year = self.t["opened"].dt.year.to_numpy()
        self.wk = np.where(self.year == 2026, wk, 0)
        train = (self.wk >= S.TRAIN_WEEKS[0]) & (self.wk <= S.TRAIN_WEEKS[1])
        self.keep = T.classes(self.t, train)
        self.fix = T.fix_class(self.t, self.keep).to_numpy(dtype=object)
        self.vrow = np.full(len(self.t), -1, dtype=np.int64)
        self.vrow[self.vi["row"].to_numpy()] = np.arange(len(self.vi))
        self.flags = self.t[[f"t{i}" for i in range(S.K)]].to_numpy(bool)
        self.target = self.t["any_target"].to_numpy(bool)
        self.has_vec = self.vrow >= 0
        from ew.frame_v3b import settings as FS
        from ew.frame_v3b import tickets as TK
        P = FS.load_population()
        order = TK.train_order(P)
        btr, bva = TK.block_tickets(P, "train", order), TK.block_tickets(P, "validation", order)
        bw = pd.concat([btr[["tk", "wk", "prim"]], bva[["tk", "wk", "prim"]]]).drop_duplicates("tk").set_index("tk")
        self.bwk = self.t["tk"].map(bw["wk"]).fillna(0).astype(int).to_numpy()          # week of the alert Saturday for the tickets of the train (22-31) and validation (32-36) blocks, else 0
        self.prim = self.t["tk"].map(bw["prim"]).fillna(-1).astype(int).to_numpy()


def modal(fixes: np.ndarray, classes: List[str]) -> np.ndarray:
    """Counts of each class among the known fixes."""
    c = np.zeros(len(classes))
    pos = {k: j for j, k in enumerate(classes)}
    for f in fixes:
        if f is not None and f in pos:
            c[pos[f]] += 1
    return c


def choose_threshold(D: Data, log=S.log) -> pd.DataFrame:
    classes = D.keep + [T.MERGED_FIX]
    rows = []
    for thr in THRESHOLDS:
        hit1 = hit3 = n = nogroup = ngroups = 0
        per_issue = {}
        for i in range(S.K):
            base = D.target & D.flags[:, i] & D.has_vec & (D.bwk >= S.TRAIN_WEEKS[0]) & (D.bwk <= S.TRAIN_WEEKS[1])
            h1 = h3 = m = ng = gcount = 0
            for fold, weeks in FOLDS.items():
                held = base & np.isin(D.bwk, weeks)
                tr = base & ~np.isin(D.bwk, weeks)
                if tr.sum() < 5 or held.sum() == 0:
                    continue
                g = algos.build("grouper", "agglomerative", {"distance_threshold": thr, "linkage": "average", "metric": "cosine"}, S.SEED).fit(D.V[D.vrow[tr]])
                lab = g.labels_
                fx = D.fix[tr]
                gc = np.zeros((len(g.centroids), len(classes)))
                for j in range(len(lab)):
                    if fx[j] is not None:
                        gc[lab[j], classes.index(fx[j])] += 1
                ic = modal(fx, classes)
                gh, _ = g.assign(D.V[D.vrow[held]])
                hf = D.fix[held]
                for j in range(len(hf)):
                    if hf[j] is None:
                        continue
                    cnt = gc[gh[j]] if gh[j] >= 0 and gc[gh[j]].sum() > 0 else ic
                    if gh[j] < 0:
                        ng += 1
                    order = np.argsort(-cnt, kind="stable")[:3]
                    m += 1
                    h1 += classes[order[0]] == hf[j]
                    h3 += hf[j] in [classes[o] for o in order]
                gcount += len(g.centroids)
            per_issue[i] = (m, h1, h3, gcount)
            hit1, hit3, n, nogroup, ngroups = hit1 + h1, hit3 + h3, n + m, nogroup + ng, ngroups + gcount
        rows.append({"distance_threshold": thr, "held_out_tickets_with_known_fix": n, "hit_at_1": hit1, "hit_at_3": hit3, "share_hit_at_1": hit1 / n, "share_hit_at_3": hit3 / n,
                     "share_without_group": nogroup / n, "groups_over_5_folds_and_8_issues": ngroups})
        log(f"  threshold {thr}: group's most common fix is right for {hit1 / n * 100:.2f}% of {n:,} held-out tickets (hit@3 {hit3 / n * 100:.2f}%), no group {nogroup / n * 100:.1f}%, {ngroups:,} groups")
    return pd.DataFrame(rows)


def final_groups(D: Data, thr: float):
    """Groups of each issue on all training tickets. Returns per issue the grouper, and arrays gid [tickets, 8] (global group number, -1 none) for every ticket with a vector."""
    gid = np.full((len(D.t), S.K), -1, dtype=np.int64)
    sim = np.zeros((len(D.t), S.K), dtype=np.float32)
    groupers, offset, meta = [], 0, []
    for i in range(S.K):
        tr = D.target & D.flags[:, i] & D.has_vec & (D.bwk >= S.TRAIN_WEEKS[0]) & (D.bwk <= S.TRAIN_WEEKS[1])
        g = algos.build("grouper", "agglomerative", {"distance_threshold": thr, "linkage": "average", "metric": "cosine"}, S.SEED).fit(D.V[D.vrow[tr]])
        groupers.append(g)
        allr = np.flatnonzero(D.target & D.flags[:, i] & D.has_vec)
        a, s = g.assign(D.V[D.vrow[allr]])
        gid[allr, i] = np.where(a >= 0, a + offset, -1)
        sim[allr, i] = s
        trr = np.flatnonzero(tr)
        for j in range(len(g.centroids)):
            meta.append({"issue": i, "group": offset + j, "local": j, "training_tickets": int(g.sizes[j])})
        offset += len(g.centroids)
    return groupers, gid, sim, pd.DataFrame(meta)


def dictionary() -> set:
    words = set()
    with open("/usr/share/dict/words", encoding="utf-8", errors="ignore") as f:
        for w in f:
            w = w.strip()
            if re.fullmatch(r"[a-z]{3,}", w):
                words.add(w)
    with open("/usr/share/dict/propernames", encoding="utf-8", errors="ignore") as f:          # first names are never labels (a person's name could hide among the words)
        words -= {w.strip().lower() for w in f}
    return words - NAME_LIKE


def group_words(D: Data, texts: List[str], gid: np.ndarray, meta: pd.DataFrame, n_words: int = 5) -> Dict[int, List[str]]:
    """Five most distinctive dictionary words of every group (TF-IDF over the groups of the issue, training tickets only)."""
    from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
    vocab_ok = dictionary()
    tr = D.target & D.has_vec & (D.bwk >= S.TRAIN_WEEKS[0]) & (D.bwk <= S.TRAIN_WEEKS[1])
    cv = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-z]{3,}\b", binary=True, stop_words="english")
    docs_all = [texts[r] for r in np.flatnonzero(tr)]
    X = cv.fit_transform(docs_all)
    df = np.asarray(X.sum(0)).ravel()
    names = cv.get_feature_names_out()
    allowed = {w for w, c in zip(names, df) if c >= MIN_DOCS and w in vocab_ok and w not in STOP_EXTRA}
    out: Dict[int, List[str]] = {}
    for i in range(S.K):
        rows = np.flatnonzero(tr & D.flags[:, i])
        gs = gid[rows, i]
        ugs = sorted(set(gs[gs >= 0]))
        if not ugs:
            continue
        vec = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-z]{3,}\b", vocabulary=sorted(allowed))
        docs = [" ".join(texts[r] for r in rows[gs == g]) for g in ugs]
        C = vec.fit_transform(docs)
        W = TfidfTransformer(sublinear_tf=True).fit_transform(C)
        feat = vec.get_feature_names_out()
        for k, g in enumerate(ugs):
            row = W[k].toarray().ravel()
            top = np.argsort(-row)[:n_words]
            out[int(g)] = [feat[j] for j in top if row[j] > 0]
    return out


# ------------------------------------------------------------------------------------------------ saving, loading, the step
def save_groupers(groupers, thr: float) -> None:
    np.savez(gdir() / "groupers.npz", threshold=thr, **{f"c{i}": g.centroids for i, g in enumerate(groupers)}, **{f"s{i}": g.sizes for i, g in enumerate(groupers)})


def load_groupers(thr: float):
    z = np.load(gdir() / "groupers.npz")
    out = []
    for i in range(S.K):
        g = algos.build("grouper", "agglomerative", {"distance_threshold": thr, "linkage": "average", "metric": "cosine"}, S.SEED)
        g.centroids, g.sizes = z[f"c{i}"], z[f"s{i}"]
        out.append(g)
    return out


def fix_check(D: Data, gid: np.ndarray) -> pd.DataFrame:
    """v4: for the validation tickets (block W32-W36, known fix, with a vector) does the incident group of the ticket (its nearest centroid, its own text) predict the actual fix better than the issue
    alone? Group and issue fix counts come from the training tickets only. hit@1 / hit@3 of the group's most common fixes against the issue's. A ticket with no group or a group with no known fix is
    predicted by the issue's fixes in both columns."""
    classes = D.keep + [T.MERGED_FIX]
    tr = D.target & D.has_vec & (D.bwk >= S.TRAIN_WEEKS[0]) & (D.bwk <= S.TRAIN_WEEKS[1])
    va = D.target & D.has_vec & (D.bwk >= S.VAL_WEEKS[0]) & (D.bwk <= S.VAL_WEEKS[1]) & (D.prim >= 0)
    n_all = int((D.target & (D.bwk >= S.VAL_WEEKS[0]) & (D.bwk <= S.VAL_WEEKS[1])).sum())
    rows = []
    gc: Dict[Tuple[int, int], np.ndarray] = {}
    ic = [np.zeros(len(classes)) for _ in range(S.K)]
    for i in range(S.K):
        for r in np.flatnonzero(tr & D.flags[:, i]):
            f = D.fix[r]
            if f is not None:
                ic[i][classes.index(f)] += 1
                g = gid[r, i]
                if g >= 0:
                    gc.setdefault((i, g), np.zeros(len(classes)))[classes.index(f)] += 1
    for lab, issues in [("TOTAL", list(range(S.K)))] + [(S.ISSUES[i], [i]) for i in range(S.K)]:
        n = h1g = h3g = h1i = h3i = ng = 0
        for r in np.flatnonzero(va & (D.fix != None)):                 # noqa: E711  (object array of None)
            i = int(D.prim[r])
            if i not in issues:
                continue
            f = D.fix[r]
            g = gid[r, i]
            cg = gc.get((i, g)) if g >= 0 else None
            n += 1
            ng += cg is not None
            oi = np.argsort(-ic[i], kind="stable")[:3]
            og = np.argsort(-cg, kind="stable")[:3] if cg is not None and cg.sum() > 0 else oi
            h1i += classes[oi[0]] == f
            h3i += f in [classes[o] for o in oi]
            h1g += classes[og[0]] == f
            h3g += f in [classes[o] for o in og]
        rows.append({"issue": lab, "validation_tickets_with_known_fix_and_vector": n, "with_a_group_that_has_a_known_fix": ng, "group_hit_at_1": h1g, "issue_hit_at_1": h1i, "group_hit_at_3": h3g, "issue_hit_at_3": h3i,
                     "group_share_at_1": h1g / n if n else np.nan, "issue_share_at_1": h1i / n if n else np.nan, "group_share_at_3": h3g / n if n else np.nan, "issue_share_at_3": h3i / n if n else np.nan,
                     "validation_tickets_in_block": n_all if lab == "TOTAL" else np.nan})
    return pd.DataFrame(rows)


def step(log=S.log):
    t0 = time.time()
    D = Data()
    log(f"incident groups: {int((D.target & D.has_vec).sum()):,} tickets of the 8 issues with a vector; classes {D.keep}")
    sel = choose_threshold(D, log)
    sel.to_csv(S.report_dir() / "groups_threshold_choice_training_weeks.csv", index=False)
    thr = float(sel.sort_values(["share_hit_at_1", "share_hit_at_3"], ascending=False).iloc[0]["distance_threshold"])
    log(f"chosen distance threshold {thr}")
    groupers, gid, sim, meta = final_groups(D, thr)
    save_groupers(groupers, thr)
    np.save(gdir() / "gid.npy", gid)
    t, texts = T.load(with_text=True)
    assert (t["tk"].to_numpy() == D.t["tk"].to_numpy()).all()
    words = group_words(D, texts, gid, meta)
    del texts
    meta["words"] = [" ".join(words.get(int(g), [])) if n >= 5 else "" for g, n in zip(meta["group"], meta["training_tickets"])]       # no label for a group of fewer than 5 tickets (nothing distinctive, and no chance of a stray name)
    # top fix of each group on the training tickets
    classes = D.keep + [T.MERGED_FIX]
    top, known = [], []
    for g, i in zip(meta["group"], meta["issue"]):
        r = np.flatnonzero((gid[:, i] == g) & D.target & D.flags[:, i] & (D.bwk >= S.TRAIN_WEEKS[0]) & (D.bwk <= S.TRAIN_WEEKS[1]))
        fx = [D.fix[x] for x in r if D.fix[x] is not None]
        known.append(len(fx))
        top.append(pd.Series(fx).value_counts().index[0] if fx else "")
    meta["known_fix_tickets"] = known
    meta["top_fix"] = top
    meta["all_tickets_assigned"] = [int((gid[:, i] == g).sum()) for g, i in zip(meta["group"], meta["issue"])]
    meta["issue_name"] = [S.ISSUES[i] for i in meta["issue"]]
    meta.to_csv(S.report_dir() / "incident_groups.csv", index=False)
    per = meta.groupby("issue_name").agg(groups=("group", "size"), training_tickets=("training_tickets", "sum"), median_group_size=("training_tickets", "median"), largest_group=("training_tickets", "max"),
                                         singleton_groups=("training_tickets", lambda x: int((x == 1).sum()))).reset_index()
    per.to_csv(S.report_dir() / "incident_groups_per_issue.csv", index=False)
    fc = fix_check(D, gid)
    fc.to_csv(S.report_dir() / "fix_label_check_groups_vs_issue.csv", index=False)
    (gdir() / "chosen.json").write_text(json.dumps({"distance_threshold": thr, "seconds": time.time() - t0}))
    log(f"groups step done in {time.time() - t0:.0f} s; groups {len(meta)}")
    return sel, per, meta, fc
