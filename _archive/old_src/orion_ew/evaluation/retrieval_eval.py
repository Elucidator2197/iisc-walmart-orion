"""T34 - Similar-incident retrieval: do the "refer to these past incidents" lists find incidents with the same
root cause?

Queries = incidents of the locked week. Memory = incidents of the selection weeks that were RESOLVED BEFORE the
query was opened (a fix is only known once resolved), so the query itself and anything later can never be
retrieved. Similarity models are fitted on the selection weeks only. A retrieved incident is relevant when it has
the same root cause as the query.

New ticket (mode B, all causes):  TF-IDF cosine | sentence embeddings (all-MiniLM-L6-v2, cached locally) |
                                  the deployed hybrid (0.9 text + 0.1 random-forest telemetry proximity) | random
Alert (mode Cd, device causes):   the deployed telemetry retrieval (PCA-whitened, 10 components) | random
Metrics: hit@k, precision@k, MRR, nDCG@k (k = 1, 3, 5); bootstrap CIs over queries; paired bootstrap of MRR.
Run: python3 -m orion_ew.evaluation.retrieval_eval
"""

import os

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.labels import labels as L
from orion_ew.explain import memory as MEM
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.retrieval_eval")["RESULTS"]
EMBED_MODEL = _cfg("evaluation", "retrieval_eval")["EMBED_MODEL"]
KS, TOP, N_BOOT = _cfg("evaluation", "retrieval_eval")["KS"], _cfg("evaluation", "retrieval_eval")["TOP"], _cfg("evaluation", "retrieval_eval")["N_BOOT"]
HYBRID = _cfg("evaluation", "retrieval_eval")["HYBRID"]
ALERT_SPEC = _cfg("evaluation", "retrieval_eval")["ALERT_SPEC"]


def per_query(rel):
    """[n_queries x TOP] booleans -> dict of per-query metric arrays (same definitions as EV.retrieval_metrics)."""
    rel = rel.astype(float)
    first = np.where(rel.any(1), rel.argmax(1), -1)
    out = {"mrr": np.where(first >= 0, 1 / (first + 1), 0.0)}
    disc = 1 / np.log2(np.arange(2, TOP + 2))
    for k in KS:
        top = rel[:, :k]
        ideal = -np.sort(-rel, axis=1)[:, :k]
        idcg = (ideal * disc[:k]).sum(1)
        out[f"hit@{k}"] = top.any(1).astype(float)
        out[f"precision@{k}"] = top.sum(1) / k
        out[f"ndcg@{k}"] = np.divide((top * disc[:k]).sum(1), idcg, out=np.zeros(len(rel)), where=idcg > 0)
    return out


def ranked(sim, eligible, rng=None):
    """Top-TOP memory indices per query among eligible items (random order when rng is given)."""
    s = np.where(eligible, rng.random(sim.shape) if rng is not None else sim, -np.inf)
    return np.argsort(-s, axis=1, kind="stable")[:, :TOP]


def embed(texts):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(EMBED_MODEL, device="cpu")
    return model.encode(list(texts), batch_size=64, normalize_embeddings=True, show_progress_bar=False)


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    store = F.TelemetryStore()
    inc = L.label_incidents(pd.read_parquet(C.INCIDENTS))
    cases, x_b, x_c = MEM.build_cases(store, inc, C.LOOKBACK, C.MIN_COVERAGE)
    done = inc.drop_duplicates("number").set_index("number")
    cases["fixed_at"] = cases["number"].map(done["resolved_at"].fillna(done["closed_at"]))
    dev, test, dev_weeks, test_week = week_split(cases)
    device = cases["root_cause"].isin(MEM.DEVICE_SCOPE).to_numpy()

    rows, per, rng = [], {}, np.random.default_rng(C.RANDOM_STATE)
    for mode, scope, x in (("New ticket (all causes)", np.ones(len(cases), bool), x_b),
                           ("Alert (device causes)", device, x_c)):
        m, q = dev & scope & cases["fixed_at"].notna().to_numpy(), test & scope
        mem, qry = cases[m].reset_index(drop=True), cases[q].reset_index(drop=True)
        eligible = (mem["fixed_at"].to_numpy()[None, :] < qry["opened_at"].to_numpy()[:, None])
        ym, yq, tm, tq = mem["root_cause"].to_numpy(), qry["root_cause"].to_numpy(), mem["text"].to_numpy(), \
            qry["text"].to_numpy()
        methods = {}
        if mode.startswith("New"):
            ts = MEM.TextCosine().fit(x[m], ym, tm).sim(x[q], tq)
            methods["TF-IDF cosine (text)"] = ts
            try:
                em, eq = embed(tm), embed(tq)
                methods["Sentence embeddings (all-MiniLM-L6-v2)"] = eq @ em.T
            except Exception as e:   # model missing offline: report TF-IDF only
                log(f"  embeddings unavailable ({type(e).__name__}: {e}); TF-IDF only")
            b = MEM.build_similarity(HYBRID["tel_spec"]).fit(x[m], ym, tm).sim(x[q], tq)
            b = (b - b.min(1, keepdims=True)) / np.maximum(np.ptp(b, axis=1, keepdims=True), 1e-9)
            methods["Deployed hybrid (0.9 text + 0.1 telemetry)"] = HYBRID["alpha"] * ts + (1 - HYBRID["alpha"]) * b
        else:
            methods["Deployed telemetry retrieval (PCA-whitened, 10 comps)"] = (
                MEM.build_similarity(ALERT_SPEC).fit(x[m], ym, tm).sim(x[q], tq))
        methods["Random past incidents (baseline)"] = None
        chance = np.array([(ym[e] == y).mean() if e.any() else np.nan for e, y in zip(eligible, yq)])
        for name, sim in methods.items():
            idx = ranked(np.zeros_like(eligible, float) if sim is None else sim, eligible,
                         rng if sim is None else None)
            ok = np.take_along_axis(eligible, idx, axis=1)
            rel = (ym[idx] == yq[:, None]) & ok
            pq = per_query(rel)
            check = EV.retrieval_metrics([list(r) for r in rel], KS)
            assert all(abs(check[k] - pq[k].mean()) < 1e-9 for k in check), "metric definitions disagree"
            per[(mode, name)] = pq
            row = {"mode": mode, "method": name, "queries": len(qry), "memory": len(mem),
                   "median eligible memory": int(np.median(eligible.sum(1))),
                   "chance precision": float(np.nanmean(chance))}
            for k, v in pq.items():
                b = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(n_boot)])
                row[k], row[f"{k}_ci_low"], row[f"{k}_ci_high"] = v.mean(), *np.percentile(b, [2.5, 97.5])
            rows.append(row)
            log(f"  {mode} | {name:<52} hit@3 {row['hit@3']:.3f} P@3 {row['precision@3']:.3f} MRR {row['mrr']:.3f}")
    tab = pd.DataFrame(rows)
    tab.to_csv(RESULTS / "retrieval.csv", index=False)
    pairs = paired(per, n_boot)
    pairs.to_csv(RESULTS / "retrieval_paired.csv", index=False)
    write_md(tab, pairs, dev_weeks, test_week, n_boot)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/retrieval.csv (+ .md, paired CSV)")
    return tab


def paired(per, n_boot):
    """MRR and P@3 differences: every method vs random, and embeddings / hybrid vs TF-IDF (same queries)."""
    rng = np.random.default_rng(C.RANDOM_STATE)
    out = []
    for mode in sorted({m for m, _ in per}, reverse=True):
        names = [n for m, n in per if m == mode]
        base = "Random past incidents (baseline)"
        comps = [(n, base) for n in names if n != base]
        comps += [(n, "TF-IDF cosine (text)") for n in names if n not in (base, "TF-IDF cosine (text)")
                  and "TF-IDF cosine (text)" in names]
        for a, b in comps:
            for metric in ("mrr", "precision@3"):
                va, vb = per[(mode, a)][metric], per[(mode, b)][metric]
                d = va - vb
                boots = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n_boot)])
                p = float(min(1.0, 2 * min((boots <= 0).mean(), (boots >= 0).mean())))
                out.append({"mode": mode, "method": a, "compared with": b, "metric": metric, "diff": d.mean(),
                            "ci_low": np.percentile(boots, 2.5), "ci_high": np.percentile(boots, 97.5), "p_value": p})
    return pd.DataFrame(out)


def write_md(tab, pairs, dev_weeks, test_week, n_boot):
    ci = lambda r, k: f"{r[k]:.3f} ({r[k + '_ci_low']:.3f}-{r[k + '_ci_high']:.3f})"
    show = pd.DataFrame([{"mode": r["mode"], "method": r["method"], "queries": r["queries"],
                          "hit@1": ci(r, "hit@1"), "hit@3": ci(r, "hit@3"), "precision@3": ci(r, "precision@3"),
                          "precision@5": f"{r['precision@5']:.3f}", "MRR": ci(r, "mrr"), "nDCG@5": f"{r['ndcg@5']:.3f}",
                          "chance precision": f"{r['chance precision']:.3f}"} for _, r in tab.iterrows()])
    pf = lambda p: f"< {1 / n_boot:.4f}" if p == 0 else f"{p:.3g}"
    pr = pairs.assign(diff=pairs["diff"].map("{:+.3f}".format),
                      ci=[f"{a:+.3f} to {b:+.3f}" for a, b in zip(pairs["ci_low"], pairs["ci_high"])],
                      p=pairs["p_value"].map(pf))[["mode", "method", "compared with", "metric", "diff", "ci", "p"]]
    lines = ["# T34 - Similar-incident retrieval", "",
             f"*Queries: incidents of the locked week {test_week}. Memory: incidents of {', '.join(dev_weeks)} "
             "resolved before the query was opened (never the query itself, never later incidents). Relevant = same "
             "root cause. Top 5 retrieved per query. 95% CIs: bootstrap over queries "
             f"({n_boot}). 'Chance precision' = share of the eligible memory with the query's root cause.*", "",
             EV._md(show, index=False), "",
             "## Paired comparisons (same queries)", "", EV._md(pr, index=False), "",
             "- Hit@k = at least one of the top k has the same root cause; precision@k = share of the top k that do; "
             "MRR = 1 / rank of the first relevant incident.",
             "- Common causes make hit@3 easy (many past incidents share them), so compare each method with the "
             "random baseline and with chance precision, not with 0.", ""]
    (RESULTS / "retrieval.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    run()
