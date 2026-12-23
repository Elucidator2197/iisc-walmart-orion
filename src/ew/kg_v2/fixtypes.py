"""Step 1 of kg_v2: a finer fix label from the CLOSE NOTES only.

Only the close-notes text of the tickets of the 8 issues is embedded (all-MiniLM-L6-v2, as kg_v1) and clustered into fix types. Clustering set = tickets opened in the training weeks W22-W31 and
resolved before the first validation Saturday (8 Aug 2026) with a close note (so no note from after the first alert day shapes a type). The number of types k in {20, 30, 50} is chosen on the
training weeks by 5-fold-by-week cross-validation (fit on eight weeks, the held-out tickets join their nearest centroid): the adjusted mutual information between the fix types and the 11 resolution classes
of step 19 (known classes only) is the score; readability (types with 5 dictionary words, the smallest types) is reported and breaks ties within 0.005. Every other ticket of the 8 issues with a close note
(any week) joins its nearest centroid (FAISS, exact). A fix type is an OUTCOME label: the prediction side never sees a close note of a ticket not yet resolved.
Types are labelled with their 5 most distinctive dictionary words (TF-IDF over the types, only lower-case dictionary words of 3+ letters found in at least 20 training notes, no first names, none for a type
of fewer than 5 training tickets). The note text is read in memory and never written anywhere; only counts and these words go to the reports.
"""

from __future__ import annotations

import json
import time
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.kg import groups as GR
from ew.kg import tickets as T1
from ew.kg_v2 import settings as S

FOLDS = GR.FOLDS
MIN_DOCS = 20
MIN_LABEL_TICKETS = 5
EXCLUDE_WORDS = {"eagle", "united", "mart", "uplock"}          # found by reading the first labels: place, brand or internal-system words that could hide a name
TIE = 0.005


def fdir():
    return S.sub("fixtypes")


def load_notes(D: GR.Data) -> Tuple[np.ndarray, List[str]]:
    """Rows (of the kg_v1 tickets table) of the tickets of the 8 issues resolved before 7 Sep 2026 with a close note, and the note texts (memory only)."""
    t = D.t
    cand = D.target & t["resolved"].notna().to_numpy() & (t["resolved"] < S.END_VAL).to_numpy()
    row_of = {tk: i for i, tk in enumerate(t["tk"].to_numpy()) if cand[i]}
    ts = paths.get_ticket_store()
    found: Dict[int, str] = {}
    for w in range(5, 37):
        d = pd.read_parquet(ts / f"2026-W{w:02d}.parquet", columns=["number", "close_notes"])
        d["tk"] = [pc_key(n, "tk") for n in d["number"]]
        d = d[d["tk"].isin(row_of)]
        txt = T1.clean(d["close_notes"]).fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
        for tk, x in zip(d["tk"], txt):
            if len(x) >= 3:
                found[row_of[tk]] = x
    rows = np.array(sorted(found), dtype=np.int64)
    return rows, [found[r] for r in rows]


def embed(texts: List[str], log=S.log) -> np.ndarray:
    emb = algos.build("embedder", "minilm", None, S.SEED).fit()
    out = np.zeros((len(texts), 384), dtype=np.float32)
    t0 = time.time()
    for a in range(0, len(texts), 2000):
        out[a:a + 2000] = emb.encode(texts[a:a + 2000])
        log(f"  {min(a + 2000, len(texts)):,} / {len(texts):,} close notes embedded ({time.time() - t0:.0f} s)")
    return out


def purity(types: np.ndarray, classes: np.ndarray) -> float:
    df = pd.DataFrame({"t": types, "c": classes})
    return float(df.groupby("t")["c"].agg(lambda x: x.value_counts().iloc[0]).sum() / len(df))


LINKAGES = ["average", "complete", "ward"]
READABLE_MIN_SIZE = 20          # a type is "sizeable" with this many training tickets
READABLE_SHARE = 0.8            # readable: at least this share of the types is sizeable ...
READABLE_MAX_TYPE = 0.25        # ... and no type holds more than this share of the tickets


def choose_k(V: np.ndarray, train: np.ndarray, wk: np.ndarray, cls: np.ndarray, log=S.log) -> pd.DataFrame:
    """5-fold-by-week: for each linkage and k, held-out AMI / NMI / purity of the fix types against the known resolution classes."""
    from sklearn.metrics import adjusted_mutual_info_score, normalized_mutual_info_score
    rows = []
    for lk, k in [(a, b) for a in LINKAGES for b in S.FIXTYPE_KS]:
        ami = nmi = pur = n = 0.0
        for fold, weeks in FOLDS.items():
            held = train & np.isin(wk, weeks)
            fit = train & ~np.isin(wk, weeks)
            g = algos.build("grouper", "agglomerative_k", {"n_clusters": k, "linkage": lk}, S.SEED).fit(V[fit])
            a, _ = g.assign(V[held])
            known = np.array([c is not None for c in cls[held]])
            if known.sum() < 10:
                continue
            c_ = cls[held][known]
            m = int(known.sum())
            ami += adjusted_mutual_info_score(c_, a[known]) * m
            nmi += normalized_mutual_info_score(c_, a[known]) * m
            pur += purity(a[known], c_) * m
            n += m
        rows.append({"linkage": lk, "types": k, "held_out_tickets_with_a_known_class": int(n), "adjusted_mutual_information": ami / n, "normalized_mutual_information": nmi / n, "purity": pur / n})
        log(f"  {lk}, k={k}: held-out AMI {ami / n:.4f}, NMI {nmi / n:.4f}, purity {pur / n:.4f}")
    return pd.DataFrame(rows)


def type_words(texts_train: List[str], labels: np.ndarray, n_words: int = 5) -> Dict[int, List[str]]:
    from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
    ok = GR.dictionary()
    cv = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-z]{3,}\b", binary=True, stop_words="english")
    X = cv.fit_transform(texts_train)
    df = np.asarray(X.sum(0)).ravel()
    allowed = sorted({w for w, c in zip(cv.get_feature_names_out(), df) if c >= MIN_DOCS and w in ok and w not in GR.STOP_EXTRA and w not in EXCLUDE_WORDS})
    vec = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-z]{3,}\b", vocabulary=allowed)
    ts = sorted(set(labels.tolist()))
    docs = [" ".join(texts_train[i] for i in np.flatnonzero(labels == g)) for g in ts]
    W = TfidfTransformer(sublinear_tf=True).fit_transform(vec.fit_transform(docs))
    feat = vec.get_feature_names_out()
    out: Dict[int, List[str]] = {}
    for k, g in enumerate(ts):
        row = W[k].toarray().ravel()
        top = np.argsort(-row)[:n_words]
        out[int(g)] = [feat[j] for j in top if row[j] > 0] if (labels == g).sum() >= MIN_LABEL_TICKETS else []
    return out


def run(log=S.log) -> Dict[str, pd.DataFrame]:
    t0 = time.time()
    S.check_disk("fix types")
    D = GR.Data()
    t = D.t
    rows, texts = load_notes(D)
    log(f"close notes: {len(rows):,} of the {int((D.target & t['resolved'].notna().to_numpy() & (t['resolved'] < S.END_VAL).to_numpy()).sum()):,} tickets of the 8 issues resolved before 7 Sep have a note; "
        f"embedding them (about {len(rows) / 400 / 60 + 0.5:.0f} min, {len(rows) * 384 * 4 / 1e6:.0f} MB); free disk {S.free_gb():.1f} GB")
    V = embed(texts, log)
    np.save(fdir() / "notes_vectors.npy", V)
    pd.DataFrame({"row": rows, "tk": t["tk"].to_numpy()[rows]}).to_parquet(fdir() / "notes_index.parquet", index=False)
    wk = D.wk[rows]
    res = t["resolved"].to_numpy()[rows]
    train = (wk >= S.TRAIN_WEEKS[0]) & (wk <= S.TRAIN_WEEKS[1]) & (res < np.datetime64(S.FIRST_ALERT))
    cls = D.fix[rows]                                                          # step 19's 11 classes (None where unknown)
    log(f"clustering set: {int(train.sum()):,} tickets opened W22-W31, resolved before {S.FIRST_ALERT.date()}, with a close note; {int(np.array([c is not None for c in cls[train]]).sum()):,} of them have a known class")
    # ---- choice of k
    ch = choose_k(V, train, wk, cls, log)
    # readability of each (linkage, k) fitted on all training tickets
    texts_tr = [texts[i] for i in np.flatnonzero(train)]
    fits = {}
    for lk, k_ in zip(ch["linkage"], ch["types"]):
        g_ = algos.build("grouper", "agglomerative_k", {"n_clusters": int(k_), "linkage": lk}, S.SEED).fit(V[train])
        fits[(lk, int(k_))] = (g_, type_words(texts_tr, g_.labels_))
    ch["training_tickets"] = int(train.sum())
    ch["types_with_5_dictionary_words"] = [sum(len(v) == 5 for v in fits[(a, int(b))][1].values()) for a, b in zip(ch["linkage"], ch["types"])]
    ch["sizeable_types_20_or_more_training_tickets"] = [int((fits[(a, int(b))][0].sizes >= READABLE_MIN_SIZE).sum()) for a, b in zip(ch["linkage"], ch["types"])]
    ch["largest_type_share"] = [float(fits[(a, int(b))][0].sizes.max() / fits[(a, int(b))][0].sizes.sum()) for a, b in zip(ch["linkage"], ch["types"])]
    ch["median_type_size"] = [float(np.median(fits[(a, int(b))][0].sizes)) for a, b in zip(ch["linkage"], ch["types"])]
    ch["readable"] = (ch["sizeable_types_20_or_more_training_tickets"] >= READABLE_SHARE * ch["types"]) & (ch["largest_type_share"] <= READABLE_MAX_TYPE)
    ok = ch[ch["readable"]]
    if ok.empty:
        ok = ch
        log("no (linkage, k) is readable by the rule; the best AMI is used")
    best = float(ok["adjusted_mutual_information"].max())
    pick = ok[ok["adjusted_mutual_information"] >= best - TIE].sort_values(["types", "linkage"]).iloc[0]
    k, lk = int(pick["types"]), pick["linkage"]
    ch["chosen"] = (ch["types"] == k) & (ch["linkage"] == lk)
    ch.to_csv(S.report_dir() / "fixtypes_choice_training_weeks.csv", index=False)
    log(f"chosen: {k} fix types, {lk} linkage (best held-out AMI among the readable choices {best:.4f}; rule: the fewest types within {TIE} of the best)")
    g, words = fits[(lk, k)]
    # ---- sort types by size, final names
    order = np.argsort(-g.sizes, kind="stable")
    new_id = np.empty(len(order), dtype=int)
    new_id[order] = np.arange(len(order))
    cent = g.centroids[order]
    words = {int(new_id[o]): w for o, w in words.items()}
    # ---- assign every ticket with a note (FAISS, exact)
    store = algos.build("vector_store", "faiss_flat", None, S.SEED).fit(cent.astype(np.float32), np.arange(len(cent), dtype=np.int64), {"day": np.zeros(len(cent))})
    ids, sims = store.search(V, 1)
    ft, cos = ids[:, 0].astype(int), sims[:, 0].astype(float)
    a = pd.DataFrame({"row": rows, "tk": t["tk"].to_numpy()[rows], "fixtype": ft, "cosine": cos})
    a.to_parquet(fdir() / "assignments.parquet", index=False)
    np.save(fdir() / "centroids.npy", cent)
    # ---- the words must be read once: they are listed in the log for the screening below
    names = [f"FT{j + 1:02d}" for j in range(k)]
    lab = pd.DataFrame({"fixtype": np.arange(k), "name": names, "words": [" ".join(words.get(j, [])) for j in range(k)]})
    # composition against step 19's classes, sizes
    cl = pd.DataFrame({"fixtype": ft, "cls": cls, "train": train})
    comp = []
    for j in range(k):
        x = cl[cl["fixtype"] == j]
        kn = x["cls"].dropna()
        vc = kn.value_counts()
        comp.append({"training_tickets": int(x["train"].sum()), "all_tickets_with_a_note": len(x), "known_class_share": len(kn) / len(x) if len(x) else np.nan,
                     "top_class": vc.index[0] if len(vc) else "", "top_class_share_of_known": float(vc.iloc[0] / len(kn)) if len(kn) else np.nan,
                     "second_class": vc.index[1] if len(vc) > 1 else "", "second_class_share_of_known": float(vc.iloc[1] / len(kn)) if len(vc) > 1 else np.nan, "median_cosine_to_centre": float(cos[ft == j].mean()) if (ft == j).any() else np.nan})
    lab = pd.concat([lab, pd.DataFrame(comp)], axis=1)
    lab.to_csv(S.report_dir() / "fixtypes_labels.csv", index=False)
    log("labels (dictionary words) for the screening: " + " | ".join(f"{n}: {w}" for n, w in zip(lab["name"], lab["words"])))
    # ---- per issue
    flags = D.flags[rows]
    per, unk = [], []
    for i in range(S.K):
        m = flags[:, i]
        vc = pd.Series(ft[m]).value_counts()
        for j, c in vc.items():
            per.append({"issue": S.ISSUES[i], "fixtype": int(j), "name": names[int(j)], "words": lab["words"].iat[int(j)], "tickets": int(c), "share_of_the_issue": float(c / m.sum()), "issue_tickets_with_a_note": int(m.sum())})
    pd.DataFrame(per).sort_values(["issue", "tickets"], ascending=[True, False]).to_csv(S.report_dir() / "fixtypes_per_issue.csv", index=False)
    # ---- Unresolved / other of step 19
    allt = D.target & t["resolved"].notna().to_numpy() & (t["resolved"] < S.END_VAL).to_numpy()
    unresolved = (t["resolution"].to_numpy(dtype=object) == T1.UNKNOWN_FIX) & allt
    has_note = np.zeros(len(t), dtype=bool)
    has_note[rows] = True
    cos_full = np.full(len(t), np.nan)
    cos_full[rows] = cos
    for lab_, m0 in [("TOTAL", np.ones(len(t), bool))] + [(S.ISSUES[i], D.flags[:, i]) for i in range(S.K)]:
        u = unresolved & m0
        kn = allt & ~unresolved & m0
        unk.append({"issue": lab_, "tickets_of_the_issue": int((allt & m0).sum()), "step19_unresolved_or_other": int(u.sum()), "of_those_with_a_close_note": int((u & has_note).sum()),
                    "of_those_assigned_a_fix_type": int((u & has_note).sum()), "share_assigned": float((u & has_note).sum() / max(u.sum(), 1)),
                    "assigned_with_cosine_0.5_or_more": int((u & has_note & (cos_full >= 0.5)).sum()), "median_cosine_unresolved": float(np.nanmedian(cos_full[u])) if (u & has_note).any() else np.nan,
                    "known_class_tickets_with_a_type": int((kn & has_note).sum()), "median_cosine_known": float(np.nanmedian(cos_full[kn])) if (kn & has_note).any() else np.nan,
                    "tickets_with_no_close_note_no_type": int((allt & m0 & ~has_note).sum())})
    pd.DataFrame(unk).to_csv(S.report_dir() / "fixtypes_unresolved_or_other.csv", index=False)
    # in which types do the 'Unresolved / other' tickets fall
    uf = pd.Series(ft[unresolved[rows]]).value_counts()
    pd.DataFrame({"name": [names[int(j)] for j in uf.index], "words": [lab["words"].iat[int(j)] for j in uf.index], "unresolved_or_other_tickets": uf.values, "share_of_them": uf.values / uf.sum()}).to_csv(
        S.report_dir() / "fixtypes_unresolved_or_other_by_type.csv", index=False)
    json.dump({"k": k, "linkage": lk, "training_tickets": int(train.sum()), "tickets_with_notes": int(len(rows)), "seconds": time.time() - t0}, open(fdir() / "chosen.json", "w"))
    log(f"fix types done in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return {"choice": ch, "labels": lab}
