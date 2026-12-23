"""S7 of step 22: the fix-type label made with other text representations of the close notes. Current: all-MiniLM-L6-v2 sentence vectors (384) clustered by Ward linkage into 50 types (kg_v2). Alternatives: all-mpnet-base-v2
sentence vectors (768) and TF-IDF of the close notes reduced to 384 dimensions (truncated SVD), clustered the same way (the same tickets, the same training set, k = 50, Ward linkage).
For each: held-out adjusted mutual information with step 19's 11 resolution classes (5 folds by week), agreement with the current types (AMI, adjusted Rand index), readability numbers, and the fix-type hit@1 / hit@3 of B3 (the PC's own last
fix) and the step-21 PageRank given the ticket's true issue on the validation tickets (settings as chosen in step 21 with the current labels; all 50 types kept for all three so they are like for like). Note texts are read in memory only;
nothing of them is written."""

from __future__ import annotations

import time
from typing import Dict, List

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import kg as K
from ew.compare_v1 import kgw as KW
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S
from ew.kg_v2 import fixtypes as FX
from ew.kg_v2 import settings as S2
from ew.kg_v2 import targets as TG2


def vectors_mpnet(texts: List[str], log) -> np.ndarray:
    p = S.sub("s7") / "vectors_mpnet.npy"
    if p.exists():
        return np.load(p)
    # torch and the boosting libraries crash (segfault) when they share a process here, so the encoder runs in a child process; the notes go over a pipe and are not written to disk
    import pickle
    import subprocess
    import sys
    code = ("import pickle,sys,numpy as np\n"
            "from sentence_transformers import SentenceTransformer\n"
            "texts=pickle.load(sys.stdin.buffer)\n"
            "m=SentenceTransformer('sentence-transformers/all-mpnet-base-v2',device='cpu')\n"
            "out=m.encode(texts,batch_size=64,normalize_embeddings=True,show_progress_bar=False).astype(np.float32)\n"
            "sys.stdout.buffer.write(pickle.dumps(out))\n")
    t0 = time.time()
    r = subprocess.run([sys.executable, "-W", "ignore", "-I", "-c", code], input=pickle.dumps(list(texts)), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"encoder exited with {r.returncode}")
    out = pickle.loads(r.stdout)
    log(f"  mpnet {len(texts):,} notes in {time.time() - t0:.0f} s")
    np.save(p, out)
    return out


def vectors_tfidf(texts: List[str]) -> np.ndarray:
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    X = TfidfVectorizer(sublinear_tf=True, min_df=5, max_features=50000, stop_words="english", lowercase=True).fit_transform(texts)
    Z = TruncatedSVD(384, random_state=S.SEED).fit_transform(X)
    return (Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-9)).astype(np.float32)


def cluster(V: np.ndarray, train: np.ndarray, k: int = 50):
    g = algos.build("grouper", "agglomerative_k", {"n_clusters": k, "linkage": "ward"}, S.SEED).fit(V[train])
    order = np.argsort(-g.sizes, kind="stable")
    cent = g.centroids[order]
    types = np.argmax(V @ cent.T.astype(np.float32), axis=1)
    return types, g


def run(log=S.log) -> None:
    from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
    od = S.report_dir()
    if (od / "s7_fixtype_hit.csv").exists():
        return
    t0 = time.time()
    w0 = KW.World(log, drop_generic=False)
    D = w0.D
    rows, texts = FX.load_notes(D)
    idx = pd.read_parquet(S2.sub("fixtypes") / "notes_index.parquet")
    assert (idx["row"].to_numpy() == rows).all()
    V = {"MiniLM (current)": np.load(S2.sub("fixtypes") / "notes_vectors.npy")}
    notes = {}
    try:
        V["mpnet (all-mpnet-base-v2)"] = vectors_mpnet(texts, log)
    except Exception as e:
        log(f"S7: all-mpnet-base-v2 could not be loaded here ({type(e).__name__}); reported as not run")
        notes["mpnet"] = f"not run: {type(e).__name__}"
    V["TF-IDF + SVD"] = vectors_tfidf(texts)
    wk = D.wk[rows]
    res = D.t["resolved"].to_numpy()[rows]
    train = (wk >= S2.TRAIN_WEEKS[0]) & (wk <= S2.TRAIN_WEEKS[1]) & (res < np.datetime64(S2.FIRST_ALERT))
    cls = D.fix[rows]
    known = np.array([c is not None for c in cls])
    cur = pd.read_parquet(S2.sub("fixtypes") / "assignments.parquet")
    cur_types = np.full(len(rows), -1)
    cur_types[pd.Series(np.arange(len(rows)), index=rows).reindex(cur["row"]).to_numpy()] = cur["fixtype"].to_numpy()
    FX.LINKAGES, saved_k = ["ward"], list(S2.FIXTYPE_KS)
    S2.FIXTYPE_KS = [50]
    out, kg = [], []
    sets: Dict[str, np.ndarray] = {}
    for name, Vm in V.items():
        ch = FX.choose_k(Vm, train, wk, cls, lambda m: None)
        if name.startswith("MiniLM"):
            types = cur_types
            g = algos.build("grouper", "agglomerative_k", {"n_clusters": 50, "linkage": "ward"}, S.SEED).fit(Vm[train])
        else:
            types, g = cluster(Vm, train)
        sets[name] = types
        pur = FX.purity(types[known], cls[known])
        out.append({"representation": name, "heldout_ami_with_11_classes": float(ch["adjusted_mutual_information"].iloc[0]), "heldout_purity": float(ch["purity"].iloc[0]), "all_tickets_ami_with_11_classes": float(adjusted_mutual_info_score(cls[known], types[known])),
                    "ami_with_current_types": float(adjusted_mutual_info_score(cur_types, types)), "ari_with_current_types": float(adjusted_rand_score(cur_types, types)),
                    "largest_type_share": float(np.bincount(types).max() / len(types)), "types_with_20_or_more_training_tickets": int((np.bincount(types[train], minlength=50) >= 20).sum()), "tickets_with_a_note": int(len(rows))})
    S2.FIXTYPE_KS = saved_k
    pd.DataFrame(out).to_csv(od / "s7_fixtype_labels.csv", index=False)
    # fix-type hit@k of B3 and the step-21 PageRank with each label (all types kept)
    for name, types in sets.items():
        if name.startswith("MiniLM"):
            w = w0
        else:
            names = [f"FT{j + 1:02d}" for j in range(50)]

            def override(D_, ft, types=types):
                lab = np.full(len(D_.t), None, dtype=object)
                lab[rows[types >= 0]] = [names[int(x)] for x in types[types >= 0]]
                res_ok = (D_.t["resolved"].notna() & (D_.t["resolved"] < S2.END_VAL)).to_numpy()
                return TG2.Target("fixtype", np.where(res_ok, lab, None), names)
            w = KW.World(log, fix_override=override, drop_generic=False)
        P = K.Prep(log, world=w)
        for m in ("B3", "PR"):
            rec = K.chosen(m, "fixtype")
            sV = w.score(m, rec["setting"], "fixtype", P.val_q)
            vs = K.val_summary(P, "fixtype", sV)
            kg.append({"representation": name, "method": m, "setting_from_step_21": str(rec["setting"]), **vs})
            log(f"  S7 {name} {m}: hit@3 {vs['hit_at_3']:.3f}, hit@1 {vs['hit_at_1']:.3f} over {vs['tickets']} tickets")
    pd.DataFrame(kg).to_csv(od / "s7_fixtype_hit.csv", index=False)
    pd.Series(notes).to_json(od / "s7_notes.json")
    log(f"S7 done in {(time.time() - t0) / 60:.1f} min")
