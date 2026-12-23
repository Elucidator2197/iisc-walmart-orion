#!/usr/bin/env python3
"""Model selection register: docs/thesis/MODEL_SELECTION_REGISTER.md + .json, built from saved files only.

Reads the archived tuning runs (outputs/tuning/runs/2026-10-10 = 10 Oct final retune, outputs/tuning/runs/2026-10-12 =
v4), the saved research reports (outputs/thesis/results_pre_v4/ = before v4, outputs/thesis/results/ = v4), saved
selection JSONs, logs and code constants. Fits nothing, queries nothing. Anything not saved is marked NOT FOUND.
Ends with a scan of the output for hostnames, serial numbers and ticket numbers (counts only).
Usage: python3 scripts/build_selection_register.py
"""

import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orion_ew.common import config as C  # noqa: E402

NF = "NOT FOUND"
RUNS = {"10 Oct": ROOT / "outputs/tuning/runs/2026-10-10", "v4": ROOT / "outputs/tuning/runs/2026-10-12"}
RES = {"10 Oct": C.THESIS_OUT / "results_pre_v4", "v4": C.THESIS_OUT / "results"}
OUT_MD = ROOT / "docs/thesis/MODEL_SELECTION_REGISTER.md"
OUT_JSON = ROOT / "docs/thesis/MODEL_SELECTION_REGISTER.json"
READ = []


# ----------------------------------------------------------------------------------------------- reading helpers
def _note(p):
    r = str(Path(p).relative_to(ROOT))
    if r not in READ:
        READ.append(r)


def rj(p):
    p = Path(p)
    if not p.exists():
        return None
    _note(p)
    return json.loads(p.read_text())


def rt(p):
    p = Path(p)
    if not p.exists():
        return None
    _note(p)
    return p.read_text(errors="ignore")


def study(run, name):
    return rj(RUNS[run] / f"{name}_results.json")


def qp(run, name):
    """QUESTION / PROTOCOL lines of a study summary, verbatim."""
    t = rt(RUNS[run] / f"{name}_summary.txt") or ""
    get = lambda k: next((ln.split(":", 1)[1].strip() for ln in t.splitlines() if ln.startswith(k)), NF)  # noqa: E731
    return {"question": get("QUESTION"), "protocol": get("PROTOCOL"), "generated": get("Generated")}


def block(text, start):
    """Lines of a summary .txt from the heading `start` to the next heading (a line underlined with - or =)."""
    if not text:
        return NF
    lines, out, on = text.splitlines(), [], False
    for i, ln in enumerate(lines):
        under = i + 1 < len(lines) and lines[i + 1].strip() and set(lines[i + 1].strip()) <= {"-", "="}
        if ln.strip().startswith(start):
            on = True
            continue
        if on and under and ln.strip():
            break
        if on and not (ln.strip() and set(ln.strip()) <= {"-", "="}):
            out.append(ln)
    return "\n".join(out).strip() or NF


def md_section(path, heading, keep_heading=False):
    """A markdown section (heading line containing `heading`) up to the next heading of the same or higher level."""
    t = rt(path)
    if t is None:
        return NF
    lines = t.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("#") and heading in ln:
            lvl = len(ln) - len(ln.lstrip("#"))
            out = [ln] if keep_heading else []
            for nxt in lines[i + 1:]:
                if nxt.startswith("#") and (len(nxt) - len(nxt.lstrip("#")) <= lvl or lvl == 1):   # title: intro only
                    break
                out.append(nxt)
            return "\n".join(out).strip() or NF
    return NF


def demote(md, by=2):
    return "\n".join(("#" * by + ln) if ln.startswith("#") else ln for ln in md.splitlines())


# ----------------------------------------------------------------------------------------------- formatting
def f(v, n=4):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return NF
    if isinstance(v, (int, np.integer)) and not isinstance(v, bool):
        return f"{v:,}"
    if isinstance(v, (float, np.floating)):
        return f"{v:.{n}f}"
    return str(v)


def pstr(p):
    return ", ".join(f"{k.split('__')[-1]}={v}" for k, v in (p or {}).items()) or "(no hyperparameters)"


def table(rows, cols):
    if not rows:
        return NF
    head = "| " + " | ".join(h for h, _ in cols) + " |\n|" + "---|" * len(cols) + "\n"
    body = "\n".join("| " + " | ".join(str(c(r) if callable(c) else f(r.get(c))) .replace("|", "/") for _, c in cols)
                     + " |" for r in rows)
    return head + body


def _order(v):
    if v is None:
        return (2, 0, "")
    if isinstance(v, bool):
        return (1, 0, str(v))
    if isinstance(v, (int, float)):
        return (0, v, "")
    return (1, 0, json.dumps(v))


def grid_of(dicts):
    """{name: sorted distinct values} over a list of parameter dicts, and the number of combinations."""
    g = {}
    for d in dicts:
        for k, v in (d or {}).items():
            g.setdefault(k, set()).add(json.dumps(v, default=str))
    return {k: sorted((json.loads(x) for x in v), key=_order) for k, v in g.items()}


def grid_text(g):
    return "; ".join(f"`{k.split('__')[-1]}` = {v}" for k, v in g.items()) or "(no hyperparameters)"


def sig(run, name):
    s = study(run, "11_significance")
    if not s:
        return None
    return [x for x in s["studies"] if x["study"] == name]


def sig_table(run, name):
    out = []
    for st in sig(run, name) or []:
        out.append(f"*{st['metric']}; tie-break: {st['tie_break']}*\n\n" + table(st["rows"], [
            ("option", "option"), ("value", "value"), ("diff vs winner", "diff"), ("95% CI low", "ci_low"),
            ("95% CI high", "ci_high"), ("p", "p_value"), ("flag", "flag")]))
    return "\n\n".join(out) or NF


def side(rows):
    """rows = [(item, 10 Oct value, v4 value)] -> table with a 'changed' column."""
    return table([{"item": a, "o": b, "n": c, "ch": "same" if str(b) == str(c) else "changed"} for a, b, c in rows],
                 [("item", "item"), ("10 Oct", "o"), ("v4", "n"), ("", "ch")])


# ----------------------------------------------------------------------------------------------- data counts (v4)
def training_counts():
    """Rows per week and class of the saved v4 training set (the window studies 2, 8, 9, 10 used)."""
    from orion_ew.models import model as M
    p = C.TRAINING_SET
    tr = pd.read_parquet(p)
    _note(p)
    df = M.target_frame(tr[tr["source"] != "feedback"], "hw")[0]
    cls = np.where(df["label_hw"] == 1, "device health", np.where(df["label_any"] == 1, "other ticket", "clean control"))
    ct = pd.crosstab(df["week"], cls)
    return [{"week": w, **{c: int(ct.loc[w, c]) for c in ct.columns}, "total": int(ct.loc[w].sum())} for w in ct.index]


def text_counts():
    """Tickets per week and class for study 3 (v4), from the saved incidents through the study's own dataset function."""
    from orion_ew.labels import labels as L
    from orion_ew.selection.common import ticket_week
    inc = pd.read_parquet(C.INCIDENTS)
    _note(C.INCIDENTS)
    lab, _, y, _ = L.text_dataset(inc)
    wk = ticket_week(lab["opened_at"]).to_numpy()
    ct = pd.crosstab(wk, np.where(y == 1, "hardware fix", "software fix"))
    return [{"week": w, **{c: int(ct.loc[w, c]) for c in ct.columns}} for w in ct.index]


def counts_md(rows):
    return table(rows, [(k, k) for k in rows[0]]) if rows else NF


def counts_10oct():
    """10 Oct training set per week and class, as counted on 11 Oct in docs/full_report/A01 section 5.7 (the 10 Oct
    training set itself was overwritten by v4)."""
    t = rt(ROOT / "docs/full_report/A01_architecture_and_data.md")
    if not t or "### 5.7" not in t:
        return None
    body = t.split("### 5.7", 1)[1].split("\n### ", 1)[0]
    rows = [ln for ln in body.splitlines() if ln.startswith("| 2026-W") or ln.startswith("| Total")]
    out = []
    for ln in rows:
        c = [x.strip() for x in ln.strip("|").split("|")]
        num = lambda s: int(s.replace(",", ""))  # noqa: E731
        out.append({"week": c[0], "device health": num(c[1]), "other ticket": num(c[2]), "clean control": num(c[3]),
                    "total": num(c[4]), "device-health rate": c[5]})
    return out


# ----------------------------------------------------------------------------------------------- tuning studies
REG = {"runs": {k: str(v.relative_to(ROOT)) for k, v in RUNS.items()}, "tasks": {}, "research": {}, "fixed": [],
       "reproducibility": {}}


def sec(md, key, title, data):
    REG["tasks" if not key.startswith("R") else "research"][key] = {"title": title, **data}
    return md


def window_section():
    md = ["## 1. Predictor window (study 1)"]
    data = {}
    for run in RUNS:
        r = study(run, "1_windows")
        if not r:
            md.append(f"### {run}\n{NF}")
            continue
        rows = sorted(r["rows"], key=lambda x: -x["cv_auc"])
        q = qp(run, "1_windows")
        lbs = sorted({x["lookback"] for x in rows})
        mcs = sorted({x["min_coverage"] for x in rows})
        skipped = [f"{lb}d/{mc}d" for lb in lbs for mc in mcs if not any(x["lookback"] == lb and x["min_coverage"] == mc
                                                                         for x in rows)]
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               "- **Candidate family:** one (the untuned default predictor, fixed; only the window varies). Grid: "
               f"`lookback` = {lbs} days x `min_coverage` = {mcs} days = **{len(rows)} combinations** "
               f"(skipped: {', '.join(skipped) or 'none'}; min coverage above the window length).",
               "- **Folds and metric:** 2 week-blocked folds over the selection weeks; mean ROC-AUC.",
               "- **Selection rule:** highest mean CV ROC-AUC (`windows.py`: `rows.sort(key=-cv_auc)`).",
               "- **Locked-week score:** not computed by study 1 (the window is judged on CV only).",
               "", "Rows used and leaderboard (every combination; devices and positives are the selection-week rows):",
               "", table(rows, [("lookback", "lookback"), ("min coverage", "min_coverage"), ("devices", "devices"),
                                ("positives", "positives"),
                                ("fold: test W35 / test W36", lambda x: " / ".join(f(a) for a in x["fold_aucs"])),
                                ("mean CV AUC", "cv_auc"), ("sd", "cv_auc_std"), ("CV AP", "cv_ap")]),
               "", f"- **Winner:** lookback {r['decision']['lookback']}d, min coverage {r['decision']['min_coverage']}d "
               f"(CV AUC {f(rows[0]['cv_auc'])}). **Runner-up:** {rows[1]['lookback']}d / {rows[1]['min_coverage']}d "
               f"(CV AUC {f(rows[1]['cv_auc'])}).",
               f"- **Reason:** it had the highest mean ROC-AUC over the two selection-week folds.",
               "- **Study-11 ties:**", "", sig_table(run, "1_windows"), ""]
        data[run] = {"question": q, "grid": {"lookback": lbs, "min_coverage": mcs}, "combinations": len(rows),
                     "skipped": skipped, "leaderboard": rows, "decision": r["decision"], "runner_up": rows[1],
                     "ties": sig(run, "1_windows")}
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([
        ("winner", o.get("decision"), n.get("decision")),
        ("winner CV AUC", f(o.get("leaderboard", [{}])[0].get("cv_auc")), f(n.get("leaderboard", [{}])[0].get("cv_auc"))),
        ("combinations", o.get("combinations"), n.get("combinations"))]),
        "Changed because the labels (V1), the window rule (V5) and the data cut-off (V3) changed the rows; the grid and "
        "the rule are the same."]
    REG["tasks"]["1_window"] = data
    return "\n".join(md)


def predictor_section():
    md = ["## 2. Predictor algorithm (study 2)"]
    data = {}
    for run in RUNS:
        r = study(run, "2_predictor")
        if not r:
            continue
        q = qp(run, "2_predictor")
        fams = r["families"]
        fam_rows, allc = [], []
        for name, fm in fams.items():
            g = grid_of(c["params"] for c in fm["all_combos"])
            best = fm["all_combos"][0]
            fam_rows.append({"family": name, "grid": grid_text(g), "n": fm["combinations"], "best": pstr(fm["best_params"]),
                             "folds": " / ".join(f(a) for a in best["fold_aucs"]), "cv_auc": fm["cv_auc"],
                             "sd": fm["cv_auc_std"], "test_auc": fm["test_auc"], "test_ap": fm["test_ap"],
                             "seconds": fm.get("seconds")})
            allc += [{"family": name, **c} for c in fm["all_combos"]]
        fam_rows.sort(key=lambda x: -np.nan_to_num(x["cv_auc"], nan=-1))
        allc.sort(key=lambda x: -np.nan_to_num(x["cv_auc"], nan=-1))
        top10 = allc[:10]
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Candidates:** {len(fams)} families, **{sum(x['n'] for x in fam_rows)} combinations** "
               "(grid per family below, exactly as saved in `all_combos`).",
               "- **Folds and metric:** 2 week-blocked folds (train one selection week, score the other); mean ROC-AUC; "
               "the locked week is scored only for each family's CV winner.",
               "- **Selection rule:** highest mean CV ROC-AUC among the built-in families; an optional library "
               "(LightGBM / XGBoost) would replace it only with >= +0.02 on every selection week (`predictor.py`).",
               "", "Grids and leaderboard (best combination per family):", "",
               table(fam_rows, [("family", "family"), ("grid", "grid"), ("combinations", "n"), ("best combination", "best"),
                                ("fold: test W35 / test W36", "folds"), ("mean CV AUC", "cv_auc"), ("sd", "sd"),
                                ("W37 AUC", "test_auc"), ("W37 AP", "test_ap"), ("seconds", "seconds")]),
               "", "Top 10 combinations overall (W37 is scored only for each family's best, so it is not available "
                   "for the others):", "",
               table(top10, [("family", "family"), ("combination", lambda x: pstr(x["params"])),
                             ("fold: test W35 / test W36", lambda x: " / ".join(f(a) for a in x["fold_aucs"])), ("mean CV AUC", "cv_auc"),
                             ("sd", "cv_auc_std"), ("CV AP", "cv_ap")]),
               "", f"- **Winner:** {r['decision']['algorithm']} ({pstr(r['decision']['params'])}), CV AUC "
               f"{f(fams[r['decision']['algorithm']]['cv_auc'])}, W37 {f(fams[r['decision']['algorithm']]['test_auc'])}.",
               f"- **Runner-up combination:** {top10[1]['family']} ({pstr(top10[1]['params'])}), CV AUC "
               f"{f(top10[1]['cv_auc'])}. **Best other family:** {fam_rows[1]['family']} (CV AUC {f(fam_rows[1]['cv_auc'])}).",
               "- **Reason:** it had the highest mean ROC-AUC over the two selection-week folds; the top options are "
               "statistically tied (below), so the tie-break (highest mean) decides.",
               "- **Considered but not run:** " + ("; ".join(f"{t['name']}: {t['status']}" for t in r.get("t25", []))
                                                  or "none recorded") + ".",
               "- **Study-11 ties:**", "", sig_table(run, "2_predictor"), ""]
        data[run] = {"question": q, "families": [{k: v for k, v in x.items()} for x in fam_rows],
                     "grids": {n: grid_of(c["params"] for c in fm["all_combos"]) for n, fm in fams.items()},
                     "top10": top10, "decision": r["decision"], "not_run": r.get("t25"), "ties": sig(run, "2_predictor")}
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([
        ("winner", o.get("decision", {}).get("algorithm"), n.get("decision", {}).get("algorithm")),
        ("winner hyperparameters", pstr(o.get("decision", {}).get("params")), pstr(n.get("decision", {}).get("params"))),
        ("winner CV AUC", f(o.get("families", [{}])[0].get("cv_auc")), f(n.get("families", [{}])[0].get("cv_auc")))]),
        "Same grid and rule; different rows (V1-V5) and window (study 1)."]
    REG["tasks"]["2_predictor"] = data
    return "\n".join(md)


def addon_section(name, num, title, key):
    md = [f"## {num}. {title} (study {num})"]
    data = {}
    for run in RUNS:
        r = study(run, name)
        if not r:
            continue
        q = qp(run, name)
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Candidates:** {len(r['rows'])} feature sets, same predictor and window as production at that point "
               "(no hyperparameter grid).",
               "- **Folds and metric:** W35 -> W36 and W36 -> W35; ROC-AUC (AP and P@25 also saved); W37 scored once.",
               "- **Selection rule:** adopt only if the mean gain is >= +0.02 ROC-AUC AND the set wins on both folds.",
               "", table(r["rows"], [("feature set", "set"), ("W35 -> W36 AUC", "fold0_auc"),
                                     ("W36 -> W35 AUC", "fold1_auc"),
                                     ("mean", "dev_auc"), ("W37 AUC", "test_auc"), ("W37 AP", "test_ap"),
                                     ("W37 P@25", "test_p25")]),
               "", f"- **Gain:** {f(r['gain'])}; wins both folds: {r['wins_both_weeks']}; W37 difference 95% CI "
               f"{[f(x) for x in r.get('test_auc_diff_ci', [])]}.",
               f"- **Decision:** {r['decision']}. **Reason:** "
               + ("the gain met +0.02 and won both folds." if list(r["decision"].values())[0] else
                  f"the gain ({f(r['gain'])}) is below the +0.02 bar" + ("" if r["wins_both_weeks"] else
                                                                         " and it did not win both folds") + "."),
               "- **Study-11 ties:**", "", sig_table(run, name), ""]
        data[run] = {"question": q, "rows": r["rows"], "gain": r["gain"], "wins_both": r["wins_both_weeks"],
                     "decision": r["decision"], "test_diff_ci": r.get("test_auc_diff_ci"), "ties": sig(run, name)}
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([("decision", o.get("decision"), n.get("decision")),
                                     ("gain", f(o.get("gain")), f(n.get("gain"))),
                                     ("wins both folds", o.get("wins_both"), n.get("wins_both"))])]
    REG["tasks"][key] = data
    return "\n".join(md)


def calibration_section():
    md = ["## 8. Calibration and tier rule (study 8)"]
    data = {}
    for run in RUNS:
        r = study(run, "8_calibration")
        if not r:
            continue
        q = qp(run, "8_calibration")
        cal = r["calibration"]
        chosen = r["decision"]["method"]
        pairs = sorted(r["pairs"], key=lambda x: (x["dev_shortfall"], -x["dev_flagged"]))
        on_chosen = [p for p in pairs if p["cal"] == chosen]
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Candidates:** {len(cal)} calibration methods x {len({p['cut'] for p in r['pairs']})} cut-off rules "
               f"= **{len(r['pairs'])} pairs** (no further hyperparameters).",
               "- **Folds and metric:** outer folds = each selection week predicted by a model trained on the other; "
               "inner 5-fold OOF fits the calibrator. Q1 Brier score; Q2 mean precision shortfall of the tiers.",
               "- **Selection rule:** Q1 lowest mean Brier, methods within 1% of the best count as tied and the simplest "
               "wins (order none, platt, logit, beta, histogram, isotonic, cv_sigmoid, cv_isotonic). Q2 lowest mean "
               "shortfall; ties within 0.01 broken by more devices flagged.",
               "", "Q1 leaderboard:", "",
               table(sorted(cal, key=lambda x: x["dev_brier"]), [
                   ("method", "method"), ("Brier: test W35 / test W36",
                                          lambda x: " / ".join(f(a) for a in x.get("dev_fold_brier", []))),
                   ("mean Brier", "dev_brier"), ("mean ECE", "dev_ece"), ("W37 Brier", "test_brier"),
                   ("W37 ECE", "test_ece")]),
               "", f"Q2 on the chosen calibration ({chosen}):", "",
               table(on_chosen, [("cut-off rule", "cut_name"), ("dev shortfall", "dev_shortfall"),
                                 ("dev flagged", "dev_flagged"), ("W37 shortfall", "test_shortfall"),
                                 ("W37 flagged", "test_flagged")]),
               "", "Top 10 pairs overall:", "",
               table(pairs[:10], [("calibration", "cal_name"), ("cut-off rule", "cut_name"),
                                  ("dev shortfall", "dev_shortfall"), ("dev flagged", "dev_flagged"),
                                  ("W37 shortfall", "test_shortfall"), ("W37 flagged", "test_flagged")]),
               "", f"- **Winner:** calibration `{chosen}`, tier rule `{r['decision']['tiers']}`.",
               "- **Reason:** lowest Brier within the 1% tie band (simplest method wins), then the tier rule with the "
               "lowest shortfall. Production tiers are now alert budgets (P2), so the tier rule only matters for reports.",
               "- **Study-11 ties:**", "", sig_table(run, "8_calibration"), ""]
        data[run] = {"question": q, "calibration": cal, "pairs_top10": pairs[:10], "decision": r["decision"],
                     "ties": sig(run, "8_calibration")}
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([("decision", o.get("decision"), n.get("decision"))])]
    REG["tasks"]["8_calibration"] = data
    return "\n".join(md)


def text_section(counts):
    md = ["## 3. Text model (study 3)"]
    data = {}
    for run in RUNS:
        r = study(run, "3_text")
        if not r:
            continue
        q = qp(run, "3_text")
        fams, allc, frs = r["families"], [], []
        for name, fm in fams.items():
            g = grid_of(c["params"] for c in fm["all_combos"])
            frs.append({"family": name, "grid": grid_text(g), "n": fm["combinations"], "best": pstr(fm["best_params"]),
                        "cv_auc": fm["cv_auc"], "sd": fm["cv_auc_std"], "cv_f1": fm["cv_f1"],
                        "held": fm["unseen_template_auc"], "held_f1": fm["unseen_template_f1"], "sec": fm.get("seconds")})
            allc += [{"family": name, **c} for c in fm["all_combos"]]
        frs.sort(key=lambda x: -x["cv_auc"])
        allc.sort(key=lambda x: -x["cv_auc"])
        held = "W37 tickets on templates unseen in the selection weeks" if run == "v4" else \
            "the 20% of templates held out (all weeks; pre-V3 protocol)"
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Rows:** selection tickets {f(r.get('selection_tickets'))}; templates {f(r.get('n_templates'))}; "
               f"held-out tickets {f(r.get('locked_unseen_template_tickets'))}."
               + ("" if run != "v4" else " Per week and class (recomputed from the saved incidents with the study's "
                                         "own dataset function; nothing fitted):"),
               "" if run != "v4" else counts_md(counts),
               f"- **Candidates:** {len(fams)} families, **{sum(x['n'] for x in frs)} combinations** (TF-IDF grid x "
               "classifier grid, as saved).",
               "- **Folds and metric:** see protocol; mean ROC-AUC on unseen templates. Per-fold scores were not saved "
               f"(only mean and sd): fold scores {NF}. Held-out score = {held}.",
               "- **Selection rule:** highest mean CV ROC-AUC.",
               "", table(frs, [("family", "family"), ("grid", "grid"), ("combinations", "n"), ("best combination", "best"),
                               ("mean CV AUC", "cv_auc"), ("sd", "sd"), ("CV macro-F1", "cv_f1"),
                               ("held-out AUC", "held"), ("held-out F1", "held_f1"), ("seconds", "sec")]),
               "", "Top 10 combinations overall:", "",
               table(allc[:10], [("family", "family"), ("combination", lambda x: pstr(x["params"])),
                                 ("mean CV AUC", "cv_auc"), ("sd", "cv_auc_std"), ("CV macro-F1", "cv_f1")]),
               "", f"- **Winner:** {r['decision']['algorithm']} ({pstr(r['decision']['params'])}); random-split AUC "
               f"{f(r.get('random_split_auc'))} (memorisation gap reference).",
               f"- **Runner-up:** {allc[1]['family']} ({pstr(allc[1]['params'])}), CV AUC {f(allc[1]['cv_auc'])}.",
               "- **Reason:** highest mean ROC-AUC on templates the training fold never saw.",
               "- **Study-11 ties:**", "", sig_table(run, "3_text"), ""]
        data[run] = {"question": q, "families": frs, "top10": allc[:10], "decision": r["decision"],
                     "random_split_auc": r.get("random_split_auc"), "ties": sig(run, "3_text"),
                     "rows": {k: r.get(k) for k in ("selection_tickets", "n_templates", "locked_unseen_template_tickets")}}
    data["v4"]["rows_per_week"] = counts
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([
        ("winner", f"{o['decision']['algorithm']} ({pstr(o['decision']['params'])})",
         f"{n['decision']['algorithm']} ({pstr(n['decision']['params'])})"),
        ("held-out AUC of winner", f(o["families"][0]["held"]), f(n["families"][0]["held"]))]),
        "The protocol changed (V3): 10 Oct used 3-fold GroupKFold by template over all weeks; v4 uses W35 <-> W36 "
        "folds and scores W37 unseen templates once."]
    REG["tasks"]["3_text"] = data
    return "\n".join(md)


def fusion_section():
    md = ["## 5. Text + telemetry fusion (study 5)"]
    data = {}
    for run in RUNS:
        r = study(run, "5_fusion")
        if not r:
            continue
        q = qp(run, "5_fusion")
        lb = r["leaderboard"]
        per = r["per_fold"]
        rows = [{**x, "folds": f"{len(per.get(x['method'], {}).get('auc', []))} folds, min "
                 f"{f(min(per[x['method']]['auc'])) if x['method'] in per else NF}, max "
                 f"{f(max(per[x['method']]['auc'])) if x['method'] in per else NF}"} for x in lb]
        wc = r.get("weight_curve", [])
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Rows:** {f(r['signals'].get('n_tickets'))} tickets on {f(r['signals'].get('n_devices'))} devices, "
               f"hardware share {f(r['signals'].get('hardware_share'), 3)}. Per week and class: {NF} (not saved).",
               f"- **Candidates:** {len(lb)} fusion methods (no grid except the weight sweep: `w_text` = "
               f"{[x['w_text'] for x in wc]}; sensitivity ±{[s['change'] for s in r.get('sensitivity', [])]}).",
               "- **Folds and metric:** 5 x 5 repeated CV grouped by device (25 folds); ROC-AUC. No locked-week score "
               "(the study is CV only); a template-held-out stress test is reported separately.",
               "- **Selection rule:** one-standard-error: among methods within one SE of the best mean AUC, the simplest "
               "(lowest complexity) wins.",
               "", table(rows, [("method", "method"), ("complexity", "complexity"), ("folds (min/max AUC)", "folds"),
                                ("mean AUC", "auc"), ("SE", "auc_se"), ("sd", "auc_std"), ("AP", "ap"), ("Brier", "brier")]),
               "", f"- **Winner:** {r['decision']['method']}. Stress-test choice: {r.get('stress_test_choice', NF)}.",
               f"- **Signals alone:** text AUC {f(r['signals'].get('text_auc'))}, telemetry AUC "
               f"{f(r['signals'].get('telemetry_auc'))} (Spearman {f(r['signals'].get('spearman'), 3)}).",
               "- **Reason:** the simplest method within one standard error of the best is text only; adding telemetry "
               "does not beat text by more than the noise.",
               "- **Study-11 ties:**", "", sig_table(run, "5_fusion"), ""]
        data[run] = {"question": q, "signals": r["signals"], "leaderboard": lb, "decision": r["decision"],
                     "stress_test_choice": r.get("stress_test_choice"), "ties": sig(run, "5_fusion")}
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([("decision", o.get("decision", {}).get("method"), n.get("decision", {}).get("method")),
                                     ("tickets", o.get("signals", {}).get("n_tickets"), n.get("signals", {}).get("n_tickets"))]),
           "v4 (V3) uses selection-week tickets only and a selection-week telemetry predictor."]
    REG["tasks"]["5_fusion"] = data
    return "\n".join(md)


def cfg_params(c):
    c = dict(c or {})
    c.pop("kind", None)
    return c


def root_cause_section():
    md = ["## 7. Root-cause memory, modes B and C, incl. extra tables (study 7)"]
    data = {}
    titles = {"B": "Mode B: new ticket (text + telemetry)", "C": "Mode C: predicted incident, all causes (telemetry)",
              "Cd": "Mode Cd: predicted incident, device causes (telemetry; production mode C)"}
    for run in RUNS:
        r = study(run, "7_root_cause")
        if not r:
            continue
        q = qp(run, "7_root_cause")
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Rows (class counts, as saved):** {r.get('class_counts')}. Per week: {NF} (not saved).",
               "- **Folds and metric:** 2 week-blocked selection folds; mean macro-F1 (acc@1, acc@3 also saved); W37 "
               "scored once.",
               "- **Selection rule:** max mean macro-F1 among configurations whose acc@1 AND acc@3 are at least the "
               "class-prior baseline's (floor); if none, the top-3 floor only; else max acc@3. Extra tables adopted only "
               "if they win every selection fold AND gain >= +0.02 macro-F1."]
        d = {"question": q, "class_counts": r.get("class_counts"), "modes": {}}
        for mode, board in r["boards"].items():
            fam = {}
            for x in board:
                fam.setdefault(x["family"], []).append(x)
            frs = []
            for name, xs in fam.items():
                g = grid_of(cfg_params(x["cfg"]) for x in xs)
                b = max(xs, key=lambda x: x["dev_macro_f1"])
                frs.append({"family": name, "grid": grid_text({k: v for k, v in g.items()}), "n": len(xs),
                            "best": b["label"], "folds": " / ".join(f(a) for a in b.get("dev_fold_f1", [])),
                            "f1": b["dev_macro_f1"], "acc1": b["dev_acc1"], "acc3": b["dev_acc3"],
                            "t_f1": b["test_macro_f1"], "t1": b["test_acc1"], "t3": b["test_acc3"]})
            frs.sort(key=lambda x: -x["f1"])
            top = sorted(board, key=lambda x: -x["dev_macro_f1"])[:10]
            ex = r["extra"].get(mode, {})
            rules = ex.get("rules", {})
            md += [f"#### {titles.get(mode, mode)}: {len(board)} configurations in {len(fam)} families", "",
                   table(frs, [("family", "family"), ("grid", "grid"), ("configs", "n"), ("best", "best"),
                               ("fold macro-F1", "folds"), ("mean macro-F1", "f1"), ("acc@1", "acc1"), ("acc@3", "acc3"),
                               ("W37 macro-F1", "t_f1"), ("W37 acc@1", "t1"), ("W37 acc@3", "t3")]),
                   "", "Top 10 by mean macro-F1 (before the floor):", "",
                   table(top, [("configuration", "label"), ("fold macro-F1", lambda x: " / ".join(
                       f(a) for a in x.get("dev_fold_f1", []))), ("mean macro-F1", "dev_macro_f1"), ("acc@1", "dev_acc1"),
                       ("acc@3", "dev_acc3"), ("W37 macro-F1", "test_macro_f1")]),
                   "", "Choice under each rule (the chosen rule is 'chosen'):", "",
                   table([{"rule": k, **v} for k, v in rules.items()],
                         [("rule", "rule"), ("configuration", "label"), ("mean macro-F1", "dev_macro_f1"),
                          ("acc@1", "dev_acc1"), ("acc@3", "dev_acc3"), ("W37 macro-F1", "test_macro_f1"),
                          ("W37 acc@1", "test_acc1"), ("W37 acc@3", "test_acc3")]),
                   "", f"Floor met: {ex.get('constraint_met', NF)}. Chosen: **{ex.get('chosen', NF)}**.", ""]
            d["modes"][mode] = {"families": frs, "top10": top, "rules": rules, "chosen": ex.get("chosen"),
                                "constraint": ex.get("constraint_met")}
        fs = r["extra"].get("feature_sets", {})
        if fs:
            bps = [{"set": k, **(v or {})} for k, v in fs.get("best_per_set", {}).items()]
            md += ["#### Extra Orion tables (mode Cd, identical incident rows)",
                   f"{f(fs.get('n_cases'))} cases with every table ({f(fs.get('n_cases_all'))} in scope).", "",
                   table(bps, [("feature set", "set"), ("best method", "label"),
                               ("fold macro-F1", lambda x: " / ".join(f(a) for a in x.get("dev_fold_f1", []))),
                               ("mean macro-F1", "dev_macro_f1"), ("acc@1", "dev_acc1"), ("acc@3", "dev_acc3"),
                               ("W37 macro-F1", "test_macro_f1")]),
                   "", f"Baseline (class prior): mean macro-F1 {f(fs.get('baseline', {}).get('dev_macro_f1'))}. Winner: "
                   f"{fs.get('winner', NF)}; wins every fold: {fs.get('wins_every_week')}; gain {f(fs.get('gain'))}; "
                   f"adopted: {fs.get('adopt')}.", ""]
            d["extra_tables"] = {"best_per_set": bps, "winner": fs.get("winner"), "gain": fs.get("gain"),
                                 "wins_every_week": fs.get("wins_every_week"), "adopt": fs.get("adopt")}
        md += [f"- **Production decision (as saved):** {json.dumps(r['decision'], default=str)}",
               "- **Reason:** highest macro-F1 among configurations that are at least as good as always listing the "
               "commonest causes (top-1 and top-3).",
               "- **Study-11 ties:**", "", sig_table(run, "7_root_cause"), ""]
        d["decision"], d["ties"] = r["decision"], sig(run, "7_root_cause")
        data[run] = d
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([
        ("mode B chosen", o.get("modes", {}).get("B", {}).get("chosen"), n.get("modes", {}).get("B", {}).get("chosen")),
        ("mode Cd chosen", o.get("modes", {}).get("Cd", {}).get("chosen"), n.get("modes", {}).get("Cd", {}).get("chosen")),
        ("extra tables adopted", o.get("extra_tables", {}).get("adopt"), n.get("extra_tables", {}).get("adopt"))]),
        "Note (THESIS_GAPS_v4 E1): the deployed mode C does not use `extra_groups`; the study-7 winner is a research "
        "result until that is implemented and evaluated."]
    REG["tasks"]["7_root_cause"] = data
    return "\n".join(md)


def kg_section():
    md = ["## 4. Knowledge-graph settings (study 4)"]
    data = {}
    for run in RUNS:
        r = study(run, "4_kg")
        if not r:
            continue
        q = qp(run, "4_kg")
        rows = r["rows"]
        grids = {}
        for m in sorted({x["method"] for x in rows}):
            xs = [x for x in rows if x["method"] == m]
            grids[m] = grid_of({k: x[k] for k in ("symptom_pct", "min_support", "scoring", "k") if x.get(k) not in
                                (None, "-")} for x in xs)
            grids[m]["n"] = len(xs)
        best = {}
        for x in rows:
            best.setdefault(x["method"], x)
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               f"- **Rows:** {f(r['baseline'].get('n_hw'))} W37 device-health tickets. Selection-week counts: {NF}.",
               "- **Candidates:** " + "; ".join(f"`{m}`: {grid_text({k: v for k, v in g.items() if k != 'n'})} "
                                               f"({g['n']} settings)" for m, g in grids.items())
               + f" = **{len(rows)} settings**.",
               "- **Folds and metric:** patterns mined on the selection weeks, scored on held-out selection data; "
               "'combined' = mean of likely-issue and usual-fix accuracy; W37 reported only.",
               "- **Selection rule:** highest selection 'combined', then highest KG-only AUC.",
               "", "Best per method and top 10 overall:", "",
               table(list(best.values()) + rows[:10], [
                   ("method", "method"), ("symptom pct", "symptom_pct"), ("min support", "min_support"),
                   ("scoring", "scoring"), ("k", "k"), ("sel. issue", "dev_issue"), ("sel. fix", "dev_fix"),
                   ("sel. combined", "dev_combined"), ("sel. KG AUC", "dev_kg_auc"), ("W37 issue", "issue_useful"),
                   ("W37 fix", "fix_useful"), ("W37 combined", "combined")]),
               "", f"- **Baselines:** selection {r.get('dev_baseline')}; W37 {r.get('baseline')}.",
               f"- **Winner:** {r['decision']} (the saved decision keeps the `scoring` default even for `cases`).",
               "- **Reason:** highest combined accuracy on the selection data. On W37 the issue part is below the "
               "always-'Hardware Fault' baseline (THESIS_GAPS_v4 E3).",
               "- **Study-11 ties:**", "", sig_table(run, "4_kg"), ""]
        data[run] = {"question": q, "grids": grids, "top10": rows[:10], "baselines": {"dev": r.get("dev_baseline"),
                     "test": r.get("baseline")}, "decision": r["decision"], "ties": sig(run, "4_kg")}
    o, n = data.get("10 Oct", {}), data.get("v4", {})
    md += ["### 10 Oct vs v4", side([("decision", o.get("decision"), n.get("decision"))])]
    REG["tasks"]["4_kg"] = data
    return "\n".join(md)


def final_section():
    md = ["## 6. Final check on the locked week (study 6)"]
    data = {}
    for run in RUNS:
        t = rt(RUNS[run] / "6_final_summary.txt")
        q = qp(run, "6_final")
        md += [f"### {run} run", f"- **Question:** {q['question']}", f"- **Protocol (as saved):** {q['protocol']}",
               "", "```", block(t, "PREVIOUS vs TUNED"), "```", "",
               "Tiers on W37 (as saved):", "", "```", block(t, "RISK TIERS ON THE UNTOUCHED WEEK"), "```", "",
               "- **Selection rule:** none (study 6 reports only; nothing is chosen on W37).", ""]
        data[run] = {"question": q, "previous_vs_tuned": block(t, "PREVIOUS vs TUNED"),
                     "tiers": block(t, "RISK TIERS ON THE UNTOUCHED WEEK")}
    REG["tasks"]["6_final"] = data
    return "\n".join(md)


def significance_section():
    md = ["## 11. Significance and ties (study 11)",
          "Each selection study's top options re-scored on the selection data with 95% bootstrap CIs (paired) and "
          "p-values; 'tied' = CI of the difference to the winner includes 0. Tables are under each task above."]
    data = {}
    for run in RUNS:
        s = study(run, "11_significance")
        q = qp(run, "11_significance")
        if not s:
            continue
        md += [f"### {run} run", f"- **Protocol (as saved):** {q['protocol']}", f"- Bootstrap resamples: {s.get('n_boot')}; "
               f"options per study: {s.get('top')}.", "",
               table([{"study": x["study"], "metric": x["metric"], "rule": x["tie_break"],
                       "winner": next((r["option"] for r in x["rows"] if r["winner"]), NF),
                       "tied": sum(r["flag"] == "tied" for r in x["rows"])} for x in s["studies"]],
                     [("study", "study"), ("metric", "metric"), ("tie rule", "rule"), ("winner", "winner"),
                      ("options tied with it", "tied")]), ""]
        data[run] = s
    REG["tasks"]["11_significance"] = data
    return "\n".join(md)


# ----------------------------------------------------------------------------------------------- research methods
# Where each module referenced below lives after the October 2026 restructure (docs/ARCHITECTURE.md).
MODULE_FILES = {"kg_stats.py": "research/rq3_knowledge_graph/kg_stats.py",
                "log_anomaly.py": "research/rq1_log_anomaly/log_anomaly.py",
                "log_fusion.py": "research/rq2_fusion/log_fusion.py", "logs.py": "src/orion_ew/features/logs.py",
                "metric_anomaly.py": "research/rq2_fusion/metric_anomaly.py",
                "vectordb.py": "src/orion_ew/ticketside/vectordb.py"}
CFG_REF = re.compile(r'_cfg\("(\w+)", "(\w+)"\)')


def yaml_line(name, yaml_file=None, section=None):
    """(file, line number, lines) of `NAME:` in configs/*.yaml - inside `modules: <section>:` when given."""
    files = [ROOT / "configs" / f"{yaml_file}.yaml"] if yaml_file else sorted((ROOT / "configs").glob("*.yaml"))
    for y in files:
        lines = rt(y).splitlines()
        start = 0
        if section:
            start = next((k for k, ln in enumerate(lines) if re.match(rf"^\s{{2}}{re.escape(section)}:", ln)), None)
            if start is None:
                continue
        end = len(lines)
        if section:   # the module section ends at the next 2-space key
            end = next((k for k in range(start + 1, len(lines)) if re.match(r"^\s{2}\S", lines[k])), len(lines))
        for i in range(start, end):
            if re.search(rf"(^\s*|[{{,]\s*){re.escape(name)}:", lines[i]):
                return str(y.relative_to(ROOT)), i + 1, lines
    return None


def locate(rel, pat):
    """(file, line, lines) of a setting: the code line, or - when the constant now comes from configs/*.yaml - the
    YAML line holding its value."""
    lines = rt(ROOT / rel).splitlines()
    i = next((k for k, ln in enumerate(lines, 1) if re.search(pat, ln)), None)
    names = re.findall(r"[A-Z][A-Z0-9_]+", pat.split("=")[0]) if pat.startswith("^") else []
    if i is not None:
        ref = CFG_REF.search(lines[i - 1])
        if ref and names:
            hit = yaml_line(names[0], ref.group(1), ref.group(2))
            if hit:
                return hit
        return rel, i, lines
    if names:
        hit = yaml_line(names[0])
        if hit:
            return hit
    return rel, None, lines


def code_lines(rel, patterns):
    out = []
    for pat in patterns:
        f, i, lines = locate(rel, pat)
        if i is None:
            out.append({"file": rel, "line": None, "code": f"{NF} ({pat})"})
        elif f.startswith("configs/") and CFG_REF.search(rt(ROOT / rel)) and re.search(r",", pat.split("=")[0]):
            # tuple assignment in code (A, B = ...): show every name's YAML line
            names = re.findall(r"[A-Z][A-Z0-9_]+", pat.split("=")[0])
            code_ln = next(ln for ln in rt(ROOT / rel).splitlines() if re.search(pat, ln))
            all_names = re.findall(r"^([A-Z_, 0-9]+)=", code_ln)[0].replace(" ", "").strip(",").split(",")
            ref = CFG_REF.search(code_ln)
            for nm in all_names:
                hit = yaml_line(nm, ref.group(1), ref.group(2)) if ref else yaml_line(nm)
                if hit:
                    out.append({"file": hit[0], "line": hit[1], "code": hit[2][hit[1] - 1].strip()})
        else:
            out.append({"file": f, "line": i, "code": lines[i - 1].strip()})
    return out


def code_md(items):
    return table(items, [("file:line", lambda x: f"{x['file']}:{x['line'] if x['line'] else NF}"),
                         ("setting as written", lambda x: f"`{x['code'][:150]}`")])


def both(path_name, heading):
    return {run: md_section(RES[run] / path_name, heading) for run in RES}


def both_md(path_name, heading, demote_by=2):
    b = both(path_name, heading)
    return "\n\n".join(f"**{run}** (`{(RES[run] / path_name).relative_to(ROOT)}`):\n\n{demote(b[run], demote_by)}"
                       for run in RES), b


def research():
    md = ["# Part B - Research methods"]
    entries = [
        ("R1_drain3", "Drain3 log templates (S1)", "logs.py",
         [r"drain_sim_th", r"^MASKS", r"^LEVELS", r"one miner per event type|TemplateMiner\(config"],
         "Fixed settings, no grid: Drain3 similarity 0.5, depth 4, profiling off, one miner per event type over "
         "unique masked messages. Nothing selected.", [("s1_log_templates.md", "S1 - Log templates")], "-"),
        ("R2_s2_detectors", "S2 log detectors (PCA, Isolation Forest, LOF, Markov, LSTM + 2 rules)", "log_anomaly.py",
         [r"^WIN, SEQ_CAP", r"^LSTM_CFG", r"PCA\(n_components", r"IsolationForest\(", r"LocalOutlierFactor\(",
          r"^SPLITS", r"^THRESHOLD_DAYS", r"^METHOD_NAMES"],
         "Detectors use fixed settings (no grid); F4 thresholds are chosen by max F1 on the selection days "
         "(THRESHOLD_DAYS) and applied to the test days. The LSTM was tuned only in B3 (below).",
         [("s2_log_anomaly.md", "Label: a Critical event 1-3 days later"),
          ("s2_log_anomaly.md", "Label: a device-health ticket 3-9 days later"),
          ("s2_log_anomaly.md", "How the one-line rule is defined"),
          ("s2_log_anomaly.md", "F4b. Window-level precision"),
          ("s2_b3_sections.md", "B3a. LSTM tuning")], "B3 grid"),
        ("R3_b1_detectors", "B1 telemetry detectors (Isolation Forest, PCA, unusual readings, CUSUM)", "metric_anomaly.py",
         [r"^BASE_DAYS, K_CUSUM", r"^DETECTORS", r"IsolationForest\(", r"PCA\(n_components=0.9", r"^CRIT_SELECT",
          r"^OPS", r"^WEIGHTS"],
         "Fixed detector settings, fitted on clean controls only; thresholds (max-F1 and top-5%) chosen on the "
         "selection rows; the optional log + metric fusion weight is swept 0-1 in 0.1 steps.",
         [("b1_anomaly_fusion.md", "Label (a): device-health ticket"), ("b1_anomaly_fusion.md", "Reading")], "-"),
        ("R4_s3_fusion", "S3 early / late fusion (logs + metrics)", "log_fusion.py",
         [r"^MIN_TEMPLATE_DEVICES", r"def variants", r"Late fusion \(mean rank\)", r"ok = np.mean\(v\) >= 0.02"],
         "Variants: metrics only, logs only, early fusion (one model on both), late fusion (mean rank). Same "
         "algorithm and settings as production. Rule: adopt only with mean gain >= +0.02 ROC-AUC and better on both "
         "selection folds.", [("s3_fusion.md", "Adoption (selection folds only")], "-"),
        ("R5_s4_b4_tests", "S4 / B4 statistical tests", "kg_stats.py",
         [r"^FDR, JACCARD", r"stats\.binom\.sf", r"^def bh", r"^def mantel_haenszel", r"mcnemar_test"],
         "Factor screen: one-sided binomial test of each factor's device-health rate against the base rate, "
         "Benjamini-Hochberg FDR control, bundles of co-occurring factors by Jaccard, Mantel-Haenszel adjustment by "
         "hardware model, linked-anomaly risk ratios, exact McNemar for why-chains. S4 minimum support from kg_impact.py.",
         [("b4_kg_stats.md", "1. Factor screen"), ("b4_kg_stats.md", "4. Why-chain accuracy")], "-"),
        ("R6_s5_retrieval", "S5 embeddings vs TF-IDF retrieval", "vectordb.py",
         [r"^COLLECTION, MODEL", r"^KS, TOP, N_QUERIES", r"^SELECTION_WEEKS, TEST_WEEK"],
         "Candidates: sentence embeddings (all-MiniLM-L6-v2) vs TF-IDF cosine; chosen on W35/W36 by MRR; the "
         "product keeps TF-IDF when the CI of the difference includes 0.",
         [("grouping.md", "Retrieval of prior similar incidents"), ("retrieval.md", "Paired comparisons")], "-"),
        ("R7_grouping", "S5 / B5 grouping threshold and F8 curve", "vectordb.py",
         [r"^WINDOW_DAYS, THRESHOLDS", r"^SWEEP", r"^CHOSEN"],
         "Leader clustering in time order within a 3-day window; threshold chosen on W35/W36 among 0.80-0.95 "
         "(B5 adds same team + same CI class and drops templated tickets); F8 sweeps 0.60-0.975 for the report only.",
         [("grouping_duplicates.md", "Threshold choice"), ("grouping_threshold.md", "Selection weeks")], "-"),
    ]
    for key, title, mod, pats, rule, sections, _ in entries:
        items = code_lines(MODULE_FILES[mod], pats)
        if key == "R5_s4_b4_tests":
            items += code_lines("research/rq3_knowledge_graph/kg_impact.py", [r"^MIN_SUPPORT", r"^FAMILIES"])
        if key == "R7_grouping":
            items += code_lines("src/orion_ew/ticketside/duplicates.py", [r"^THRESHOLDS", r"^TEMPLATE_N", r"^DEFAULT_T"])
        if key == "R2_s2_detectors":
            items += code_lines("research/rq1_log_anomaly/log_lstm_grid.py", [r"^GRID", r"^DEFAULT", r"^N_TRAIN"])
        md += [f"## {key.split('_')[0]}. {title}", "- **Settings in code:**", "", code_md(items), "",
               f"- **Selection:** {rule}"]
        ent = {"title": title, "settings": items, "rule": rule, "results": {}}
        for fname, head in sections:
            txt, b = both_md(fname, head)
            md += ["", f"**{head}**", "", txt]
            ent["results"][f"{fname} :: {head}"] = b
        if key == "R2_s2_detectors":
            g = rj(C.EVAL / "b3_lstm_grid.json")
            if g:
                ent["b3_grid_json"] = {k: g[k] for k in g if k not in ("rows",)} if isinstance(g, dict) else g
            md += ["", "- **B3 run dates:** the 'before v4' grid ran on 11 Oct (after the 10 Oct tuning); the v4 grid "
                   "ran on 12 Oct with per-fold vocabularies (V4). Both: not adopted."]
        if key == "R7_grouping":
            ch = rj(C.EVAL / "b5_threshold.json")
            ent["b5_threshold_json"] = ch
            md += ["", f"- **B5 saved choice (`artifacts/eval/b5_threshold.json`):** "
                   f"{json.dumps(ch, default=str)[:400] if ch else NF}"]
        md.append("")
        REG["research"][key] = ent
    return "\n".join(md)


# ----------------------------------------------------------------------------------------------- fixed settings
FIXED = [("GAP", "src/orion_ew/common/config.py", r"^GAP = "), ("STABLE_TREES", "src/orion_ew/common/config.py", r"^STABLE_TREES = "),
         ("ALERT_CAPACITY", "src/orion_ew/common/config.py", r"^ALERT_CAPACITY = "),
         ("RECENT_TICKET_DAYS", "src/orion_ew/common/config.py", r"^RECENT_TICKET_DAYS = "),
         ("EXCLUDE_VIRTUAL", "src/orion_ew/common/config.py", r"^EXCLUDE_VIRTUAL = "),
         ("OTHER_TICKETS_AS_NEGATIVES", "src/orion_ew/common/config.py", r"^OTHER_TICKETS_AS_NEGATIVES = "),
         ("LABEL_END", "src/orion_ew/common/config.py", r"^LABEL_END = "), ("RANDOM_STATE", "src/orion_ew/common/config.py", r"^RANDOM_STATE = "),
         ("SEED (tie-break, bootstraps)", "src/orion_ew/evaluation/evaluation.py", r"import RANDOM_STATE as SEED"),
         ("Drain3 settings", "src/orion_ew/features/logs.py", r"drain_sim_th"),
         ("S2 window / sequence settings", "research/rq1_log_anomaly/log_anomaly.py", r"^WIN, SEQ_CAP"),
         ("S2 PCA", "research/rq1_log_anomaly/log_anomaly.py", r"PCA\(n_components"),
         ("S2 Isolation Forest", "research/rq1_log_anomaly/log_anomaly.py", r"IsolationForest\("),
         ("S2 LOF", "research/rq1_log_anomaly/log_anomaly.py", r"LocalOutlierFactor\("),
         ("S2 LSTM settings", "research/rq1_log_anomaly/log_anomaly.py", r"^LSTM_CFG"),
         ("B3 LSTM grid", "research/rq1_log_anomaly/log_lstm_grid.py", r"^GRID = "),
         ("B3 training budget", "research/rq1_log_anomaly/log_lstm_grid.py", r"^N_TRAIN"),
         ("B1 CUSUM", "research/rq2_fusion/metric_anomaly.py", r"^BASE_DAYS, K_CUSUM"),
         ("B1 Isolation Forest", "research/rq2_fusion/metric_anomaly.py", r"IsolationForest\("),
         ("B1 PCA", "research/rq2_fusion/metric_anomaly.py", r"PCA\(n_components=0.9"),
         ("S3 template filter", "research/rq2_fusion/log_fusion.py", r"^MIN_TEMPLATE_DEVICES"),
         ("S4 minimum support", "research/rq3_knowledge_graph/kg_impact.py", r"^MIN_SUPPORT"),
         ("B4 FDR / bundle / link settings", "research/rq3_knowledge_graph/kg_stats.py", r"^FDR, JACCARD"),
         ("Embedding model (S5)", "src/orion_ew/ticketside/vectordb.py", r"^COLLECTION, MODEL"),
         ("Embedding model (T34)", "src/orion_ew/evaluation/retrieval_eval.py", r"^EMBED_MODEL"),
         ("Leader-clustering window and thresholds", "src/orion_ew/ticketside/vectordb.py", r"^WINDOW_DAYS, THRESHOLDS"),
         ("B5 thresholds / template size", "src/orion_ew/ticketside/duplicates.py", r"^THRESHOLDS"),
         ("Root-cause telemetry RF (study 7 fixed)", "src/orion_ew/selection/root_cause.py", r"^TEL_RF"),
         ("Root-cause prior blends (study 7)", "src/orion_ew/selection/root_cause.py", r"^LAMBDAS")]


def reason_for(lines, i, const):
    """Comment on the line itself, or the comment block right above it; else a THESIS_STATUS line naming the exact
    constant; else NOT FOUND."""
    ln = lines[i - 1]
    if "#" in ln and not ln.lstrip().startswith("#"):
        return ln.split("#", 1)[1].strip(), "inline comment"
    above, j = [], i - 2
    while j >= 0 and lines[j].lstrip().startswith("#"):
        above.insert(0, lines[j].lstrip("# ").strip())
        j -= 1
    if above:
        return " ".join(above), "comment above"
    st = rt(ROOT / "THESIS_STATUS.md") or ""
    hit = next((s for s in st.splitlines() if const and re.search(rf"\b{re.escape(const)}\b", s)), None) \
        if const else None
    if hit:
        k = hit.find(const)
        return "..." + hit[max(0, k - 120):k + 180].strip() + "...", "THESIS_STATUS.md"
    return NF, "-"


SENSITIVITY = ROOT / "outputs" / "thesis" / "results" / "sensitivity_fixed_settings.json"


def checked_note(name):
    """Verdict of the report-only sensitivity check of this setting, if one was run."""
    v = json.loads(SENSITIVITY.read_text()).get(name) if SENSITIVITY.exists() else None
    if v is None:
        return ""
    if v == "NOT AVAILABLE":
        return " | not checked: no other embedding model available offline, see sensitivity_fixed_settings.md"
    return f" | checked: {v}, see sensitivity_fixed_settings.md"


def fixed_section():
    rows = []
    for name, rel, pat in FIXED:
        rel, i, lines = locate(rel, pat)
        if i is None:
            rows.append({"setting": name, "value": NF, "where": f"{rel}:{NF}", "reason": NF, "source": "-"})
            continue
        code = lines[i - 1].split("#", 1)[0].strip()
        if rel.startswith("configs/"):       # YAML line `NAME: value`
            value = code.split(":", 1)[1].strip()
            code = code.split(":", 1)[0] + " = " + value
        else:
            value = code.split("=", 1)[1].strip() if "=" in code and \
                not code.startswith(("cfg.", "dd[", "self.", "pca")) else code
        m = re.match(r"^([A-Z][A-Z0-9_]*)\s*=", code)
        why, src = reason_for(lines, i, m.group(1) if m else None)
        rows.append({"setting": name, "value": value, "where": f"{rel}:{i}", "reason": why + checked_note(name),
                     "source": src})
    cw = []
    for p in sorted(list((ROOT / "src").rglob("*.py")) + list((ROOT / "research").rglob("*.py"))
                    + list((ROOT / "configs").glob("*.yaml"))):
        rel = str(p.relative_to(ROOT))
        if rel.endswith("estimators.py"):
            continue
        for i, ln in enumerate(rt(p).splitlines(), 1):
            if re.search(r"class_weight\s*=\s*['\"]?balanced|class_weight\"?\s*:\s*\"?balanced", ln):
                cw.append({"where": f"{rel}:{i}", "code": ln.strip()[:140]})
    REG["fixed"] = {"settings": rows, "class_weight_lines": cw,
                    "production_predictor_class_weight": C.PREDICTOR.get("params", {}).get("clf__class_weight")}
    md = ["# Part C - Fixed settings (not tuned)",
          "Value and location as written in the code; reason = the code comment on or above the line, else the first "
          "THESIS_STATUS.md line that names it, else NOT FOUND.", "",
          table(rows, [("setting", "setting"), ("value", lambda x: f"`{x['value'][:90]}`"), ("file:line", "where"),
                       ("reason", "reason"), ("reason source", "source")]), "",
          f"**Class weights.** The production predictor's `class_weight` is tuned in study 2 (now "
          f"`{C.PREDICTOR.get('params', {}).get('clf__class_weight')}`). Fixed `balanced` class weights in code outside "
          "the study-2 grid:", "", table(cw, [("file:line", "where"), ("code", lambda x: f"`{x['code']}`")]) if cw else NF]
    return "\n".join(md)


# ----------------------------------------------------------------------------------------------- reproducibility
def repro_section():
    vers = {"python": sys.version.split()[0]}
    for p in ("scikit-learn", "numpy", "pandas", "scipy", "drain3", "torch", "sentence-transformers", "qdrant-client"):
        try:
            vers[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            vers[p] = NF
    log = rt(ROOT / "outputs/logs/v4_tuning.log") or ""
    v4_times = {m.group(1): int(m.group(2)) for m in re.finditer(r"\((\w+) took (\d+)", log)}
    rep = rt(ROOT / "outputs/logs/v4_reports/_summary.txt") or ""
    rep_times = {m.group(2): int(m.group(3)) for m in re.finditer(r"^(OK|FAIL) (\S+) (\d+)s", rep, re.M)}
    fam_secs = {}
    for run in RUNS:
        for name in ("2_predictor", "3_text"):
            r = study(run, name)
            if r:
                fam_secs.setdefault(run, {})[name] = {k: v.get("seconds") for k, v in r["families"].items()}
    studies = ["windows", "predictor", "onset", "profile", "text", "kg", "fusion", "root_cause", "calibration",
               "significance", "final"]
    REG["reproducibility"] = {"versions_now": vers, "versions_10_oct": NF, "random_state": C.RANDOM_STATE,
                              "study_seconds": {"v4": v4_times, "10 Oct": NF}, "family_seconds": fam_secs,
                              "research_seconds": {"v4": rep_times, "10 Oct": NF}}
    md = ["# Part D - Reproducibility",
          "- **Library versions (this machine, read when this register was built; the v4 tuning ran in this "
          "environment):**", "", table([{"package": k, "version": v} for k, v in vers.items()],
                                       [("package", "package"), ("version", "version")]),
          f"- **Versions at the 10 Oct run:** {NF} (not recorded). From now on every tuning run saves them in "
          "`_run.json`.",
          f"- **Seeds:** `config.RANDOM_STATE = {C.RANDOM_STATE}` (all models, folds, bootstraps, samples); "
          "`evaluation.SEED` for random tie-breaks (see Part C); study 3 tuning sample drawn with RANDOM_STATE; the fresh-"
          "control sample (Tier 3) uses the BigQuery fingerprint seed 'orion-v4-fresh' (data, not modelling).",
          "", "**Run time per tuning study (seconds):**", "",
          table([{"study": s, "v4": v4_times.get(s, NF), "oct": NF} for s in studies],
                [("study", "study"), ("v4 (12 Oct)", "v4"), ("10 Oct", "oct")]),
          "", "**Run time per family (seconds, saved in the study JSON):**", "",
          table([{"run": run, "study": st, "family": fam, "sec": s} for run, d in fam_secs.items() for st, x in d.items()
                 for fam, s in x.items()], [("run", "run"), ("study", "study"), ("family", "family"), ("seconds", "sec")]),
          "", "**Run time per research report (v4 rerun, seconds; 10 Oct NOT FOUND):**", "",
          table([{"step": k, "sec": v} for k, v in rep_times.items()], [("step", "step"), ("seconds", "sec")])]
    return "\n".join(md)


# ----------------------------------------------------------------------------------------------- privacy check
def privacy_scan(text):
    dev = pd.read_parquet(C.DEVICES, columns=["host", "serial_number"]) if "serial_number" in \
        pd.read_parquet(C.DEVICES).columns else pd.read_parquet(C.DEVICES, columns=["host"])
    hosts = set(dev["host"].dropna().astype(str).str.lower())
    serials = set(dev["serial_number"].dropna().astype(str).str.lower()) if "serial_number" in dev else set()
    toks = set(re.findall(r"[A-Za-z0-9][A-Za-z0-9-]{4,}", text.lower()))
    return {"host_hits": len(toks & hosts), "serial_hits": len(toks & {s for s in serials if len(s) >= 6}),
            "ticket_number_hits": len(re.findall(r"\b(INC|PRB|CHG|RITM)\d{5,}\b", text))}


# ----------------------------------------------------------------------------------------------- main
def main():
    tc = training_counts()
    tc10 = counts_10oct()
    xc = text_counts()
    head = ["# Model selection register", "",
            "Built by `scripts/build_selection_register.py` from saved files only (no retraining, retuning or "
            "BigQuery). Runs compared: **10 Oct** = `outputs/tuning/runs/2026-10-10/` (final retune of 10 Oct, "
            "production until v4) and **v4** = `outputs/tuning/runs/2026-10-12/`. Two earlier runs are archived but not "
            "compared here: `runs/2026-10-10_120250/` (before the Orion top-up) and `runs/2026-10-09/`. Research "
            "methods compare `outputs/thesis/results_pre_v4/` (before v4) with `outputs/thesis/results/` (v4). "
            "'W37' = the locked week; it is never used to choose. NOT FOUND = not saved anywhere read.", "",
            "**Rows used by studies 2, 8, 9, 10 in the v4 run** (saved training set, per week and class):", "",
            counts_md(tc), "",
            "**Rows used by studies 2, 8, 9, 10 in the 10 Oct run** (the 10 Oct training set was overwritten by v4; "
            "counts as recorded on 11 Oct in `docs/full_report/A01_architecture_and_data.md` section 5.7, which "
            "cross-checks them against the model card, `rq1_core.md` and study 1's 21d / 14d row: 8,522 selection-week "
            "devices, 615 positives, the totals in the 10 Oct protocol lines):", "",
            counts_md(tc10) if tc10 else NF, "",
            "# Part A - Tuned tasks"]
    REG["rows_v4_training_set"] = tc
    REG["rows_10oct_training_set"] = {"source": "docs/full_report/A01_architecture_and_data.md section 5.7",
                                      "rows": tc10}
    parts = [window_section(), predictor_section(), addon_section("9_onset", 9, "Onset features", "9_onset"),
             addon_section("10_profile", 10, "Device profile", "10_profile"), calibration_section(), text_section(xc),
             fusion_section(), root_cause_section(), kg_section(), final_section(), significance_section(),
             research(), fixed_section(), repro_section()]
    text = "\n\n".join(head + parts)
    scan = privacy_scan(text)
    text += ("\n\n# Files read\n\n" + "\n".join(f"- `{p}`" for p in READ) + "\n\n"
             f"Privacy scan of this file: {scan['host_hits']} hostname matches, {scan['serial_hits']} serial matches, "
             f"{scan['ticket_number_hits']} ticket-number matches.\n")
    REG["files_read"], REG["privacy_scan"] = READ, scan
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(text, encoding="utf-8")
    OUT_JSON.write_text(json.dumps(REG, indent=1, default=str), encoding="utf-8")
    print(f"wrote {OUT_MD.relative_to(ROOT)} ({len(text) / 1e3:.0f} kB) and {OUT_JSON.relative_to(ROOT)}; "
          f"{len(READ)} files read; privacy scan {scan}")


if __name__ == "__main__":
    main()
