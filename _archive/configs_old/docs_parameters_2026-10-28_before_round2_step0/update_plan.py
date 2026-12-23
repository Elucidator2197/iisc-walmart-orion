"""Brings docs/PLAN.md sections 4 to 10 back in line with the grids of configs/contests/*.yaml after EXTENDED_GRIDS (idempotent).

The text between `<!-- grids:NAME:start -->` and `<!-- grids:NAME:end -->` is generated from the live grids (ew.contest.grid.expand_grid) and replaced on every run; the
introductions before each block and the edited sentences are written here. A block that does not exist yet is inserted at the end of the section named by its anchor.
Run: `.venv/bin/python docs/parameters/update_plan.py` from the project root. Reads configs, writes only docs/PLAN.md.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ew.contest.grid import expand_grid  # noqa: E402
from ew.core import config  # noqa: E402

PLAN = ROOT / "docs" / "PLAN.md"
ORIGINAL = json.loads((ROOT / "tests" / "fixtures" / "original_settings.json").read_text())


def settings(contest):
    return expand_grid(config.load_contest_config(contest))


def show(v):
    if isinstance(v, float):
        return f"{v:g}"
    if v is None:
        return "none"
    if isinstance(v, (list, tuple)):
        return "(" + ", ".join(show(x) for x in v) + ")" if all(not isinstance(x, dict) for x in v) else f"[{len(v)} members]"
    if isinstance(v, dict):
        return "{...}"
    return str(v)


def values_text(vals):
    seen, out = set(), []
    for v in vals:
        k = json.dumps(v, sort_keys=True, default=str)
        if k not in seen:
            seen.add(k)
            out.append(v)
    try:
        num = [x for x in out if isinstance(x, (int, float)) and not isinstance(x, bool)]
        rest = [x for x in out if not (isinstance(x, (int, float)) and not isinstance(x, bool))]
        out = sorted(num) + rest
    except TypeError:
        pass
    return ", ".join(show(x) for x in out)


def grid_table(contest, skip=("profile_codes", "model", "inputs_")):
    """A markdown table: candidate | settings | Tier 1 | Tier 2 | parameters and every value they take."""
    by = {}
    for s in settings(contest):
        d = by.setdefault(s.candidate_name, {"n": 0, "t1": 0, "vals": {}})
        d["n"] += 1
        d["t1"] += s.tier == 1
        for k, v in s.params.items():
            if k not in skip:
                d["vals"].setdefault(k, []).append(v)
    lines = ["| Candidate | Settings | Tier 1 | Tier 2 | Parameters and the values they take |", "|---|---|---|---|---|"]
    tn = t1 = 0
    for name, d in by.items():
        txt = "; ".join(f"{k}: {values_text(v)}" for k, v in d["vals"].items()) or "(no parameters)"
        lines.append(f"| {name} | {d['n']} | {d['t1']} | {d['n'] - d['t1']} | {txt} |")
        tn += d["n"]
        t1 += d["t1"]
    lines.append(f"| **total** | **{tn}** | **{t1}** | **{tn - t1}** | |")
    return "\n".join(lines)


def counts_table():
    """Settings of a_plus_b are the 3 of part 1 (its 12 or 26 YAML entries are smoke-only placeholders, not settings)."""
    lines = ["| Contest | Candidates (first plan / now) | Settings (first plan / now) | Tier 1 (first plan / now) | Tier 2 (first plan / now) |", "|---|---|---|---|---|"]
    tot = [0, 0, 0, 0, 0, 0, 0, 0]
    for e in config.load_project_config()["run_order"]:
        c = e["contest"]
        o = ORIGINAL.get(c, {"candidates": [], "settings": []})              # a contest added after the first plan (ticket_triage, STEP 3B) has none in it
        st = settings(c)
        ob = len(o["settings"])
        o1 = sum(s["tier"] == 1 for s in o["settings"])
        n1 = sum(s.tier == 1 for s in st)
        nc = len(config.load_contest_config(c)["candidates"])
        if c == "a_plus_b":              # the YAML entries are smoke-only placeholders; the settings are the 3 of part 1 (part 2 reruns B's finalists, known after the predictor stage)
            ob = o1 = n1 = 3
            st = st[:3]
        lines.append(f"| {c} | {len(o['candidates'])} / {nc} | {ob} / {len(st)} | {o1} / {n1} | {ob - o1} / {len(st) - n1} |")
        for i, v in enumerate((len(o["candidates"]), nc, ob, len(st), o1, n1, ob - o1, len(st) - n1)):
            tot[i] += v
    lines.append(f"| **total** | {tot[0]} / {tot[1]} | **{tot[2]} / {tot[3]}** | {tot[4]} / {tot[5]} | {tot[6]} / {tot[7]} |")
    return "\n".join(lines)


GENERATED = {"counts": counts_table}
for _c in ("predictor", "gap", "window", "learning_curve", "addons", "metric_detectors", "log_detectors", "seq_detectors", "fusion", "calibration", "lists", "label_classifier",
           "fix_classifier", "retrieval", "duplicates", "kg", "ticket_triage"):
    GENERATED[_c] = (lambda c=_c: grid_table(c))

# (anchor heading prefix, block name, introduction written before the generated table)
BLOCKS = [
    ("### 4.2 How B is decided", "predictor",
     "#### 4.1a Extended grids (EXTENDED_GRIDS)\n\nAdded on top of the table above; nothing in it changed (the 393 settings keep their order, values, Tiers and the one reference). Every numeric hyperparameter of a family now "
     "takes 5 to 7 values or more (rates, penalties and regularisation log-spaced), every categorical one its missing options, and 14 families were added (RBF-kernel SVM on a capped sample, "
     "linear and quadratic discriminant analysis, Bernoulli and complement naive Bayes, ridge classifier, AdaBoost, bagging, balanced random forest and easy ensemble from imbalanced-learn, CatBoost, "
     "an MLP of 1 to 3 hidden layers, a soft-voting and a stacking ensemble). New settings of a first-plan family are Tier 2; each new family has 3 to 4 standard settings in Tier 1. A grid block "
     "is the cross product of the values it lists around the first plan's centre point (the other values stay at it), so the grid grows by sweeps and crosses of the main parameters, not by "
     "the full cross product of every value (decision EG-2). Settings of one family are generated in the contest YAML under `grids:` and expanded by `ew.contest.grid.expand_grid`. "
     "River was not added: it needs numpy 2.2 or newer and the lock holds 2.1.3; Half-Space Trees (5.1) are written in this project instead (OQ-67)."),
    ("### 4.4 Learning curve and add-on groups", "gap",
     "#### 4.3a Extended frame studies (EXTENDED_GRIDS)\n\nWarning gap 1 to 28 days on both designs, windows 14 to 120 days (150 to 365 are not testable, see the window limit above) with minimum days 3 to 21 (and extra trees). The first plan's settings are unchanged "
     "and so is the rule (switching rule against gap 3 and window 45). Each new value builds its own frame (cached under `data/cases/variants/`).\n\nWarning gap:"),
    ("### 4.4 Learning curve and add-on groups", "window", "Window:"),
    ("### 4.5 Tried before on the 11e frame", "learning_curve",
     "#### 4.4a Extended learning curve and add-on pools (EXTENDED_GRIDS)\n\nLearning curve from the last 3 weeks to all weeks; add-on pools top 10, 15, 300 and 500 beside the first plan's 25, 50, 100 and 200 "
     "(the group list is unchanged).\n\nLearning curve:"),
    ("### 4.5 Tried before on the 11e frame", "addons", "Add-on groups:"),
    ("### 5.2 Event-log input", "metric_detectors",
     "#### 5.1a Extended metric detectors (EXTENDED_GRIDS)\n\nEvery parameter of 5.1 is widened (Isolation Forest trees 50 to 1000 and max_samples/max_features ranges; PCA components 2 to 80 and variance 0.5 to 0.99; "
     "unusual-readings percentile 50 to 99; CUSUM base days 5 to 28, k 0.1 to 1.5, h 2 to 8; z-score k 1.5 to 5 and four ways to combine readings; EWMA lambda 0.05 to 0.5, limit 2 to 4; LOF neighbours 5 to 100 "
     "and four distances; one-class SVM nu 0.001 to 0.5 and gamma scale, auto or 1e-4 to 0.1; autoencoder bottleneck 2 to 32, hidden 16 to 256, depth 1 to 5, epochs 5 to 100, dropout 0 to 0.5) and seven detectors "
     "are added: elliptic envelope (robust Mahalanobis), kNN distance, HBOS, COPOD, ECOD (PyOD), Half-Space Trees (project implementation: written in this project in batch form, no outside reference) and Deep SVDD (PyOD, torch). The contamination of the library "
     "does not change a score (it only sets the library's own threshold), so it is not a setting. Out-of-fold scores are written for the top 5 settings of the contest (`detectors.oof_top_n`), so that "
     "the fusion contest can read the top 5. New settings of the first plan's detectors are Tier 2; each new detector has 1 to 3 settings in Tier 1."),
    ("### 5.4 Fusion", "log_detectors",
     "#### 5.3a Extended log detectors (EXTENDED_GRIDS)\n\nWhole-fleet and count based, no raw text in a served path: TF-IDF of the 7-day event-ID counts with PCA, Isolation Forest or LOF, a per-event-ID rarity "
     "score, and event-rate change by robust z-score or CUSUM on the daily event counts (total or Critical level). The first plan's detectors are widened (count PCA 2 to 50 components, Isolation Forest "
     "50 to 1000 trees, LOF 5 to 100 neighbours and four distances). The two simple rules are unchanged."),
    ("### 5.4 Fusion", "seq_detectors",
     "Sequence detectors (Markov, LSTM), restricted, matched, not served, Tier 2 only. Widened: Drain similarity 0.3 to 0.7, depth 3 to 6, Markov order 1 to 4, smoothing 0.1 to 2, LSTM embedding 8 to 128, "
     "hidden 16 to 256, context 5 to 100, epochs 1 to 20. Every new Drain setting builds its own template file (about 30 minutes each from scratch)."),
    ("### 5.5 How A is decided", "fusion",
     "#### 5.4a Extended fusion (EXTENDED_GRIDS)\n\nInputs can now be the top 5 of each contest (`top5`; so max and mean of the top-k scores for k = 1, 3, 5 are the maximum and the average with top1, top3 and top5 "
     "inputs). Logistic regression C 0.001 to 100 with an L1 penalty option, gradient boosting depth 1 to 5, 50 to 400 trees, learning rate 0.01 to 0.2 with subsample and leaf size, calibrated "
     "average with Platt, isotonic, logit, beta or histogram, the weight step of the weighted rank average, stacking cross-validation folds and C sets, and a small MLP fuser. New settings of the first plan's "
     "methods are Tier 2; the MLP has 3 settings in Tier 1."),
    ("### 7.2 Tiers and the weekly list", "calibration",
     "#### 7.1a Extended calibration (EXTENDED_GRIDS)\n\nAdded: temperature scaling (one parameter T fitted on the log loss; 3 settings in Tier 1), an L2 penalty option C for Platt, logit and beta, "
     "5 to 50 bins for histogram binning, and 3 or 10 inner folds for the cross-validated methods. The first plan's 8 methods are unchanged; the simpler method still wins within 0.01."),
    ("### 7.3 Reasons for each alert", "lists",
     "#### 7.2a Extended list designs (EXTENDED_GRIDS)\n\nAdded sizes 10, 25, 200 and 1000 (daily or weekly, 7, 14 or 30 days): 24 designs in Tier 2 beside the 18 of the first plan. The design in use stays."),
    ("### 8.2 Fix classifier", "label_classifier",
     "#### 8.1a Extended label classifier (EXTENDED_GRIDS)\n\nThe TF-IDF settings are now settings of their own: n-gram (1,1) to (2,3), min_df 1 to 10, max_features 10,000 to 200,000, sublinear tf; "
     "each family's own parameters are widened (C 0.01 to 300, alpha 1e-6 to 30) and LightGBM on the TF-IDF matrix is added (3 settings in Tier 1). The first plan's 264 TF-IDF runs and the 3 embedding "
     "settings are unchanged."),
    ("### 8.3 Issue-type head", "fix_classifier",
     "#### 8.2a Extended fix classifier (EXTENDED_GRIDS)\n\nThe same widening: C, alpha, TF-IDF n-gram/min_df/sublinear/max_features as settings, k 2 to 50 for the nearest tickets, hybrid alpha 0.1 to 0.95 "
     "and k 3 to 50; and three families added (SGD, complement naive Bayes, LightGBM on TF-IDF). STEP 3B added the Tier 2 study of 1,933 settings named in 8.2: the union of the earlier root-cause "
     "study files (v4 and v5 ran the same grid; v6 ran no fix study) with duplicates removed, 1,729 distinct settings, 1,727 of them new, as the candidates tel_*, *_device, text_cosine_knn, hybrid_tfidf_telemetry, "
     "late_fusion, early_fusion and stacking (OQ-83: the plan's 26 classifiers are 24 telemetry and 11 text configurations in the files). Each setting is marked with its versions in "
     "docs/build_log/FIX_GRID_UNION.csv and by `origin` on its grid block; the old results are in docs/build_log/FIX_EARLIER_RESULTS.md (older data). The device-scope candidates (suffix _device) have their own "
     "families and never win the contest; their best setting is `device_scope` in winner.json."),
    ("### 8.5 Duplicate groups", "retrieval",
     "#### 8.4a Extended retrieval (EXTENDED_GRIDS)\n\nTF-IDF n-gram (1,1) to (1,3), min_df 1 to 5, sublinear, max_features; retrieved neighbours 5 to 50; a similarity cut-off of 0.50 to 0.95 in steps of 0.05 "
     "for TF-IDF and for embeddings. A second sentence-embedding model was not added (OQ-68). The adoption rule compares the best setting of each method."),
    ("### 8.6 Ticket helper", "duplicates",
     "#### 8.5a Extended duplicate groups (EXTENDED_GRIDS)\n\nCosine threshold 0.50 and 0.55 added to the 9 of the first plan (0.60 to 0.975) for every method; average-link and the k-nearest-neighbour graph "
     "(k 3 to 50) cross the thresholds 0.50 to 0.975. All new settings are Tier 2."),
    ("## 9. Knowledge graph", "ticket_triage",
     "#### 8.6a Triage fusions of the ticket helper (STEP 3B)\n\nThe earlier 16 ways of fusing the ticket-text score with the telemetry risk for triage (`_archive/old_src/orion_ew/ticketside/fusion.py`, `candidates()`), each a setting of the "
     "contest `ticket_triage`, all Tier 2, reference text only. Scored by ROC-AUC of \"the ticket was fixed by hardware\" on the tickets of the validation week; inputs are the winners of the label-classifier contest "
     "(text) and of the predictor contest (telemetry risk), so the contest runs in R4 only. The 21-point weight curve and the 5 x 5 device-grouped folds of the earlier study are not part of it (docs/build_log/STEP3B_item2_notes.md)."),
    ("### 9.8 Output 2: blast radius", "kg",
     "#### 9.7a Extended fix-suggestion methods (EXTENDED_GRIDS)\n\nk 3 to 50 for the nearest-case methods, symptom percentile 70 to 99 and minimum support 5 to 100 for the mined patterns, graph weight 0.1 to 0.9 and "
     "k 5 to 30 for text plus graph. All new settings are Tier 2."),
    ("## 11. Code: what we reuse", "counts",
     "### Grid counts (generated from the YAML files; `docs/parameters/update_plan.py`)\n\nThe first plan's counts next to the counts with EXTENDED_GRIDS. The tests compare this table with the code "
     "(`tests/unit/test_extended_grids.py`). `make plan` has not been run on the extended grids: the time estimates of section 12 are those of the first plan."),
]

EDITS = [
    ("| The rest of the 1,933-setting v4 study | 15 similarity measures, 26 classifiers, stacking, prior blends 0.2, 0.4, 0.6 | T2 |",
     "| The rest of the 1,933-setting v4 study (built in STEP 3B: 8.2a) | 15 similarity measures, 24 telemetry and 11 text classifier configurations (the plan said 26, OQ-83), stacking, prior blends 0.2, 0.4, 0.6 | T2 |"),
    ("The earlier 16 ways of fusing ticket text with telemetry risk for triage are Tier 2 (text alone tied for first).",
     "The earlier 16 ways of fusing ticket text with telemetry risk for triage are Tier 2 (text alone tied for first); they are the contest `ticket_triage` (8.6a, STEP 3B)."),
    ("Every Tier 1 setting of the 12 families (4.1) is trained", "Every Tier 1 setting of the families of 4.1 (12 in the first plan, 26 with EXTENDED_GRIDS) is trained"),
    ("### 4.1 Algorithms and hyperparameters (12 families, 393 settings)", "### 4.1 Algorithms and hyperparameters (first plan: 12 families, 393 settings; extended: see 4.1a)"),
    ("Tier 1 totals 87 of the 393 settings.", "Tier 1 totals 87 of the 393 settings of the first plan (the extended grids of 4.1a add 14 families and more settings; the counts are in the table at the end of section 10)."),
    ("9 kinds (5.1), fitted only", "9 kinds (5.1) plus 7 more in 5.1a, fitted only"),
    ("10 ways (5.4) to join the top 1 or top 3 scores", "10 ways (5.4), 11 with the MLP of 5.4a, to join the top 1, top 3 or top 5 scores"),
    ("exactly B's 12 families and grids (4.1), limited to B's finalists.", "B's families and grids (4.1, 4.1a), limited to B's finalists."),
    ("| predictor | 12 families, 393 settings; the top 3 rerun on seeds 1 and 2 |", "| predictor | 12 families and 393 settings in the first plan, 26 families with EXTENDED_GRIDS (4.1a); the top 3 rerun on seeds 1 and 2 |"),
    ("| metric_detectors | 9 candidates and their settings:", "| metric_detectors | 9 candidates (16 with 5.1a) and their settings:"),
    ("| lists | 18 list designs (daily or weekly × 50, 100 or 500 PCs × 7, 14 or 30 days) |", "| lists | 18 list designs (daily or weekly × 50, 100 or 500 PCs × 7, 14 or 30 days), 42 with 7.2a |"),
    ("| calibration | 8 methods: none,", "| calibration | 8 methods (9 with temperature scaling, 7.1a): none,"),
]


def block(name, intro):
    body = GENERATED[name]()
    return f"<!-- grids:{name}:start -->\n{intro}\n\n{body}\n<!-- grids:{name}:end -->\n"


def main():
    text = PLAN.read_text(encoding="utf-8")
    for a, b in EDITS:
        if a in text:
            text = text.replace(a, b, 1)
        elif b not in text:
            raise SystemExit(f"edit anchor not found: {a[:60]}")
    for anchor, name, intro in BLOCKS:
        pat = re.compile(rf"<!-- grids:{name}:start -->.*?<!-- grids:{name}:end -->\n", re.S)
        new = block(name, intro)
        if pat.search(text):
            text = pat.sub(lambda m: new, text, count=1)
            continue
        i = text.index(anchor)
        text = text[:i] + new + "\n" + text[i:]
    PLAN.write_text(text, encoding="utf-8")
    print("PLAN.md updated:", len(BLOCKS), "blocks,", len(EDITS), "edits")


if __name__ == "__main__":
    main()
