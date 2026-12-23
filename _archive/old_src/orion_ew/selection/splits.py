"""Weekly splits for model selection (configs/splits.yaml, docs/SPLITS.md).

Every tuning study asks this module for its folds, its report split and its add-on decision, so the protocol is set in
one place:
  v5 (default): 4 forward folds (train W35 -> validate W36, ..., train W35-W38 -> validate W39); study score = mean
     over the 4 validation weeks; the locked test W40-W41 is never available to tuning (the v5 data handed to tuning
     holds no row of those weeks and no ticket after the label cut-off; check_no_leak() stops the run otherwise).
  v4 (comparison only): the old blocked folds W35 -> W36 and W36 -> W35 with W37 untouched - identical to before.
"""

import json
import os
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from orion_ew.common import config as C

S = C.cfg("splits")
PROTOCOL = os.environ.get("ORION_PROTOCOL") or S["PROTOCOL"]
if PROTOCOL not in ("v4", "v5"):
    raise ValueError(f"PROTOCOL must be v4 or v5, not {PROTOCOL!r}")
P = S[PROTOCOL]
# v5 variants (configs/splits.yaml): population and output folders; env override ORION_VARIANT
VARIANT = (os.environ.get("ORION_VARIANT") or P.get("VARIANT")) if PROTOCOL == "v5" else None
VAR = P.get("variants", {}).get(VARIANT, {}) if VARIANT else {}
SELECTED_BY_TICKETS = {"new_or_text"}     # pull provenance of PCs downloaded because they had tickets


class LeakError(RuntimeError):
    """A test-week row, or a ticket / label after the label cut-off, reached training or tuning."""


def v5():
    return PROTOCOL == "v5"


# ------------------------------------------------------------------------------------------------- weeks and folds
def validation_weeks():
    return [f["validate"] for f in P["folds"]] if v5() else list(P["selection_weeks"])


def development_weeks():
    """Weeks tuning may read: v5 final training weeks W35-W39; v4 W35-W36 + W37 (reported once)."""
    return list(P["final_training_weeks"]) if v5() else list(P["selection_weeks"]) + [P["locked_week"]]


def selection_weeks():
    """Weeks whose rows are used to choose settings (v5: all of W35-W39 through the folds; v4: W35, W36)."""
    return list(P["final_training_weeks"]) if v5() else list(P["selection_weeks"])


def label_cutoff():
    return pd.Timestamp(P["label_cutoff"])


def fold_masks(weeks):
    """[(label, train_mask, validate_mask)] over an array of row weeks."""
    weeks = np.asarray(weeks)
    if v5():
        folds = P["folds"][:1] if os.environ.get("ORION_SMOKE") == "1" else P["folds"]   # smoke: fold 1 only
        return [(f"{'+'.join(f['train'])} -> {f['validate']}", np.isin(weeks, f["train"]), weeks == f["validate"])
                for f in folds]
    a, b = P["selection_weeks"]
    return [(f"{a} -> {b}", weeks == a, weeks == b), (f"{b} -> {a}", weeks == b, weeks == a)]


def cv_folds(weeks):
    """[(train_idx, validate_idx)] for GridSearchCV. v4: each selection week predicted by a model trained on the
    other development weeks (the old blocked folds); v5: the 4 forward folds."""
    weeks = np.asarray(weeks)
    idx = np.arange(len(weeks))
    if v5():
        return [(idx[tr], idx[va]) for _, tr, va in fold_masks(weeks)]
    return [(idx[weeks != w], idx[weeks == w]) for w in P["selection_weeks"]]


def final_split(weeks):
    """(label, train_mask, eval_mask) for report-only sections. v4: development weeks -> untouched W37 (as before).
    v5: the last forward fold W35-W38 -> W39 - a validation week, NOT a test (the locked test is scored once, later,
    outside tuning)."""
    weeks = np.asarray(weeks)
    if v5():
        last = P["folds"][-1]
        return (f"{'+'.join(last['train'])} -> {last['validate']} (last forward fold; validation, not a test)",
                np.isin(weeks, last["train"]), weeks == last["validate"])
    lock = P["locked_week"]
    dev = np.isin(weeks, P["selection_weeks"])
    return f"{'+'.join(P['selection_weeks'])} -> {lock} (untouched)", dev, weeks == lock


def week_split(df):
    """Drop-in for the old common.week_split: (dev_mask, report_mask, selection_weeks_for_folds, report_label).
    v4: exactly the old behaviour (latest week held out). v5: dev = every row (all are development weeks, checked),
    report = the last forward fold's validation week."""
    weeks = df["week"].to_numpy()
    if not v5():
        ws = sorted(df["week"].unique())
        test = weeks == ws[-1]
        return ~test, test, ws[:-1], ws[-1]
    check_no_leak(df, "week_split")
    label, _, va = final_split(weeks)
    return np.ones(len(df), bool), va, validation_weeks(), label


def dev_folds(weeks, dev, dev_weeks):
    """[(validation_week_label, train_mask, validate_mask)] for a study's selection loop. v4: exactly the old loop
    `for w in dev_weeks: train = dev & (weeks != w), validate = weeks == w`; v5: the 4 forward folds."""
    weeks = np.asarray(weeks)
    if v5():
        return [(lab.split(" -> ")[1], tr, va) for lab, tr, va in fold_masks(weeks)]
    return [(w, dev & (weeks != w), weeks == w) for w in dev_weeks]


def report_split(weeks, dev, test, test_week):
    """(label, train_mask, eval_mask) for a study's report-only section. v4: exactly the old (dev, test) masks;
    v5: the last forward fold (W35-W38 -> W39), a validation week - the locked test is not available to tuning."""
    if v5():
        return final_split(weeks)
    return f"{test_week} (untouched)", dev, test


def addon_adopt(fold_gains, min_gain=None):
    """Add-on rule: mean gain >= min_gain AND better on at least min_weeks_better folds (v4: on every fold).
    Returns (adopt, mean_gain, n_better, rule_text)."""
    rule = P["addon"]
    min_gain = rule["min_gain"] if min_gain is None else min_gain
    g = np.asarray(fold_gains, float)
    need = len(g) if rule["min_weeks_better"] == "all" else int(rule["min_weeks_better"])
    n_better = int((g > 0).sum())
    mean = float(g.mean()) if len(g) else float("nan")
    text = (f"mean gain >= +{min_gain} and better on at least {need} of {len(g)} validation weeks")
    return bool(len(g) and mean >= min_gain and n_better >= need), mean, n_better, text


# --------------------------------------------------------------------------------------------- ticket-level folds
def ticket_weeks(opened_at):
    iso = pd.to_datetime(opened_at).dt.isocalendar()
    return (iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)).to_numpy()


def ticket_selection_mask(opened_at):
    """Tickets a tuning study may use: v5 = development weeks opened by the label cut-off; v4 = the selection weeks."""
    wk = ticket_weeks(opened_at)
    if v5():
        return np.isin(wk, P["final_training_weeks"]) & (pd.to_datetime(opened_at) <=
                                                          label_cutoff() + pd.Timedelta(days=1) - pd.Timedelta("1ns")).to_numpy()
    return np.isin(wk, P["selection_weeks"])


def ticket_locked_mask(opened_at):
    """v4: the locked week's tickets (reported once by the text study). v5: none - tuning never sees the test."""
    if v5():
        return np.zeros(len(opened_at), bool)
    return ticket_weeks(opened_at) == P["locked_week"]


# --------------------------------------------------------------------------------------------------- leak check
def check_no_leak(df, where, date_col=None):
    """Stop the run (LeakError) if a v5 training / tuning frame holds a test-week row, a reference date or ticket
    after the label cut-off, or a fresh-PC test row. v4 frames are not checked (v4 is frozen as it was)."""
    if not v5() or df is None or len(df) == 0:
        return
    problems = []
    cutoff = label_cutoff()
    if "week" in df:
        bad = ~df["week"].isin(P["final_training_weeks"])
        if bad.any():
            problems.append(f"{int(bad.sum())} rows outside the development weeks "
                            f"({', '.join(sorted(df.loc[bad, 'week'].astype(str).unique())[:5])})")
    for col in [c for c in (date_col, "ref_date", "opened_at", "label_date") if c and c in df]:
        d = pd.to_datetime(df[col], errors="coerce")
        late = d.dt.normalize() > cutoff
        if late.any():
            problems.append(f"{int(late.sum())} rows with {col} after the label cut-off {cutoff.date()}")
    if "role" in df:
        bad = ~df["role"].astype(str).isin(["train"])
        if bad.any():
            problems.append(f"{int(bad.sum())} rows whose role is not 'train' "
                            f"({', '.join(sorted(df.loc[bad, 'role'].astype(str).unique()))})")
    if problems:
        raise LeakError(f"leak check failed in {where}: " + "; ".join(problems))


# ---------------------------------------------------------------------------------------------------- outputs
def outputs(variant=None):
    """v5 tuning writes to its own folders and never touches v4's (outputs/tuning, artifacts/tuned_params.json); each
    v5 variant (v5, v5.1) has its own folders. variant: another variant's folders (reports read v5 beside v5.1)."""
    if not v5():
        return {"tuning": C.TUNING_OUT, "tuned_params": C.TUNED, "fusion": C.FUSION}
    var = P.get("variants", {}).get(variant, {}) if variant else VAR
    return {k: C.path(v) for k, v in (var.get("outputs") or P["outputs"]).items()}


def population():
    """'store' (v5.1: PCs pulled independently of their labels), 'fleet' (v6: the uniform fleet download) or 'all'
    (v5)."""
    return VAR.get("population", "all") if v5() else "all"


def check_population(df, where):
    """Stop the run (LeakError) if any training, tuning, test or live row comes from a pull selected by tickets
    (new_pcs / text_pcs), or a fresh-PC test row is not a fresh control, when the population is 'store'."""
    if population() == "fleet" and df is not None and len(df) and "pull" in df:
        bad = df["pull"] != "fleet_uniform"
        if bad.any():
            raise LeakError(f"{where}: {int(bad.sum())} rows not from the fleet download (population fleet)")
        return
    if population() != "store" or df is None or not len(df) or "pull" not in df:
        return
    bad = df["pull"].isin(SELECTED_BY_TICKETS)
    fresh_bad = (df["role"] == "fresh_test") & (df["pull"] != "fresh") if "role" in df else bad & False
    if bad.any() or fresh_bad.any():
        raise LeakError(f"population check failed in {where}: {int(bad.sum())} rows from pulls selected by tickets, "
                        f"{int(fresh_bad.sum())} fresh-PC test rows that are not fresh controls")


def open_locked_test(reason):
    """The only door to the v5 locked test: refuses during tuning (ORION_IGNORE_TUNED set) and refuses a second
    scoring. Records the one scoring in outputs/locked_test_v5/SCORED.json and returns the weeks to score."""
    if not v5():
        raise LeakError("open_locked_test is for protocol v5")
    if os.environ.get("ORION_IGNORE_TUNED"):
        raise LeakError("the locked test cannot be opened from a tuning run")
    out = outputs()["locked_test"]
    stamp = out / "SCORED.json"
    if stamp.exists():
        raise LeakError(f"the locked test was already scored ({json.loads(stamp.read_text())['at']}); "
                        "it is scored once")
    out.mkdir(parents=True, exist_ok=True)
    weeks = list(P["locked_test_weeks"]) + list(P.get("live_check", {}).get("weeks", []))
    stamp.write_text(json.dumps({"at": datetime.now().isoformat(timespec="seconds"), "reason": reason,
                                 "weeks": weeks}, indent=2))
    return weeks


def describe():
    """One-line protocol description for reports."""
    if v5():
        return ("v5 forward folds " + "; ".join(f"{'+'.join(f['train'])} -> {f['validate']}" for f in P["folds"])
                + f"; score = mean over {len(P['folds'])} validation weeks; label cut-off {P['label_cutoff']}; "
                  f"locked test {'+'.join(P['locked_test_weeks'])} never read by tuning")
    a, b = P["selection_weeks"]
    return f"v4 blocked folds {a} <-> {b}; {P['locked_week']} untouched, reported once"


Path  # noqa: B018  (kept for type hints in callers)
