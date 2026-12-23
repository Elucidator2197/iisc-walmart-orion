"""S5 - Vector DB of ServiceNow tickets: similar-incident retrieval and grouping of near-duplicate tickets.

  * Every ticket is embedded (all-MiniLM-L6-v2, cached locally) from its title + start of the description and stored
    in a local Qdrant collection with metadata: opened / fixed time, category, assignment group, device, root cause.
    `similar()` is the product lookup (only tickets fixed before the query, optional category filter).
  * Retrieval evaluation: queries = locked-week tickets with a known root cause; candidates = tickets fixed before
    the query was opened. Relevant = same root cause. The bulk run uses exact cosine search as matrix products;
    a sample of queries is replayed through Qdrant to show the results are identical.
  * Grouping: leader clustering in time order - a ticket joins the most similar group leader opened in the last
    3 days if cosine >= threshold, else starts a group. Threshold chosen on the selection weeks only. Ground truth:
    ServiceNow `parent_incident` and `problem_id` (pairs within 3 days); purity proxy: same root cause.
Run: HF_HUB_OFFLINE=1 python3 -m orion_ew.ticketside.vectordb
"""

import glob
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("ticketside.vectordb")["RESULTS"]
EMB, META, QDIR = _paths("ticketside.vectordb")["EMB"], _paths("ticketside.vectordb")["META"], _paths("ticketside.vectordb")["QDIR"]
LINKS = _paths("ticketside.vectordb")["LINKS"]
COLLECTION, MODEL = _cfg("ticketside", "vectordb")["COLLECTION"], _cfg("ticketside", "vectordb")["MODEL"]
UNKNOWN = _cfg("ticketside", "vectordb")["UNKNOWN"]
KS, TOP, N_QUERIES, N_BOOT = _cfg("ticketside", "vectordb")["KS"], _cfg("ticketside", "vectordb")["TOP"], _cfg("ticketside", "vectordb")["N_QUERIES"], _cfg("ticketside", "vectordb")["N_BOOT"]
SELECTION_WEEKS, TEST_WEEK = _cfg("ticketside", "vectordb")["SELECTION_WEEKS"], _cfg("ticketside", "vectordb")["TEST_WEEK"]
WINDOW_DAYS, THRESHOLDS = _cfg("ticketside", "vectordb")["WINDOW_DAYS"], _cfg("ticketside", "vectordb")["THRESHOLDS"]
DESC_CHARS = _cfg("ticketside", "vectordb")["DESC_CHARS"]


# ------------------------------------------------------------------ data
def ticket_links():
    """number -> parent_incident, problem_id from the raw SNOW pulls (ingest does not keep them). Cached; the cache
    is rebuilt when a raw SNOW file is newer than it (e.g. after a new weekly pull)."""
    from orion_ew.data import store as ST
    paths = [str(p) for p in ST.snow_files()]
    if LINKS.exists() and all(os.path.getmtime(p) <= LINKS.stat().st_mtime for p in paths):
        return pd.read_parquet(LINKS)
    rows = []
    for p in paths:
        with ST.open_text(p) as f:
            for line in f:
                d = json.loads(line)
                rows.append((d.get("number"), d.get("parent_incident") or "", d.get("problem_id") or ""))
    df = pd.DataFrame(rows, columns=["number", "parent_incident", "problem_id"]).drop_duplicates("number", keep="last")
    df.to_parquet(LINKS, index=False)
    return df


def ticket_text(df):
    return (df["short_description"].fillna("") + ". " + df["description"].fillna("").str[:DESC_CHARS]).str.strip()


def embed(texts, log=print):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(MODEL, device="cpu")
    log(f"  embedding {len(texts):,} tickets with {MODEL.split('/')[-1]}")
    return m.encode(list(texts), batch_size=256, normalize_embeddings=True, show_progress_bar=False).astype("float16")


def build(log=print, refresh=False):
    """Embeddings + metadata (cached) and the Qdrant collection."""
    if refresh or not (EMB.exists() and META.exists()):
        inc = pd.read_parquet(C.INCIDENTS, columns=["number", "opened_at", "resolved_at", "closed_at", "category",
                                                    "assignment_group", "host", "resolution", "short_description",
                                                    "description"]).drop_duplicates("number").reset_index(drop=True)
        meta = inc[["number", "opened_at", "category", "assignment_group", "host", "resolution"]].copy()
        meta["fixed_at"] = inc["resolved_at"].fillna(inc["closed_at"])
        meta = meta.merge(ticket_links(), on="number", how="left").fillna({"parent_incident": "", "problem_id": ""})
        iso = meta["opened_at"].dt.isocalendar()
        meta["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
        np.save(EMB, embed(ticket_text(inc), log))
        meta.to_parquet(META, index=False)
    emb, meta = load_index()
    emb = emb.astype("float32")
    index(emb, meta, log)
    return emb, meta


def load_index(mmap=False):
    """Embeddings + metadata; row i of one is ticket i of the other, so a length mismatch is fatal."""
    emb = np.load(EMB, mmap_mode="r" if mmap else None)
    meta = pd.read_parquet(META)
    if len(emb) != len(meta):
        raise RuntimeError(f"{EMB.name} has {len(emb):,} rows but {META.name} has {len(meta):,}: the vector index is "
                           "inconsistent; restore both files or rebuild with vectordb.build(refresh=True)")
    return emb, meta


def save_index(emb=None, meta=None):
    """Write embeddings and / or metadata through temp files + rename, after checking the lengths still match.
    Metadata is replaced first: a crash between the two renames leaves a mismatch that load_index() refuses."""
    n_emb = len(emb) if emb is not None else len(np.load(EMB, mmap_mode="r"))
    n_meta = len(meta) if meta is not None else pq_rows(META)
    if n_emb != n_meta:
        raise RuntimeError(f"refusing to save the vector index: {n_emb:,} embeddings vs {n_meta:,} metadata rows")
    tmp_e, tmp_m = EMB.with_name(EMB.stem + ".tmp.npy"), META.with_name(META.stem + ".tmp.parquet")
    if emb is not None:
        np.save(tmp_e, emb)
    if meta is not None:
        meta.to_parquet(tmp_m, index=False)
        os.replace(tmp_m, META)
    if emb is not None:
        os.replace(tmp_e, EMB)


def pq_rows(path):
    import pyarrow.parquet as pq
    return pq.ParquetFile(path).metadata.num_rows


def _ts(s):
    return (pd.to_datetime(s).astype("int64") // 10**9).astype("float64").where(pd.notna(s), np.inf)


def _meta_rows(inc):
    meta = inc[["number", "opened_at", "category", "assignment_group", "host", "resolution"]].copy()
    meta["fixed_at"] = inc["resolved_at"].fillna(inc["closed_at"])
    meta = meta.merge(ticket_links(), on="number", how="left").fillna({"parent_incident": "", "problem_id": ""})
    iso = meta["opened_at"].dt.isocalendar()
    meta["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    return meta


def refresh_links(log=print):
    """Fill parent_incident / problem_id from the current SNOW pulls for tickets after the locked week. W35-W37 keep
    the links they were evaluated with (S5, F8), so those results do not move."""
    meta = pd.read_parquet(META)
    links = ticket_links().set_index("number")
    late = (meta["week"] > TEST_WEEK).to_numpy()
    for col in ("parent_incident", "problem_id"):
        new = meta.loc[late, "number"].map(links[col]).fillna("").astype(str).to_numpy()
        meta.loc[late, col] = new
    save_index(meta=meta)
    m = meta[late]
    log(f"  links refreshed for {int(late.sum()):,} tickets after {TEST_WEEK}: {int((m['parent_incident'] != '').sum()):,} "
        f"with a parent incident, {int((m['problem_id'] != '').sum()):,} with a problem")


def upsert_new(log=print, batch=50_000):
    """Daily step: embed tickets not yet in the index and append them (embeddings, metadata, Qdrant points with
    new ids). Nothing is deleted or rebuilt. Fixed / resolved times of already-indexed tickets are refreshed in the
    metadata and in the Qdrant payload. Crash-safe: embeddings + metadata are saved first, then Qdrant is synced
    from them (points with ids >= the current count are uploaded), so an interrupted run resumes."""
    from qdrant_client import QdrantClient
    if not (EMB.exists() and META.exists()):
        return build(log)
    _, meta = load_index(mmap=True)
    inc = pd.read_parquet(C.INCIDENTS, columns=["number", "opened_at", "resolved_at", "closed_at", "category",
                                                "assignment_group", "host", "resolution", "short_description",
                                                "description"]).drop_duplicates("number").reset_index(drop=True)
    new = inc[~inc["number"].isin(set(meta["number"]))].reset_index(drop=True)
    # 1. refresh fixed time / root cause of indexed tickets that were open at the last run
    cur = inc.set_index("number")
    upd = (meta["fixed_at"].isna() & meta["number"].isin(cur.index)).to_numpy()
    changed = np.zeros(len(meta), bool)
    if upd.any():
        fresh = cur.loc[meta.loc[upd, "number"]]
        fixed = fresh["resolved_at"].fillna(fresh["closed_at"])
        changed[np.flatnonzero(upd)[fixed.notna().to_numpy()]] = True
        meta.loc[upd, "fixed_at"] = fixed.to_numpy()
        meta.loc[upd, "resolution"] = fresh["resolution"].to_numpy()
    # 2. embed new tickets, save embeddings + metadata
    if len(new):
        log(f"  embedding {len(new):,} new tickets (index has {len(meta):,})")
        e = np.vstack([embed(ticket_text(new.iloc[a:a + batch]), log) for a in range(0, len(new), batch)])
        meta = pd.concat([meta, _meta_rows(new)], ignore_index=True)
        save_index(np.vstack([np.load(EMB), e]).astype("float16"), meta)
    else:
        save_index(meta=meta)
    refresh_links(log)
    _, meta = load_index(mmap=True)
    # 3. sync Qdrant from the saved files
    client = QdrantClient(path=str(QDIR))
    n0 = client.count(COLLECTION).count
    if n0 > len(meta):
        client.close()
        raise RuntimeError(f"Qdrant has {n0:,} points but the metadata only {len(meta):,}; not touching the index")
    for i in np.flatnonzero(changed[:n0]):
        client.set_payload(COLLECTION, payload={"fixed_ts": float(_ts(meta["fixed_at"].iloc[[i]]).iat[0]),
                                                "root_cause": meta["resolution"].iat[i] or ""}, points=[int(i)])
    if changed.any():
        log(f"  refreshed fixed time of {int(changed.sum()):,} indexed tickets")
    if n0 < len(meta):
        emb = np.load(EMB, mmap_mode="r")
        for a in range(n0, len(meta), batch):
            m = meta.iloc[a:a + batch]
            opened, fixed = _ts(m["opened_at"]), _ts(m["fixed_at"])
            payload = [{"number": n, "opened_ts": float(o), "fixed_ts": float(f) if np.isfinite(f) else 4e9,
                        "category": c or "", "assignment_group": g or "", "host": h or "", "root_cause": r or ""}
                       for n, o, f, c, g, h, r in zip(m["number"], opened, fixed, m["category"].fillna(""),
                                                      m["assignment_group"].fillna(""), m["host"].fillna(""),
                                                      m["resolution"].fillna(""))]
            client.upload_collection(COLLECTION, vectors=np.asarray(emb[a:a + len(m)], dtype="float32"),
                                     payload=payload, ids=list(range(a, a + len(m))), batch_size=2048)
            log(f"    {a + len(m):,} points")
    log(f"  vector index: {client.count(COLLECTION).count:,} points, metadata {len(meta):,}")
    client.close()


def index(emb, meta, log=print):
    from qdrant_client import QdrantClient, models
    client = QdrantClient(path=str(QDIR))
    if client.collection_exists(COLLECTION) and client.count(COLLECTION).count == len(meta):
        log(f"  Qdrant collection '{COLLECTION}' up to date ({len(meta):,} points)")
        client.close()
        return
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(COLLECTION, vectors_config=models.VectorParams(size=emb.shape[1],
                                                                            distance=models.Distance.COSINE))
    opened, fixed = _ts(meta["opened_at"]), _ts(meta["fixed_at"])
    payload = [{"number": n, "opened_ts": float(o), "fixed_ts": float(f) if np.isfinite(f) else 4e9,
                "category": c or "", "assignment_group": g or "", "host": h or "", "root_cause": r or ""}
               for n, o, f, c, g, h, r in zip(meta["number"], opened, fixed, meta["category"].fillna(""),
                                              meta["assignment_group"].fillna(""), meta["host"].fillna(""),
                                              meta["resolution"].fillna(""))]
    client.upload_collection(COLLECTION, vectors=emb, payload=payload, ids=list(range(len(meta))), batch_size=2048)
    log(f"  Qdrant collection '{COLLECTION}': {client.count(COLLECTION).count:,} points -> {QDIR.relative_to(C.ROOT)}")
    client.close()


def similar(vector, before_ts, k=TOP, category=None, known_cause=False, client=None):
    """Product lookup: k most similar tickets fixed before `before_ts` (epoch s), optionally in the same category."""
    from qdrant_client import QdrantClient, models
    own = client is None
    client = client or QdrantClient(path=str(QDIR))
    must = [models.FieldCondition(key="fixed_ts", range=models.Range(lt=float(before_ts)))]
    if category:
        must.append(models.FieldCondition(key="category", match=models.MatchValue(value=category)))
    must_not = [models.FieldCondition(key="root_cause", match=models.MatchAny(any=[UNKNOWN, ""]))] if known_cause else []
    hits = client.query_points(COLLECTION, query=np.asarray(vector, dtype="float32"), limit=k,
                               query_filter=models.Filter(must=must, must_not=must_not)).points
    if own:
        client.close()
    return [(h.id, h.score, h.payload) for h in hits]


# ------------------------------------------------------------------ retrieval
def topk(sim, eligible):
    s = np.where(eligible, sim, -np.inf)
    idx = np.argpartition(-s, TOP, axis=1)[:, :TOP]
    order = np.argsort(-np.take_along_axis(s, idx, axis=1), axis=1, kind="stable")
    idx = np.take_along_axis(idx, order, axis=1)
    return idx, np.isfinite(np.take_along_axis(s, idx, axis=1))


def retrieval(emb, meta, week, log=print, n_boot=N_BOOT, check=False):
    from orion_ew.evaluation.retrieval_eval import per_query
    known = (meta["resolution"].fillna(UNKNOWN) != UNKNOWN).to_numpy()
    test_week = week
    test = (meta["week"] == test_week).to_numpy()
    q_all = np.flatnonzero(test & known)
    rng = np.random.default_rng(C.RANDOM_STATE)
    q = np.sort(rng.choice(q_all, min(N_QUERIES, len(q_all)), replace=False))
    mem = np.flatnonzero(known & meta["fixed_at"].notna().to_numpy() &
                         (meta["fixed_at"] < meta.loc[q, "opened_at"].max()).to_numpy())
    eligible = meta["fixed_at"].to_numpy()[mem][None, :] < meta["opened_at"].to_numpy()[q][:, None]
    ym, yq = meta["resolution"].to_numpy()[mem], meta["resolution"].to_numpy()[q]
    same_cat = meta["category"].fillna("").to_numpy()[mem][None, :] == meta["category"].fillna("").to_numpy()[q][:, None]
    text = ticket_text(pd.read_parquet(C.INCIDENTS, columns=["number", "short_description", "description"])
                       .drop_duplicates("number").set_index("number").loc[meta["number"]].reset_index())
    tfidf = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=200_000)
    tf_mem = tfidf.fit_transform(text.iloc[mem])
    tf_q = tfidf.transform(text.iloc[q])
    log(f"  retrieval: {len(q):,} {test_week} queries, {len(mem):,} candidate tickets with a known root cause")
    methods = {"Embeddings (Qdrant)": lambda a, b: emb[q[a:b]] @ emb[mem].T,
               "Embeddings, same-category filter": lambda a, b: np.where(same_cat[a:b], emb[q[a:b]] @ emb[mem].T,
                                                                         -np.inf),
               "TF-IDF cosine": lambda a, b: (tf_q[a:b] @ tf_mem.T).toarray(),
               "Random past ticket (baseline)": lambda a, b: rng.random((b - a, len(mem))),
               "Random, same category (baseline)": lambda a, b: np.where(same_cat[a:b], rng.random((b - a, len(mem))),
                                                                         -np.inf)}
    rows, per, idx_emb = [], {}, None
    for name, score in methods.items():
        rels = []
        for a in range(0, len(q), 500):
            b = min(a + 500, len(q))
            idx, ok = topk(score(a, b), eligible[a:b])
            rels.append((ym[idx] == yq[a:b, None]) & ok)
            if name == "Embeddings (Qdrant)":
                idx_emb = idx if idx_emb is None else np.vstack([idx_emb, idx])
        rel = np.vstack(rels)
        pq = per_query(rel)
        per[name] = pq
        row = {"method": name}
        for k, v in pq.items():
            bs = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(n_boot)]
            row[k], row[f"{k}_ci_low"], row[f"{k}_ci_high"] = v.mean(), *np.percentile(bs, [2.5, 97.5])
        rows.append(row)
        log(f"    {name:<36} hit@3 {row['hit@3']:.3f} P@3 {row['precision@3']:.3f} MRR {row['mrr']:.3f}")
    chance = float(np.nanmean([(ym[e] == y).mean() for e, y in zip(eligible[:500], yq[:500])]))
    check = qdrant_check(emb, meta, q, mem, idx_emb) if check else None
    paired = {}
    for k in ("mrr", "precision@3", "hit@3"):
        dlt = per["Embeddings (Qdrant)"][k] - per["TF-IDF cosine"][k]
        bs = [dlt[rng.integers(0, len(dlt), len(dlt))].mean() for _ in range(n_boot)]
        paired[k] = (float(dlt.mean()), *np.percentile(bs, [2.5, 97.5]).tolist())
    return pd.DataFrame(rows), per, {"queries": len(q), "query_pool": len(q_all), "candidates": len(mem),
                                     "chance_precision": chance, "test_week": test_week, "qdrant_check": check,
                                     "paired": paired}


def qdrant_check(emb, meta, q, mem, idx_emb, n=30):
    """Replay n queries through Qdrant with the same filters. identical_top5 = same ticket numbers in the same order;
    same_scores = same top-5 similarity values (to 1e-4), i.e. differences are only the order of tied duplicates."""
    from qdrant_client import QdrantClient
    client = QdrantClient(path=str(QDIR))
    same = same_scores = 0
    for i in range(n):
        hits = similar(emb[q[i]], _ts(meta["opened_at"].iloc[[q[i]]]).iat[0], known_cause=True, client=client)
        same += [h[2]["number"] for h in hits] == meta["number"].to_numpy()[mem][idx_emb[i]].tolist()
        ours = np.sort(emb[mem][idx_emb[i]] @ emb[q[i]])[::-1]
        same_scores += bool(np.allclose(sorted((h[1] for h in hits), reverse=True), ours, atol=1e-4))
    client.close()
    return {"queries": n, "identical_top5": same, "same_scores": same_scores}


# ------------------------------------------------------------------ grouping
def leader_groups(emb, opened, threshold, window_days=WINDOW_DAYS, batch=256):
    """Group ids for tickets in time order: join the best leader opened within the window if cosine >= threshold."""
    order = np.argsort(opened, kind="stable")
    gid = np.full(len(order), -1)
    leaders, leader_t = [], []
    win = np.timedelta64(window_days, "D")
    for a in range(0, len(order), batch):
        chunk = order[a:a + batch]
        if leaders:
            lt = np.array(leader_t)
            live = np.flatnonzero(lt >= opened[chunk[0]] - win)
            if len(live):
                sims = emb[chunk] @ emb[np.array(leaders)[live]].T
                sims[(lt[live][None, :] < opened[chunk][:, None] - win)] = -1
                best = sims.argmax(1)
                hit = sims[np.arange(len(chunk)), best] >= threshold
                gid[chunk[hit]] = gid[np.array(leaders)[live][best[hit]]]
        new = []   # a chunk spans minutes, so leaders started inside it are always within the window
        for i in chunk[gid[chunk] < 0]:
            if new:
                s = emb[new] @ emb[i]
                j = int(s.argmax())
                if s[j] >= threshold:
                    gid[i] = gid[new[j]]
                    continue
            gid[i] = i
            new.append(i)
        leaders += new
        leader_t += [opened[i] for i in new]
    return gid


def truth_pairs(meta, idx, window_days=WINDOW_DAYS):
    """Linked ticket pairs (positions within idx): in each parent / problem group, each ticket paired with the
    previous one in time if opened within the window (linear in group size; a problem can link hundreds)."""
    m = meta.iloc[idx].reset_index(drop=True)
    pos = {n: i for i, n in enumerate(m["number"])}
    t = m["opened_at"].to_numpy()
    win = np.timedelta64(window_days, "D")
    pairs = set()
    for key in ("parent_incident", "problem_id"):
        groups = defaultdict(set)
        for i, v in enumerate(m[key]):
            if v:
                groups[v].add(i)
                if key == "parent_incident" and v in pos:
                    groups[v].add(pos[v])
        for g in groups.values():   # consecutive pairs in time: linear in group size
            g = sorted(g, key=lambda i: t[i])
            pairs.update((a, b) for a, b in zip(g, g[1:]) if t[b] - t[a] <= win)
    return pairs


def score_groups(gid, pairs, cause):
    found = sum(gid[a] == gid[b] for a, b in pairs)
    sizes = pd.Series(gid).value_counts()
    grouped = sizes[sizes > 1]
    d = pd.DataFrame({"g": gid, "c": cause})
    d = d[d["g"].isin(grouped.index) & (d["c"] != UNKNOWN)]
    same = d.groupby(["g", "c"]).size().pipe(lambda n: n * (n - 1) / 2).sum()
    total = d.groupby("g").size().pipe(lambda n: n * (n - 1) / 2).sum()
    return {"tickets": len(gid), "groups_of_2plus": len(grouped), "share_grouped": float(grouped.sum() / len(gid)),
            "largest_group": int(sizes.max()), "truth_pairs": len(pairs),
            "truth_pair_recall": found / len(pairs) if pairs else np.nan,
            "cause_purity": same / total if total else np.nan,
            "chance_purity": float((pd.Series(cause[cause != UNKNOWN]).value_counts(normalize=True) ** 2).sum())}


def grouping(emb, meta, log=print):
    opened = meta["opened_at"].to_numpy()
    cause = meta["resolution"].fillna(UNKNOWN).to_numpy()
    weeks = sorted(w for w in meta["week"].unique() if w in SELECTION_WEEKS or w >= TEST_WEEK)
    rows, gids = [], {}
    for w in weeks:
        idx = np.flatnonzero((meta["week"] == w).to_numpy())
        pairs = truth_pairs(meta, idx)
        for t in THRESHOLDS:
            gid = leader_groups(emb[idx], opened[idx], t)
            r = score_groups(gid, pairs, cause[idx])
            rows.append({"week": w, "threshold": t, **r})
            gids[(w, t)] = (idx, gid)
            log(f"    grouping {w} t={t}: {r['share_grouped']:.1%} grouped, truth recall {r['truth_pair_recall']:.3f}, "
                f"cause purity {r['cause_purity']:.3f}")
    tab = pd.DataFrame(rows)
    sel = tab[tab["week"].isin(SELECTION_WEEKS)].groupby("threshold")[
        ["truth_pair_recall", "cause_purity"]].mean()
    sel["f1"] = 2 * sel["truth_pair_recall"] * sel["cause_purity"] / (sel["truth_pair_recall"] + sel["cause_purity"])
    best = float(sel["f1"].idxmax())
    return tab, sel.reset_index(), best, gids


def export_groups(meta, gids, best, n=50):
    """50 random multi-ticket W37 groups at the chosen threshold, for a hand check of group precision."""
    idx, gid = gids[(TEST_WEEK, best)]
    m = meta.iloc[idx].reset_index(drop=True).assign(group=gid)
    m = m[m.groupby("group")["group"].transform("size") > 1]
    pick = pd.Series(m["group"].unique()).sample(min(n, m["group"].nunique()), random_state=C.RANDOM_STATE)
    titles = pd.read_parquet(C.INCIDENTS, columns=["number", "short_description"]).drop_duplicates("number") \
        .set_index("number")["short_description"]
    out = m[m["group"].isin(pick)].assign(title=lambda d: d["number"].map(titles))
    out = out[["group", "number", "opened_at", "category", "assignment_group", "title"]].sort_values(["group", "opened_at"])
    out.assign(same_issue_as_group="").to_csv(C.OUTPUTS / "labelling" / "group_check_50.csv", index=False)
    return len(pick)


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    emb, meta = build(log)
    rets = {}
    for wk in (SELECTION_WEEKS[-1], TEST_WEEK):
        rets[wk] = retrieval(emb, meta, wk, log, n_boot, check=wk == TEST_WEEK)
    pd.concat([r[0].assign(week=w) for w, r in rets.items()]).to_csv(RESULTS / "vectordb_retrieval.csv", index=False)
    log("  grouping (leader clustering, 3-day window)")
    tab, sel, best, gids = grouping(emb, meta, log)
    tab.to_csv(RESULTS / "grouping.csv", index=False)
    (C.OUTPUTS / "labelling").mkdir(parents=True, exist_ok=True)
    n_check = export_groups(meta, gids, best)
    write_md(rets, tab, sel, best, n_check, len(meta))
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/grouping.md (+ vectordb_retrieval.csv, grouping.csv)")


def write_md(rets, tab, sel, best, n_check, n_points):
    ci = lambda r, k: f"{r[k]:.3f} ({r[k + '_ci_low']:.3f}-{r[k + '_ci_high']:.3f})"  # noqa: E731
    rep = tab[tab["threshold"] == best]
    qc = rets[TEST_WEEK][2]["qdrant_check"]
    sw = SELECTION_WEEKS[-1]
    p_sel = rets[sw][2]["paired"]
    adopt = p_sel["mrr"][1] > 0 and p_sel["precision@3"][1] > 0
    lines = [
        "# S5 - Vector DB: similar-incident retrieval and ticket grouping", "",
        f"*{n_points:,} ServiceNow tickets embedded with all-MiniLM-L6-v2 (title + first {DESC_CHARS} characters of "
        "the description) and stored in a local Qdrant collection with opened / fixed time, category, assignment "
        f"group, device and root cause (`artifacts/qdrant/`). Qdrant replay check on {qc['queries']} queries: "
        f"{qc['identical_top5']} return the same top-5 tickets in the same order as the matrix search used for the "
        f"bulk evaluation, and {qc['same_scores']} the same top-5 similarity values (the rest differ only in the "
        "order of tied duplicates).*", "",
        "## Retrieval of prior similar incidents", "",
        "Queries: random tickets of the week with a known root cause. Candidates: tickets with a known root cause "
        "**fixed before the query was opened**. Relevant = same root cause (close-note taxonomy). Recall@k = at least "
        "one relevant ticket in the top k; Precision@k = share of the top k that are relevant. 95% CIs: bootstrap "
        f"over queries. {sw} decides whether embeddings replace TF-IDF in the product (P6); {TEST_WEEK} is locked "
        "and only reported.", ""]
    for wk, (ret, _, info) in rets.items():
        show = pd.DataFrame([{"method": r["method"], "Recall@1": ci(r, "hit@1"), "Recall@3": ci(r, "hit@3"),
                              "Recall@5": ci(r, "hit@5"), "Precision@3": ci(r, "precision@3"),
                              "Precision@5": f"{r['precision@5']:.3f}", "MRR": ci(r, "mrr")}
                             for _, r in ret.iterrows()])
        pr = info["paired"]
        lines += [f"**{wk}** ({'selection' if wk == sw else 'locked, reporting only'}): {info['queries']:,} queries "
                  f"(of {info['query_pool']:,}), {info['candidates']:,} candidates, chance precision "
                  f"{info['chance_precision']:.3f}.", "", EV._md(show, index=False), "",
                  "Embeddings minus TF-IDF (paired, same queries): " + "; ".join(
                      f"{k} {v[0]:+.3f} ({v[1]:+.3f} to {v[2]:+.3f})" for k, v in pr.items()) + ".", ""]
    lines += [f"**Decision (on {sw}):** " + ("embeddings beat TF-IDF on both MRR and precision@3 (CIs above 0), so "
                                             "the product's ticket references switch to embeddings." if adopt else
                                             "embeddings do not beat TF-IDF on both MRR and precision@3, so the "
                                             "product keeps TF-IDF text similarity."), "",
        "## Grouping near-duplicate tickets", "",
        f"Leader clustering in time order with a {WINDOW_DAYS}-day window. Ground truth = pairs ServiceNow links "
        "(`parent_incident` child-parent or siblings, same `problem_id`) opened within 3 days; it covers only the "
        "few tickets engineers linked, so it measures recall. Cause purity = share of same-group ticket pairs (both "
        "with a known root cause) that share it, a precision proxy; chance purity = the same for two random tickets "
        "of the week.", "",
        "**Threshold selection (W35 and W36 only)**", "", EV._md(sel, index=False), "",
        f"Chosen threshold: **{best}** (best F1 of truth-pair recall and cause purity on the selection weeks).", "",
        "**All weeks at every threshold**", "", EV._md(tab, index=False), "",
        "**At the chosen threshold**", "", EV._md(rep, index=False), "",
        f"- {n_check} random multi-ticket W37 groups are exported to `outputs/labelling/group_check_50.csv` for a hand "
        "check of group precision (fill `same_issue_as_group`).", ""]
    (RESULTS / "grouping.md").write_text("\n".join(lines), encoding="utf-8")


# ------------------------------------------------------------------ F8 threshold curve
SWEEP = _cfg("ticketside", "vectordb")["SWEEP"]
CHOSEN = _cfg("ticketside", "vectordb")["CHOSEN"]   # chosen on W35 / W36 among THRESHOLDS (grouping.md); not changed here


def _purity_ci(gid, cause, n_boot, rng):
    d = pd.DataFrame({"g": gid, "c": cause})
    sizes = d["g"].map(d["g"].value_counts())
    d = d[(sizes > 1).to_numpy() & (d["c"] != UNKNOWN).to_numpy()]
    if d.empty:
        return np.nan, np.nan
    same = d.groupby(["g", "c"]).size().pipe(lambda n: n * (n - 1) / 2).groupby(level=0).sum()
    tot = d.groupby("g").size().pipe(lambda n: n * (n - 1) / 2)
    same = same.reindex(tot.index).to_numpy()
    tot = tot.to_numpy()
    keep = tot > 0
    same, tot = same[keep], tot[keep]
    vals = [same[i].sum() / tot[i].sum() for i in (rng.integers(0, len(tot), len(tot)) for _ in range(n_boot))]
    return tuple(np.percentile(vals, [2.5, 97.5]))


def threshold_curve(log=print, n_boot=1000):
    """F8: purity and SNOW-linked-pair recall across thresholds, with a size-preserving random baseline and the share
    of still-open tickets that land in a group. Selection weeks + W37 (report only) + the latest embedded week."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    emb, meta = load_index()
    emb = emb.astype("float32")
    state = pd.read_parquet(C.INCIDENTS, columns=["number", "state"]).drop_duplicates("number", keep="last") \
        .set_index("number")["state"]
    is_open = meta["number"].map(state).isin(C.ACTIVE_STATES).to_numpy()
    opened = meta["opened_at"].to_numpy()
    cause = meta["resolution"].fillna(UNKNOWN).to_numpy()
    weeks = list(SELECTION_WEEKS) + [TEST_WEEK] + sorted(w for w in meta["week"].unique() if w > TEST_WEEK)[-1:]
    rng = np.random.default_rng(C.RANDOM_STATE)
    rows = []
    for w in weeks:
        idx = np.flatnonzero((meta["week"] == w).to_numpy())
        pairs = truth_pairs(meta, idx)
        for t in SWEEP:
            gid = leader_groups(emb[idx], opened[idx], t)
            r = score_groups(gid, pairs, cause[idx])
            found = int(round(r["truth_pair_recall"] * len(pairs))) if pairs else 0
            rlo, rhi = EV.wilson_ci(found, len(pairs)) if pairs else (np.nan, np.nan)
            plo, phi = _purity_ci(gid, cause[idx], n_boot, rng)
            rand = rng.permutation(gid)
            rr = score_groups(rand, pairs, cause[idx])
            size = pd.Series(gid).map(pd.Series(gid).value_counts()).to_numpy()
            op = is_open[idx]
            rows.append({"week": w, "role": ("selection" if w in SELECTION_WEEKS else
                                             "locked (report only)" if w == TEST_WEEK else "latest, partial (report only)"),
                         "threshold": t, "chosen": t == CHOSEN, "tickets": len(idx),
                         "share_grouped": r["share_grouped"], "groups_of_2plus": r["groups_of_2plus"],
                         "largest_group": r["largest_group"], "linked_pairs": len(pairs),
                         "recall": r["truth_pair_recall"], "recall_ci_low": rlo, "recall_ci_high": rhi,
                         "purity": r["cause_purity"], "purity_ci_low": plo, "purity_ci_high": phi,
                         "random_purity": rr["cause_purity"], "random_recall": rr["truth_pair_recall"],
                         "open_tickets": int(op.sum()),
                         "open_share_grouped": float((size[op] > 1).mean()) if op.any() else np.nan})
            log(f"    {w} t={t}: grouped {r['share_grouped']:.1%}, recall {r['truth_pair_recall']:.3f}, "
                f"purity {r['cause_purity']:.3f}")
    tab = pd.DataFrame(rows)
    tab.to_csv(RESULTS / "grouping_threshold.csv", index=False)
    write_threshold_md(tab)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/grouping_threshold.md (+ .csv)")
    return tab


def write_threshold_md(tab):
    f = lambda v, lo, hi: f"{v:.3f} ({lo:.3f}-{hi:.3f})"  # noqa: E731
    sel = tab[tab["role"] == "selection"].groupby("threshold")[["recall", "purity"]].mean()
    sel["F1"] = 2 * sel["recall"] * sel["purity"] / (sel["recall"] + sel["purity"])
    sel_md = sel.reset_index().assign(chosen=lambda d: np.where(d["threshold"] == CHOSEN, "**chosen**", ""))
    lines = ["# Grouping threshold curve (F8)", "",
             f"*Leader clustering of ticket embeddings (all-MiniLM-L6-v2) in time order with a {WINDOW_DAYS}-day "
             "window, swept over the cosine threshold. Recall = share of ServiceNow-linked ticket pairs "
             f"(`parent_incident` child-parent or siblings, same `problem_id`, opened within {WINDOW_DAYS} days) that "
             "land in the same group (95% Wilson CI). Purity = share of same-root-cause pairs inside groups of 2+ "
             "(close-note taxonomy, unknown causes left out; 95% bootstrap CI over groups). Baseline = the same "
             "group sizes with tickets shuffled at random. Open share = share of tickets still open at the latest "
             "SNOW pull that fall into a group of 2+. The product threshold "
             f"**{CHOSEN}** was chosen on W35 / W36 among 0.80-0.95 (`grouping.md`) and is not changed here; "
             "W37 and the latest embedded week (partial W40) are report only.*", "",
             "## Selection weeks (W35, W36 mean)", "",
             EV._md(sel_md.round(3), index=False), "",
             "Read: lower thresholds find more linked pairs but mix more root causes; the F1 column is the same "
             "trade-off score used to choose. "
             + (f"In the wider sweep the selection-week F1 peaks at {sel['F1'].idxmax()}; the product keeps "
                f"{CHOSEN} (no retuning in this task)." if sel["F1"].idxmax() != CHOSEN else
                f"{CHOSEN} is also the F1 peak of the wider sweep."), ""]
    for w, part in tab.groupby("week", sort=False):
        show = pd.DataFrame({
            "threshold": [f"**{t}**" if c else f"{t}" for t, c in zip(part["threshold"], part["chosen"])],
            "share grouped": part["share_grouped"].round(3), "groups 2+": part["groups_of_2plus"],
            "largest": part["largest_group"],
            "recall (linked pairs)": [f(v, a, b) for v, a, b in zip(part["recall"], part["recall_ci_low"],
                                                                     part["recall_ci_high"])],
            "random recall": part["random_recall"].round(3),
            "purity": [f(v, a, b) for v, a, b in zip(part["purity"], part["purity_ci_low"], part["purity_ci_high"])],
            "random purity": part["random_purity"].round(3),
            "open share grouped": part["open_share_grouped"].round(3)})
        r0 = part.iloc[0]
        lines += [f"## {w} ({r0['role']})", "",
                  f"{int(r0['tickets']):,} tickets, {int(r0['linked_pairs']):,} linked pairs, "
                  f"{int(r0['open_tickets']):,} still open.", "", EV._md(show, index=False), ""]
    (RESULTS / "grouping_threshold.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    import sys
    threshold_curve() if "--threshold-curve" in sys.argv else run()
