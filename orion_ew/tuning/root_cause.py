"""Study 7 - Root-cause memory: which method best names the root cause and finds the right past incidents?

Compared for both modes, on identical folds and metrics:
  * 15 similarity functions x k x vote weighting   (case-based retrieval: "find similar past incidents")
  * 26 classifier configurations                   (predict the cause directly, no retrieval)
  * mode B only: text retrieval, text classifiers, hybrid text+telemetry similarity (weight swept),
    late fusion (weight swept), early fusion (text SVD + telemetry), stacking.
  * modes C/Cd: every configuration also blended with the class prior, (1-λ)·scores + λ·prior.
  * mode Cd: feature sets - base telemetry vs + each extra Orion table (identical incident rows).
Selection: mean macro-F1 over week-blocked development folds among configurations whose dev acc@1 AND
acc@3 are at least the class-prior baseline's (an engineer reads the top 3, so it must not be worse
than the trivial list). Untouched week reported once.
"""

import time

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from .. import config as C
from .. import features as F
from .. import labels as L
from .. import memory as MEM
from .common import Report, save_json, week_split

TEL_SPECS = ([{"sim": "jaccard", "pct": p} for p in (80, 90, 95)]
             + [{"sim": m} for m in ("euclidean", "manhattan", "cosine")]
             + [{"sim": "pca", "n": n} for n in (10, 20, 40)]
             + [{"sim": "importance"}]
             + [{"sim": "nca", "n": n} for n in (10, 30)]
             + [{"sim": "rf", "leaf": l} for l in (1, 5, 20)])
HYBRID_TEL = [{"sim": "rf", "leaf": 5}, {"sim": "cosine"}, {"sim": "importance"}]
KS = [1, 3, 5, 10, 20, 40]
WEIGHTINGS = ["uniform", "similarity"]
ALPHAS = [round(a, 1) for a in np.linspace(0, 1, 11)]
LATE_W = [round(a, 1) for a in np.linspace(0.1, 0.9, 9)]
DEVICE_CAUSES = {"Hardware replaced / repaired", "Restart / power cycle", "Driver / patch update", "Disk cleanup",
                 "Software fix / reinstall", "Reimage / rebuild"}
TEXT_LR = {"family": "Text Logistic Regression", "params": {"C": 3, "class_weight": None}}
TEL_RF = {"family": "Random Forest", "params": {"min_samples_leaf": 5, "class_weight": "balanced", "max_depth": None}}
LAMBDAS = [0.2, 0.4, 0.6]
MIN_GAIN = 0.02   # macro-F1; smaller gains are within week-to-week noise at ~300 cases per week
BASE_LABEL = "Baseline (class prior)"
RULES = {"previous": "Max macro-F1 (previous rule)",
         "chosen": "Max macro-F1 with top-3 floor (chosen rule)",
         "acc3": "Max acc@3", "acc1": "Max acc@1"}
# Methods compared across feature sets (Jaccard is tied to the base symptom catalogue, so it is left out).
FS_PANEL = [
    {"kind": "retrieval", "spec": {"sim": "nca", "n": 10}, "k": 3, "weighting": "uniform"},
    {"kind": "retrieval", "spec": {"sim": "nca", "n": 30}, "k": 10, "weighting": "similarity"},
    {"kind": "retrieval", "spec": {"sim": "manhattan"}, "k": 10, "weighting": "similarity"},
    {"kind": "retrieval", "spec": {"sim": "importance"}, "k": 10, "weighting": "similarity"},
    {"kind": "retrieval", "spec": {"sim": "rf", "leaf": 5}, "k": 20, "weighting": "similarity"},
    {"kind": "tel_classifier", "family": "Random Forest", "params": TEL_RF["params"]},
    {"kind": "tel_classifier", "family": "Logistic Regression", "params": {"C": 0.1, "class_weight": "balanced"}},
    {"kind": "tel_classifier", "family": "Hist Gradient Boosting", "params": {"learning_rate": 0.05, "max_depth": 3}},
    {"kind": "tel_classifier", "family": BASE_LABEL, "params": {}},
]

WHY = {
    "retrieval": "Case-based reasoning: vote of the k most similar past incidents; the neighbours ARE the references.",
    "tel_classifier": "Learns telemetry -> root cause directly; references must be looked up separately.",
    "text_classifier": "Learns ticket wording -> root cause.",
    "hybrid": "Similarity = α x text similarity + (1-α) x telemetry similarity.",
    "late": "Average the class probabilities of a text model and a telemetry model.",
    "early": "One model on [compressed text + telemetry] features.",
    "stack": "A meta-model learns how much to trust text vs telemetry per root cause.",
    "prior": ("Blending with the class prior pulls the common causes back into the top 3 when telemetry is unsure, "
              "while the telemetry part still promotes the rarer device causes it can actually see."),
}


def spec_label(spec):
    return MEM.build_similarity(spec).name


def metrics(scores, y, classes, sim=None, mem_y=None):
    order = np.argsort(-scores, axis=1)
    pred = classes[order[:, 0]]
    top3 = classes[order[:, :3]]
    dev = np.isin(y, list(DEVICE_CAUSES))
    out = {"acc1": float((pred == y).mean()), "acc3": float((top3 == y[:, None]).any(1).mean()),
           "macro_f1": float(f1_score(y, pred, labels=classes, average="macro", zero_division=0)),
           "device_acc1": float((pred[dev] == y[dev]).mean()) if dev.any() else None,
           "device_acc3": float((top3[dev] == y[dev][:, None]).any(1).mean()) if dev.any() else None}
    if sim is not None:
        nb = np.argsort(-sim, axis=1)[:, :5]
        same = mem_y[nb] == y[:, None]
        out["ref_p5"] = float(same.mean())
        out["ref_hit3"] = float(same[:, :3].any(1).mean())
    return out


def class_prior(y_mem, classes):
    return pd.Series(y_mem).value_counts(normalize=True).reindex(classes).fillna(0).to_numpy()


def evaluate(mode, mem, xm, q, xq, classes, log):
    """Every configuration for one mode on one (memory, query) split -> {key: (cfg, label, family, metrics)}."""
    ym, yq = mem["root_cause"].to_numpy(), q["root_cause"].to_numpy()
    use_text = mode == "B"
    tm = mem["text"].to_numpy() if use_text else np.array([""] * len(mem), dtype=object)
    tq = q["text"].to_numpy() if use_text else np.array([""] * len(q), dtype=object)
    prior = class_prior(ym, classes)
    res = {}

    def add(cfg, label, family, scores, sim=None):
        res[label] = {"cfg": cfg, "label": label, "family": family, **metrics(scores, yq, classes, sim, ym)}
        if not use_text and label != BASE_LABEL:
            for lam in LAMBDAS:
                lab = f"{label} | prior λ={lam}"
                res[lab] = {"cfg": {**cfg, "prior_blend": lam}, "label": lab, "family": family + " + prior blend",
                            **metrics((1 - lam) * scores + lam * prior, yq, classes, sim, ym)}

    sims = {}
    for spec in TEL_SPECS:
        s = MEM.build_similarity(spec).fit(xm, ym, tm).sim(xq, tq)
        sims[str(spec)] = s
        for k in KS:
            for w in WEIGHTINGS:
                sc, _ = MEM.knn_scores(s, ym, classes, k, w)
                add({"kind": "retrieval", "spec": spec, "k": k, "weighting": w},
                    f"{spec_label(spec)} | k={k} | {w}", MEM.build_similarity(spec).family, sc, s)
    for fam, (_, grid, _) in MEM.TELEMETRY_CLASSIFIERS.items():
        for p in grid:
            m = MEM.TelemetryClassifier(fam, p).fit(xm, ym, tm)
            add({"kind": "tel_classifier", "family": fam, "params": p}, f"{fam} {p}" if p else fam,
                f"Telemetry classifier: {fam}", m.proba(xq, tq, classes))

    if use_text:
        ts = MEM.TextCosine().fit(xm, ym, tm).sim(xq, tq)
        for k in KS:
            for w in WEIGHTINGS:
                sc, _ = MEM.knn_scores(ts, ym, classes, k, w)
                add({"kind": "retrieval", "spec": {"sim": "text"}, "k": k, "weighting": w},
                    f"TF-IDF cosine on ticket text | k={k} | {w}", "Text similarity (TF-IDF cosine)", sc, ts)
        for fam, (_, grid) in MEM.TEXT_CLASSIFIERS.items():
            for p in grid:
                m = MEM.TextClassifier(fam, p).fit(xm, ym, tm)
                add({"kind": "text_classifier", "family": fam, "params": p}, f"{fam} {p}",
                    f"Text classifier: {fam}", m.proba(xq, tq, classes))
        for spec in HYBRID_TEL:
            b = sims[str(spec)]
            b = (b - b.min(1, keepdims=True)) / np.maximum(np.ptp(b, axis=1, keepdims=True), 1e-9)
            for a in ALPHAS:
                s = a * ts + (1 - a) * b
                for k in (10, 20):
                    sc, _ = MEM.knn_scores(s, ym, classes, k, "similarity")
                    add({"kind": "hybrid", "alpha": a, "tel_spec": spec, "k": k, "weighting": "similarity"},
                        f"Hybrid α_text={a:.1f} + {spec_label(spec)} | k={k}", "Hybrid text + telemetry similarity",
                        sc, s)
        pt = MEM.TextClassifier(**TEXT_LR).fit(xm, ym, tm).proba(xq, tq, classes)
        pr = MEM.TelemetryClassifier(**TEL_RF).fit(xm, ym, tm).proba(xq, tq, classes)
        for w in LATE_W:
            add({"kind": "late", "w": w, "text": TEXT_LR, "tel": TEL_RF}, f"Late fusion w_text={w:.1f}",
                "Late fusion (probability average)", w * pt + (1 - w) * pr)
        for dims in (50, 100):
            for model in ("LogReg", "HistGB"):
                m = MEM.EarlyFusion(dims, model).fit(xm, ym, tm)
                add({"kind": "early", "dims": dims, "model": model}, m.name, "Early fusion (joint features)",
                    m.proba(xq, tq, classes))
        m = MEM.Stacking(MEM.TextClassifier(**TEXT_LR), MEM.TelemetryClassifier(**TEL_RF), classes).fit(xm, ym, tm)
        add({"kind": "stack", "text": TEXT_LR, "tel": TEL_RF}, m.name, "Stacking", m.proba(xq, tq, classes))
    log(f"      mode {mode}: {len(res)} configurations evaluated")
    return res


def method_scores(cfg, mode, mem, xm, q, xq, classes):
    """Class scores of one configuration (including its prior blend) for the query rows."""
    ym = mem["root_cause"].to_numpy()
    tm = mem["text"].to_numpy() if mode == "B" else np.array([""] * len(mem), dtype=object)
    tq = q["text"].to_numpy() if mode == "B" else np.array([""] * len(q), dtype=object)
    m = MEM.build_method(cfg, classes).fit(xm, ym, tm)
    sc = (MEM.knn_scores(m.sim(xq, tq), ym, classes, cfg["k"], cfg["weighting"])[0]
          if cfg["kind"] in ("retrieval", "hybrid") else m.proba(xq, tq, classes))
    lam = cfg.get("prior_blend", 0)
    return (1 - lam) * sc + lam * class_prior(ym, classes) if lam else sc


def per_class(cfg, mode, mem, xm, q, xq, classes):
    yq = q["root_cause"].to_numpy()
    pred = classes[method_scores(cfg, mode, mem, xm, q, xq, classes).argmax(1)]
    p, r, f, s = precision_recall_fscore_support(yq, pred, labels=classes, zero_division=0)
    rows = [{"root_cause": c, "precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
            for i, c in enumerate(classes)]
    return rows, confusion_matrix(yq, pred, labels=classes).tolist()


def floor_pick(rows, base):
    """Max macro-F1 with acc@1 and acc@3 >= baseline; else with acc@3 >= baseline; else max acc@3."""
    eps = 1e-9
    cand = [r for r in rows if r["label"] != BASE_LABEL]
    both = [r for r in cand if r["dev_acc1"] >= base["dev_acc1"] - eps and r["dev_acc3"] >= base["dev_acc3"] - eps]
    if both:
        return max(both, key=lambda r: r["dev_macro_f1"]), "top-1 and top-3 >= baseline"
    top3 = [r for r in cand if r["dev_acc3"] >= base["dev_acc3"] - eps]
    if top3:
        return max(top3, key=lambda r: r["dev_macro_f1"]), "top-3 >= baseline (no config also matched top-1)"
    return max(cand, key=lambda r: (r["dev_acc3"], r["dev_macro_f1"])), "none reached the top-3 floor: max top-3"


def select(rows):
    """Apply every selection rule to a board; returns ({rule: row}, which floor level was met)."""
    base = next(r for r in rows if r["label"] == BASE_LABEL)
    by_f1 = sorted(rows, key=lambda r: -r["dev_macro_f1"])
    chosen, level = floor_pick(rows, base)
    picks = {"previous": by_f1[0], "chosen": chosen,
             "acc3": max(rows, key=lambda r: (r["dev_acc3"], r["dev_macro_f1"])),
             "acc1": max(rows, key=lambda r: (r["dev_acc1"], r["dev_macro_f1"]))}
    return picks, level


MODES = {"C": "MODE C - PREDICTED INCIDENT, ALL ROOT CAUSES (telemetry only)",
         "Cd": "MODE C - PREDICTED INCIDENT, DEVICE ROOT CAUSES ONLY (telemetry only) - USED FOR ALERTS",
         "B": "MODE B - NEW TICKET (text + telemetry)"}


def run(ctx):
    ctx.log("[tune 7/7] root-cause memory: similarity x k x weighting, classifiers, text/hybrid/fusion (modes B and C)")
    lb, mc = ctx.window()
    inc = L.label_incidents(ctx.inc)
    cases, x_b, x_c = MEM.build_cases(ctx.store, inc, lb, mc)
    dev_scope = cases["root_cause"].isin(MEM.DEVICE_SCOPE).to_numpy()
    scope = {"C": np.ones(len(cases), bool), "Cd": dev_scope, "B": np.ones(len(cases), bool)}
    classes = {m: np.array(sorted(cases.loc[s, "root_cause"].unique())) for m, s in scope.items()}
    dev, test, dev_weeks, test_week = week_split(cases)
    xs = {"B": x_b, "C": x_c, "Cd": x_c}
    t0 = time.time()

    folds = {m: [] for m in MODES}
    for w in dev_weeks:
        ctx.log(f"    fold: memory = other development weeks, queries = {w}")
        for mode in MODES:
            mem_m = dev & (cases["week"] != w).to_numpy() & scope[mode]
            q_m = (cases["week"] == w).to_numpy() & scope[mode]
            folds[mode].append(evaluate(mode, cases[mem_m], xs[mode][mem_m], cases[q_m], xs[mode][q_m],
                                        classes[mode], ctx.log))
    ctx.log(f"    final: memory = {', '.join(dev_weeks)}, queries = untouched {test_week}")
    final = {}
    for m in MODES:
        a, b = dev & scope[m], test & scope[m]
        final[m] = evaluate(m, cases[a], xs[m][a], cases[b], xs[m][b], classes[m], ctx.log)

    keys_m = ("acc1", "acc3", "macro_f1", "device_acc1", "device_acc3", "ref_p5", "ref_hit3")
    board, decision, extra = {}, {}, {}
    for mode in MODES:
        rows = []
        for label, f0 in folds[mode][0].items():
            fs = [f[label] for f in folds[mode]]
            row = {"label": label, "family": f0["family"], "cfg": f0["cfg"]}
            for k in keys_m:
                vals = [f.get(k) for f in fs if f.get(k) is not None]
                row["dev_" + k] = float(np.mean(vals)) if vals else None
                row["test_" + k] = final[mode][label].get(k)
            row["dev_fold_f1"] = [f["macro_f1"] for f in fs]
            rows.append(row)
        rows.sort(key=lambda r: -r["dev_macro_f1"])
        board[mode] = rows
        picks, met = select(rows)
        best = picks["chosen"]
        extra.setdefault(mode, {})["rules"] = {k: {kk: r.get(kk) for kk in ("label", "dev_macro_f1", "dev_acc1", "dev_acc3",
                                                                       "test_macro_f1", "test_acc1", "test_acc3")}
                                              for k, r in picks.items()}
        extra[mode]["constraint_met"] = met
        cfg = dict(best["cfg"])
        if cfg["kind"] not in ("retrieval", "hybrid"):
            ref = max((r for r in rows if r["cfg"]["kind"] in ("retrieval", "hybrid")), key=lambda r: r["dev_ref_p5"] or 0)
            cfg["ref_spec" if ref["cfg"]["kind"] == "retrieval" else "ref_hybrid"] = (
                ref["cfg"]["spec"] if ref["cfg"]["kind"] == "retrieval" else
                {"alpha": ref["cfg"]["alpha"], "tel_spec": ref["cfg"]["tel_spec"]})
            extra[mode].update({"reference_method": ref["label"], "reference_p5": ref["dev_ref_p5"]})
        if mode == "Cd":
            cfg["scope"] = "device"
            decision["mode_c"] = cfg
        elif mode == "B":
            decision["mode_b"] = cfg
        a, b = dev & scope[mode], test & scope[mode]
        pc, cm = per_class(best["cfg"], mode, cases[a], xs[mode][a], cases[b], xs[mode][b], classes[mode])
        extra.setdefault(mode, {}).update({"per_class": pc, "confusion": cm, "chosen": best["label"],
                                           "classes": classes[mode].tolist()})
        ctx.log(f"    mode {mode} winner: {best['label']} | dev macro-F1 {best['dev_macro_f1']:.3f} | "
                f"untouched acc@1 {best['test_acc1']:.1%} acc@3 {best['test_acc3']:.1%}")
    fs_rows, fs_summary = feature_sets(ctx, cases, x_c, scope["Cd"], classes["Cd"], dev_weeks, test_week, lb)
    extra["feature_sets"] = fs_summary
    if fs_summary["adopt"]:
        decision["mode_c"] = {**fs_summary["winner_cfg"], "scope": "device", "extra_groups": fs_summary["adopt"]}
    ctx.decisions["root_cause"] = decision
    write_reports(cases, dev_weeks, test_week, board, extra, time.time() - t0, fs_rows)
    save_json("7_root_cause", {"class_counts": cases["root_cause"].value_counts().to_dict(),
                               "device_scope": sorted(MEM.DEVICE_SCOPE), "boards": board, "extra": extra,
                               "decision": decision, "dev_weeks": dev_weeks, "test_week": test_week,
                               "feature_set_rows": fs_rows})
    return decision


def extra_matrix(ext, cases, lookback):
    """Extra-table features over the same mode-C window as the base features (ends GAP days before the ticket)."""
    ends = np.array([F.to_day(x) for x in cases["opened_at"]]) - C.GAP
    return F.feature_matrix(ext, cases["host"].tolist(), ends, lookback - C.GAP)


def feature_sets(ctx, cases, x_c, in_scope, classes, dev_weeks, test_week, lookback):
    """Do the extra Orion tables help name the root cause of a predicted incident?

    Only incident devices have these tables locally, and every root-cause case IS an incident, so restricting
    to cases with extra data compares feature sets on identical rows with no incident-vs-control leak.
    """
    ctx.log("    feature sets: base telemetry vs + extra Orion tables (mode C, device causes)")
    ext = F.extra_store()
    xe, cov = extra_matrix(ext, cases, lookback)
    rows_ok = in_scope & (cov >= 1)
    cs, xb, xe = cases[rows_ok].reset_index(drop=True), x_c[rows_ok], xe[rows_ok]
    metric_of = np.array([c.rsplit("_", 1)[0] for c in C.EXTRA_FEATURE_COLS])
    sets = {"Base (15 metrics, current)": xb, "Base + all extra tables": np.hstack([xb, xe]),
            "Extra tables only": xe}
    for g, ms in C.EXTRA_GROUPS.items():
        sets[f"Base + {g}"] = np.hstack([xb, xe[:, np.isin(metric_of, ms)]])
    weeks = cs["week"].to_numpy()
    splits = [((weeks != w) & np.isin(weeks, dev_weeks), weeks == w) for w in dev_weeks]
    final = (np.isin(weeks, dev_weeks), weeks == test_week)
    out = []
    for name, x in sets.items():
        for cfg in FS_PANEL:
            label = MEM.build_method(cfg, classes).name if cfg["kind"] != "tel_classifier" else cfg["family"]
            if cfg["kind"] == "retrieval":
                label += f" | k={cfg['k']} | {cfg['weighting']}"
            per = []
            for a, b in splits + [final]:
                ym, yq = cs.loc[a, "root_cause"].to_numpy(), cs.loc[b, "root_cause"].to_numpy()
                sc = method_scores(cfg, "Cd", cs[a], x[a], cs[b], x[b], classes)
                per.append((sc, yq, class_prior(ym, classes)))
            for lam in [0.0] + LAMBDAS:
                if cfg.get("family") == BASE_LABEL and lam:
                    continue
                ms = [metrics((1 - lam) * sc + lam * pr, yq, classes) for sc, yq, pr in per]
                dev_m, test_m = ms[:-1], ms[-1]
                out.append({"feature_set": name, "label": label + (f" | prior λ={lam}" if lam else ""),
                            "cfg": {**cfg, **({"prior_blend": lam} if lam else {})},
                            **{f"dev_{k}": float(np.mean([m[k] for m in dev_m])) for k in ("acc1", "acc3", "macro_f1")},
                            "dev_fold_f1": [m["macro_f1"] for m in dev_m],
                            **{f"test_{k}": test_m[k] for k in ("acc1", "acc3", "macro_f1")}})
        ctx.log(f"      {name}: {len(FS_PANEL)} methods x prior blends done")
    base_row = next(r for r in out if r["feature_set"].startswith("Base (") and r["label"] == BASE_LABEL)
    best = {}
    for name in sets:
        best[name] = floor_pick([r for r in out if r["feature_set"] == name], base_row)[0]
    b0 = best["Base (15 metrics, current)"]
    contenders = [r for n, r in best.items() if r and n != "Base (15 metrics, current)" and n != "Extra tables only"]
    top = max(contenders, key=lambda r: r["dev_macro_f1"]) if contenders else None
    every = (top is not None and b0 is not None
             and all(a > b for a, b in zip(top["dev_fold_f1"], b0["dev_fold_f1"])))
    gain = top["dev_macro_f1"] - b0["dev_macro_f1"] if top and b0 else None
    # Adopt extras only if they win on EVERY development week AND by a margin larger than week-to-week noise.
    wins = every and gain >= MIN_GAIN
    adopt = []
    if wins:
        name = top["feature_set"]
        adopt = list(C.EXTRA_GROUPS) if name == "Base + all extra tables" else [name.replace("Base + ", "")]
    summary = {"n_cases": int(len(cs)), "n_cases_all": int(in_scope.sum()),
               "baseline": {k: base_row[k] for k in base_row if k.startswith(("dev_", "test_"))},
               "best_per_set": {n: (None if r is None else {k: r[k] for k in r if k != "cfg"}) for n, r in best.items()},
               "adopt": adopt, "winner_cfg": top["cfg"] if wins else None,
               "winner": top["feature_set"] + " | " + top["label"] if top else None, "wins_every_week": bool(every),
               "gain": gain}
    ctx.log(f"      base best dev F1 {b0['dev_macro_f1'] if b0 else float('nan'):.3f} | best with extras "
            f"{top['dev_macro_f1'] if top else float('nan'):.3f} ({summary['winner']}) -> "
            f"{'ADOPT ' + ', '.join(adopt) if adopt else 'keep base features'}")
    return out, summary


def family_best(rows):
    out = {}
    for r in rows:
        if r["family"] not in out:
            out[r["family"]] = r
    return list(out.values())


def write_reports(cases, dev_weeks, test_week, board, extra, secs, fs_rows):
    counts = cases["root_cause"].value_counts()
    base = {m: next(r for r in board[m] if r["label"] == BASE_LABEL) for m in MODES}
    chosen = {m: next(r for r in board[m] if r["label"] == extra[m]["rules"]["chosen"]["label"]) for m in MODES}
    rep = Report("STUDY 7 - ROOT-CAUSE MEMORY (NEW TICKETS AND PREDICTED INCIDENTS)",
                 "When a ticket opens (mode B: text + telemetry) or a device is predicted to fail (mode C: telemetry "
                 "only), which method best names the root cause and finds the past incidents to refer to?",
                 f"{len(cases):,} past incidents on monitored devices with a root cause read from the close notes. "
                 "Memory = earlier incidents, queries = later incidents. Selection: highest mean macro-F1 over "
                 f"week-blocked folds on {', '.join(dev_weeks)} among configurations whose dev acc@1 and acc@3 are at "
                 f"least the baseline's; untouched {test_week} reported once. Mode C uses telemetry ending "
                 "3 days before the ticket (what a prediction would see).")
    rep.h("ROOT CAUSES IN THE MEMORY")
    rep.table([{"c": c, "n": int(n), "s": n / len(cases), "d": "yes" if c in MEM.DEVICE_SCOPE else ""}
               for c, n in counts.items()],
              [("Root cause (what fixed it)", "c", 34, None), ("Incidents", "n", 11, "{:,}"), ("Share", "s", 8, "{:.1%}"),
               ("Device scope", "d", 14, None)])
    rep.para("Device scope = causes a device-health alert can lead to and telemetry can plausibly see before a ticket. "
             "Account/password, user guidance and known-problem tickets leave no trace in PC telemetry.")
    rep.h("METRICS")
    rep.para("macro-F1 (selection): average F1 over root causes, so rare device causes count as much as common ones. "
             "acc@1: top answer correct. acc@3: true cause among the top 3 shown. ref P@5: share of the 5 most similar "
             "past incidents that had the same root cause (quality of the references engineers will read). Every board "
             "includes the class-prior baseline (always the most common cause) as the floor to beat.")
    rep.h("SELECTION RULE - WHY 'MACRO-F1 WITH A TOP-3 FLOOR'")
    rep.para("The previous rule (pure macro-F1) picked a mode-C method whose top-3 list was WORSE than simply listing "
             "the three most common causes. Engineers read the top 3, so a rule that can lose to the trivial list is not "
             "acceptable. Four rules are compared on the same boards; each picks on dev and is reported on the "
             "untouched week:")
    rule_rows = []
    for mode in MODES:
        rule_rows.append({"mode": mode, "rule": "Baseline (class prior)", **{k: base[mode][k] for k in base[mode]}})
        for key, name in RULES.items():
            rule_rows.append({"mode": mode, "rule": name, **extra[mode]["rules"][key]})
    rep.para("Chosen rule, in order: (1) max macro-F1 among configurations whose dev top-1 AND top-3 are at least "
             "the baseline's; (2) if none, max macro-F1 among those whose top-3 is at least the baseline's (the list "
             "engineers read); (3) if none, the highest top-3.")
    rep.table(rule_rows, [("Mode", "mode", 6, None), ("Rule", "rule", 50, None), ("dev F1", "dev_macro_f1", 8, "{:.3f}"),
                          ("dev a@1", "dev_acc1", 8, "{:.1%}"), ("dev a@3", "dev_acc3", 8, "{:.1%}"),
                          ("test F1", "test_macro_f1", 8, "{:.3f}"), ("t a@1", "test_acc1", 7, "{:.1%}"),
                          ("t a@3", "test_acc3", 7, "{:.1%}")])
    rep.para("Max acc@1 / acc@3 alone collapse toward the most common causes (low macro-F1: rare device causes are "
             "never named). Pure macro-F1 names rare causes but can lose the top-3 list. The chosen rule keeps the "
             "rare-cause gain only where the top-3 list is at least as useful as the trivial one.")
    rep.h("PRIOR BLENDING (modes C and Cd) - BEST CONFIGURATION PER λ")
    rep.para("scores' = (1-λ)·method scores + λ·class frequencies in the memory. λ=0 is the raw method. 'pass' = "
             "configurations meeting the top-3 floor on dev.")
    lam_rows = []
    for mode in ("C", "Cd"):
        b = base[mode]
        for lam in [0.0] + LAMBDAS:
            rs = [r for r in board[mode] if r["label"] != BASE_LABEL and r["cfg"].get("prior_blend", 0.0) == lam]
            ok = [r for r in rs if r["dev_acc1"] >= b["dev_acc1"] - 1e-9 and r["dev_acc3"] >= b["dev_acc3"] - 1e-9]
            top = max(ok or rs, key=lambda r: r["dev_macro_f1"])
            lam_rows.append({"mode": mode, "lam": lam, "n": len(rs), "ok": len(ok), **top})
    rep.table(lam_rows, [("Mode", "mode", 6, None), ("λ", "lam", 5, "{:.1f}"), ("configs", "n", 8, "{}"),
                         ("pass", "ok", 6, "{}"), ("dev F1", "dev_macro_f1", 8, "{:.3f}"), ("dev a@3", "dev_acc3", 8, "{:.1%}"),
                         ("test F1", "test_macro_f1", 8, "{:.3f}"), ("t a@1", "test_acc1", 7, "{:.1%}"),
                         ("t a@3", "test_acc3", 7, "{:.1%}"), ("best configuration", "label", 60, None)])
    rep.para(f"Why blending: {WHY['prior']}")
    for mode, title in MODES.items():
        rows = board[mode]
        rep.h(f"{title}: BEST CONFIGURATION PER METHOD FAMILY")
        rep.table(family_best(rows), [("Family", "family", 46, None), ("dev F1", "dev_macro_f1", 8, "{:.3f}"),
                                      ("dev acc1", "dev_acc1", 9, "{:.1%}"), ("test F1", "test_macro_f1", 9, "{:.3f}"),
                                      ("test acc1", "test_acc1", 10, "{:.1%}"), ("acc3", "test_acc3", 7, "{:.1%}"),
                                      ("ref P@5", "test_ref_p5", 9, "{:.1%}")])
        rep.para("Columns after 'dev acc1' are on the untouched week.")
        best = chosen[mode]
        rep.add("")
        if extra[mode]["constraint_met"] != "top-1 and top-3 >= baseline":
            rep.para(f"NOTE: floor level used - {extra[mode]['constraint_met']}.")
        rep.para(f"WINNER: {best['label']} - dev macro-F1 {best['dev_macro_f1']:.3f}, dev acc@3 {best['dev_acc3']:.1%} "
                 f"(baseline {base[mode]['dev_acc3']:.1%}); untouched week: acc@1 "
                 f"{best['test_acc1']:.1%}, acc@3 {best['test_acc3']:.1%}, macro-F1 {best['test_macro_f1']:.3f} "
                 f"(baseline: acc@1 {base[mode]['test_acc1']:.1%}, acc@3 {base[mode]['test_acc3']:.1%}, "
                 f"macro-F1 {base[mode]['test_macro_f1']:.3f}).")
        if "reference_method" in extra.get(mode, {}):
            rep.para(f"The winner is a classifier, so reference incidents are picked with the best retrieval method by "
                     f"reference quality: {extra[mode]['reference_method']} (dev ref P@5 {extra[mode]['reference_p5']:.1%}).")
        rep.para(f"Why this kind of method: {WHY[best['cfg']['kind']]}"
                 + (f" {WHY['prior']}" if best["cfg"].get("prior_blend") else ""))
        rep.h("PER-ROOT-CAUSE RESULTS OF THE WINNER (untouched week)")
        rep.table(extra[mode]["per_class"], [("Root cause", "root_cause", 34, None), ("precision", "precision", 11, "{:.1%}"),
                                             ("recall", "recall", 9, "{:.1%}"), ("F1", "f1", 7, "{:.2f}"),
                                             ("support", "support", 9, "{}")])
    fs = extra["feature_sets"]
    rep.h("EXTRA ORION TABLES - DO THEY HELP NAME THE ROOT CAUSE? (mode C, device causes)")
    rep.para(f"Locally the 13 extra Orion tables exist only for devices that filed a ticket, so they can never be "
             f"used to tell incident devices from healthy ones (that would learn 'has battery data = incident'). Every "
             f"root-cause case IS an incident device, so here they can be tested fairly: all feature sets are scored on "
             f"the SAME {fs['n_cases']:,} cases (of {fs['n_cases_all']:,} device-cause cases) that have extra-table "
             f"data, with {len(FS_PANEL) - 1} methods x prior blends each and the same selection rule.")
    fs_tab = [{"set": n, **(r or {})} for n, r in fs["best_per_set"].items()]
    fs_tab.append({"set": "Baseline (class prior)", **fs["baseline"]})
    rep.table(fs_tab, [("Feature set", "set", 36, None), ("dev F1", "dev_macro_f1", 8, "{:.3f}"),
                       ("dev a@3", "dev_acc3", 8, "{:.1%}"), ("test F1", "test_macro_f1", 8, "{:.3f}"),
                       ("t a@1", "test_acc1", 7, "{:.1%}"), ("t a@3", "test_acc3", 7, "{:.1%}"),
                       ("best method", "label", 50, None)])
    rep.para(f"Decision rule: adopt extra tables only if the best extra-table set beats the best base set on EVERY "
             f"development week AND by at least {MIN_GAIN} macro-F1 on average (smaller gains are within "
             "week-to-week noise at this sample size).")
    b0 = fs["best_per_set"].get("Base (15 metrics, current)") or {}
    rep.para(f"RESULT: {'ADOPTED - ' + ', '.join(fs['adopt']) if fs['adopt'] else 'base features kept'} "
             f"(best with extras: {fs['winner']}; wins every dev week: {fs['wins_every_week']}; mean gain "
             f"{fs['gain']:+.3f} vs required +{MIN_GAIN}; base best dev F1 "
             f"{b0.get('dev_macro_f1', float('nan')):.3f}).")
    rep.h("HONEST READING")
    c, cd, b = chosen["C"], chosen["Cd"], chosen["B"]
    rep.para(f"New ticket (mode B): {b['test_acc1']:.1%} right at the first answer, {b['test_acc3']:.1%} within the top 3 "
             f"(baseline {base['B']['test_acc1']:.1%} / {base['B']['test_acc3']:.1%}). Ticket text carries most of the signal.")
    rep.para(f"Predicted incident over ALL causes: {c['test_acc1']:.1%} vs baseline {base['C']['test_acc1']:.1%} - "
             "telemetry cannot tell an account problem from a device problem, so this setting is not used.")
    rep.para(f"Predicted incident over DEVICE causes (used for alerts): {cd['test_acc1']:.1%} at the first answer, "
             f"{cd['test_acc3']:.1%} within the top 3, macro-F1 {cd['test_macro_f1']:.3f}, vs baseline "
             f"{base['Cd']['test_acc1']:.1%} / {base['Cd']['test_acc3']:.1%} / {base['Cd']['test_macro_f1']:.3f}. Show the "
             "top-3 causes with their reference incidents as a starting point for the engineer, not as a verdict.")
    rep.para(f"Runtime {secs / 60:.1f} min. Every configuration is listed in 7_root_cause_detailed.txt.")
    rep.write("7_root_cause")

    det = Report("STUDY 7 - ROOT-CAUSE MEMORY - EVERY CONFIGURATION", "Full record.",
                 "dev = mean over week-blocked folds (used to choose); test = untouched week (reported only).")
    for mode, title in MODES.items():
        det.h(f"{title} ({len(board[mode])} configurations, ranked by dev macro-F1)")
        for i, r in enumerate(board[mode], 1):
            det.add(f"  #{i:<4} devF1 {r['dev_macro_f1']:.3f} devAcc1 {r['dev_acc1']:.3f} | testF1 "
                    f"{r['test_macro_f1']:.3f} acc1 {r['test_acc1']:.3f} acc3 {r['test_acc3']:.3f}"
                    + (f" refP5 {r['test_ref_p5']:.3f}" if r.get("test_ref_p5") is not None else "")
                    + f" | {r['label']}")
    det.h(f"EXTRA-TABLE FEATURE SETS, MODE Cd ({len(fs_rows)} configurations, ranked by dev macro-F1)")
    for i, r in enumerate(sorted(fs_rows, key=lambda r: -r["dev_macro_f1"]), 1):
        det.add(f"  #{i:<4} devF1 {r['dev_macro_f1']:.3f} devAcc3 {r['dev_acc3']:.3f} | testF1 {r['test_macro_f1']:.3f} "
                f"acc1 {r['test_acc1']:.3f} acc3 {r['test_acc3']:.3f} | {r['feature_set']} | {r['label']}")
    det.write("7_root_cause", "detailed")
