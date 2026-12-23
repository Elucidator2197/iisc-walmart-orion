"""Stage 3 - Knowledge Graph: device <-> incident <-> symptom <-> issue type <-> resolution.

Symptoms are named, human-readable states derived from a device's telemetry window,
judged against the clean fleet's normal range (e.g. 'Disk used high' = above the fleet's
SYMPTOM_PCT-th percentile, 80 as tuned by study 4; 'Disk free falling' = trend worse than that share of healthy devices).

The graph stores every ticketed device's pre-incident symptoms, its issue type and how it
was fixed. Mining it yields patterns: 'when these symptoms appear -> device-health tickets
follow N x more often -> usually this issue -> usually fixed this way'. Patterns drive the
explanation of every alert, and engineer feedback rows flow back into the mining.
"""

import pickle
from collections import Counter
from itertools import combinations

import networkx as nx
import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.features import features as F
from orion_ew.common.config import module_settings as _cfg

UNKNOWN = _cfg("explain", "graph")["UNKNOWN"]


def symptom_catalog():
    cat = {}
    for m in C.METRICS:
        label, _ = C.METRIC_LABELS[m]
        low_bad = m in C.BAD_LOW
        cat[f"{m}:level"] = {"metric": m, "kind": "level",
                             "label": f"{label} {'low' if low_bad else 'high'}"}
        cat[f"{m}:trend"] = {"metric": m, "kind": "trend",
                             "label": f"{label} {'falling' if low_bad else 'rising'}"}
    return cat


CATALOG = symptom_catalog()


def symptoms_frame(feat, quantiles, pct=None):
    """Boolean frame [rows x symptoms]: a symptom fires beyond the healthy fleet's pct-th percentile."""
    pct = pct or C.SYMPTOM_PCT
    hi, lo = str(pct), str(100 - pct)
    out = {}
    for sid, meta in CATALOG.items():
        m = meta["metric"]
        col = f"{m}_mean" if meta["kind"] == "level" else f"{m}_slope"
        q, v = quantiles[col], feat[col]
        if meta["kind"] == "level":
            out[sid] = (v < q[lo]) if m in C.BAD_LOW else (v > q[hi])
        else:
            out[sid] = ((v < q[lo]) & (v < 0)) if m in C.BAD_LOW else ((v > q[hi]) & (v > 0))
    return pd.DataFrame(out, index=feat.index).fillna(False).astype(bool)


def symptom_lists(sym):
    cols = np.array(sym.columns)
    arr = sym.to_numpy()
    return [tuple(cols[r]) for r in arr]


def _top(counter):
    clean = {k: v for k, v in counter.items() if k not in UNKNOWN}
    if not clean:
        return "Unknown", 0.0
    k, v = max(clean.items(), key=lambda kv: kv[1])
    return k, v / sum(clean.values())


def mine_patterns(train, sym_lists, log=print, min_support=None):
    min_support = min_support or C.MIN_PATTERN_SUPPORT
    y_hw = train["label_hw"].to_numpy()
    y_any = train["label_any"].to_numpy()
    base_hw, base_any = y_hw.mean(), y_any.mean()
    issue = train["issue_type"].to_numpy()
    res = train["resolution"].to_numpy()
    inc_no = train["incident_number"].fillna("").to_numpy()

    members = {}
    for i, s in enumerate(sym_lists):
        for sid in s:
            members.setdefault((sid,), []).append(i)
    frequent = [k[0] for k, v in members.items() if len(v) >= min_support]
    for i, s in enumerate(sym_lists):
        fs = sorted(x for x in s if x in frequent)
        for pair in combinations(fs, 2):
            members.setdefault(pair, []).append(i)

    rows = []
    for key, idx in members.items():
        idx = np.array(idx)
        if len(idx) < min_support:
            continue
        hw_idx = idx[y_hw[idx] == 1]
        top_issue, issue_share = _top(Counter(issue[hw_idx])) if len(hw_idx) else ("Unknown", 0.0)
        top_fix, fix_share = _top(Counter(res[hw_idx])) if len(hw_idx) else ("Unknown", 0.0)
        rate_hw, rate_any = y_hw[idx].mean(), y_any[idx].mean()
        rows.append({
            "pattern_id": " + ".join(key), "size": len(key),
            "pattern": " + ".join(CATALOG[s]["label"] for s in key),
            "support": int(len(idx)), "tickets_hw": int(y_hw[idx].sum()), "tickets_any": int(y_any[idx].sum()),
            "rate_hw": float(rate_hw), "rate_any": float(rate_any),
            "lift_hw": float(rate_hw / base_hw) if base_hw else 0.0,
            "lift_any": float(rate_any / base_any) if base_any else 0.0,
            "likely_issue": top_issue, "issue_share": float(issue_share),
            "likely_fix": top_fix, "fix_share": float(fix_share),
            "examples": ", ".join([n for n in inc_no[hw_idx] if n][:3]),
        })
    pat = pd.DataFrame(rows).sort_values(["lift_hw", "support"], ascending=False).reset_index(drop=True)
    pat["wilson_hw"] = wilson_lower(pat["tickets_hw"].to_numpy(), pat["support"].to_numpy())
    log(f"  mined {len(pat):,} symptom patterns (support >= {min_support} devices); "
        f"{int((pat['lift_hw'] >= 2).sum()):,} with >= 2x device-health lift")
    return pat, base_hw


def build_graph(train, sym_lists, inc, devices, patterns):
    g = nx.DiGraph()
    for sid, meta in CATALOG.items():
        g.add_node(("symptom", sid), type="symptom", **meta)
    dev_attr = devices.set_index("host")
    hosts = set(train["host"])
    for h in hosts:
        a = dev_attr.loc[h] if h in dev_attr.index else None
        model = None if a is None or pd.isna(a.get("model")) else str(a.get("model"))
        g.add_node(("device", h), type="device", model=model,
                   pool=None if a is None else str(a.get("pool")))
        if model:
            g.add_node(("hwmodel", model), type="hwmodel")
            g.add_edge(("device", h), ("hwmodel", model), rel="IS_MODEL")

    sub = inc[inc["host"].isin(hosts)]
    for r in sub.itertuples(index=False):
        n = ("incident", r.number)
        g.add_node(n, type="incident", host=r.host, opened=str(r.opened_at)[:16],
                   issue_type=r.issue_type, resolution=r.resolution,
                   title=str(r.short_description or "")[:140])
        g.add_edge(("device", r.host), n, rel="HAD")
        g.add_node(("issue", r.issue_type), type="issue")
        g.add_edge(n, ("issue", r.issue_type), rel="IS_TYPE")
        g.add_node(("resolution", r.resolution), type="resolution")
        g.add_edge(n, ("resolution", r.resolution), rel="RESOLVED_BY")

    for r, syms in zip(train.itertuples(index=False), sym_lists):
        if r.source == "incident" and r.incident_number:
            for s in syms:
                g.add_edge(("incident", r.incident_number), ("symptom", s), rel="PRECEDED_BY")

    for p in patterns[patterns["size"] == 1].itertuples(index=False):
        if p.likely_issue != "Unknown":
            g.add_edge(("symptom", p.pattern_id), ("issue", p.likely_issue), rel="INDICATES",
                       lift=p.lift_hw, support=p.support, share=p.issue_share)
    return g


def flow_edges(train, sym_lists):
    """Weighted Symptom -> Issue type -> Resolution flows among device-health tickets."""
    rows = []
    hw = train["label_hw"].to_numpy() == 1
    s_i, i_r = Counter(), Counter()
    for keep, syms, it, rs in zip(hw, sym_lists, train["issue_type"], train["resolution"]):
        if not keep:
            continue
        for s in syms:
            s_i[(CATALOG[s]["label"], it)] += 1
        i_r[(it, rs)] += 1
    rows += [{"source": a, "source_type": "symptom", "target": b, "target_type": "issue",
              "weight": w} for (a, b), w in s_i.items()]
    rows += [{"source": a, "source_type": "issue", "target": b, "target_type": "resolution",
              "weight": w} for (a, b), w in i_r.items()]
    return pd.DataFrame(rows)


def run(log=print):
    log("[graph] building knowledge graph + mining symptom patterns")
    train = pd.read_parquet(C.TRAINING_SET)
    inc = pd.read_parquet(C.INCIDENTS)
    devices = pd.read_parquet(C.DEVICES)
    pop = F.load_population()
    sym = symptoms_frame(train[C.FEATURE_COLS], pop["feature_quantiles"])
    sym_lists = symptom_lists(sym)
    patterns, _ = mine_patterns(train, sym_lists, log)
    patterns.to_parquet(C.PATTERNS, index=False)

    cases = train.loc[train["source"] == "incident",
                      ["host", "incident_number", "ref_date", "issue_type", "resolution", "label_hw"]].copy()
    cases["symptoms"] = [list(s) for s, src in zip(sym_lists, train["source"]) if src == "incident"]
    titles = inc.set_index("number")["short_description"]
    cases["title"] = cases["incident_number"].map(titles).fillna("")
    cases.to_parquet(C.KG_CASES, index=False)
    flow_edges(train, sym_lists).to_parquet(C.KG_EDGES, index=False)

    g = build_graph(train, sym_lists, inc, devices, patterns)
    with open(C.GRAPH, "wb") as f:
        pickle.dump(g, f)
    types = Counter(d["type"] for _, d in g.nodes(data=True))
    log(f"  graph: {g.number_of_nodes():,} nodes {dict(types)} | {g.number_of_edges():,} edges")
    return g


PATTERN_SCORES = {
    "lift": lambda c: c["lift_hw"],
    "lift_log_support": lambda c: c["lift_hw"] * np.log1p(c["support"]),
    "wilson": lambda c: c["wilson_hw"],
}


class Explainer:
    """Explain a device from its symptoms: best mined pattern, likely issue/fix, similar past cases.

    method='pattern' takes issue/fix from the best-scoring mined pattern; method='cases' takes a
    majority vote over the k most similar past device-health cases (Jaccard on symptoms).
    """

    def __init__(self, patterns, cases, scoring=None, method=None, k=None):
        self.patterns, self.cases = patterns, cases.reset_index(drop=True)
        self.scoring = PATTERN_SCORES[scoring or C.PATTERN_SCORING]
        self.method, self.k = method or C.KG_METHOD, k or C.KG_K
        self.case_sets = [set(s) for s in self.cases["symptoms"]]
        self.case_hw = self.cases["label_hw"].to_numpy().astype(bool)
        self.by_id = {pid: r for pid, r in zip(self.patterns["pattern_id"], self.patterns.to_dict("records"))}

    @classmethod
    def load(cls, replicated_only=False):
        """replicated_only (P5): keep patterns whose lift > 1 held on the unseen week (kg_eval replication, >= 30
        devices there); without that file every pattern is kept."""
        pat = pd.read_parquet(C.PATTERNS)
        if replicated_only and C.KG_REPLICATION.exists():
            rep = pd.read_csv(C.KG_REPLICATION)
            ok = rep[(rep["test_support"] >= 30) & (rep["dev_lift"] > 1) & (rep["test_lift"] > 1)]
            pat = pat[pat["pattern"].isin(set(ok["pattern"]))]
        return cls(pat, pd.read_parquet(C.KG_CASES))

    def best_pattern(self, symptoms):
        s = sorted(symptoms)
        keys = [(x,) for x in s] + list(combinations(s, 2))
        cands = [self.by_id[" + ".join(k)] for k in keys if " + ".join(k) in self.by_id]
        cands = [c for c in cands if c["lift_hw"] > 1.0]
        if not cands:
            return None
        return max(cands, key=lambda c: (self.scoring(c), c["support"]))

    def _neighbours(self, symptoms, k, hw_only=True):
        s = set(symptoms)
        if not s:
            return []
        scored = [(len(s & cs) / len(s | cs), i) for i, cs in enumerate(self.case_sets)
                  if cs and (self.case_hw[i] or not hw_only) and s & cs]
        scored.sort(reverse=True)
        return scored[:k]

    def vote(self, symptoms):
        nb = self._neighbours(symptoms, self.k)
        issues = Counter(self.cases.at[i, "issue_type"] for _, i in nb)
        fixes = Counter(self.cases.at[i, "resolution"] for _, i in nb)
        return _top(issues)[0] if nb else "Unknown", _top(fixes)[0] if nb else "Unknown"

    def explain(self, symptoms):
        p = self.best_pattern(symptoms)
        out = {"pattern": p["pattern"] if p else None, "pattern_lift": p["lift_hw"] if p else None,
               "pattern_support": p["support"] if p else None, "pattern_rate": p["rate_hw"] if p else None,
               "likely_issue": p["likely_issue"] if p else "Unknown",
               "likely_fix": p["likely_fix"] if p else "Unknown"}
        if self.method == "cases":
            out["likely_issue"], out["likely_fix"] = self.vote(symptoms)
        return out

    def similar_cases(self, symptoms, k=3, hw_only=True):
        out = []
        for j, i in self._neighbours(symptoms, k, hw_only):
            r = self.cases.iloc[i]
            out.append({"incident": r["incident_number"], "host": r["host"], "similarity": round(j, 2),
                        "issue_type": r["issue_type"], "resolution": r["resolution"],
                        "title": r["title"], "date": str(r["ref_date"])[:10]})
        return out


def wilson_lower(successes, n, z=1.96):
    """95% lower confidence bound of a rate - penalises patterns seen on few devices."""
    n = np.maximum(n, 1)
    p = successes / n
    centre = p + z * z / (2 * n)
    margin = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / (1 + z * z / n)


def load_graph():
    with open(C.GRAPH, "rb") as f:
        return pickle.load(f)
