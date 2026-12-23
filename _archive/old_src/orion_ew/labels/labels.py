"""Stage 2a - Understand incident text: issue type, resolution, and Signal A text model.

issue_type  : what the ticket is about (rule taxonomy over the ticket's own words).
resolution  : how it was fixed (rule taxonomy over close notes / close code).
text model  : TF-IDF + Logistic Regression -> P(hardware root cause), tuned in
              experiments/signal_a_monthly_tuning.py (5,344 combinations).
"""

import re

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.common.config import module_settings as _cfg

# Ordered: on a tie in hit count, the earlier type wins.
ISSUE_RULES = _cfg("labels", "labels")["ISSUE_RULES"]

RESOLUTION_RULES = _cfg("labels", "labels")["RESOLUTION_RULES"]

_ISSUE_RE = [(name, [re.compile(p) for p in pats]) for name, pats in ISSUE_RULES]
_RES_RE = [(name, [re.compile(p) for p in pats]) for name, pats in RESOLUTION_RULES]
# PC telemetry cannot observe these devices failing, so they are never device-health tickets.
PERIPHERAL_RE = _cfg("labels", "labels")["PERIPHERAL_RE"]
# Accessibility-feature campaign filed as "Windows Driver Reinstall": 50/75 closed as user guidance, not a device fault.
NOT_DEVICE_RE = _cfg("labels", "labels")["NOT_DEVICE_RE"]
# V1: product names and app restarts that only look like device words ("Power BI" -> \bpower\b -> Boot / Power).
NOT_DEVICE_WORDS = _cfg("labels", "labels")["NOT_DEVICE_WORDS"]
HW_RES = _cfg("labels", "labels")["HW_RES"]
SW_RES = _cfg("labels", "labels")["SW_RES"]
FIX_MARKERS = _cfg("labels", "labels")["FIX_MARKERS"]
FIX_TAIL_CHARS = _cfg("labels", "labels")["FIX_TAIL_CHARS"]


def fix_section(note):
    """The part of a close note that says what fixed it - long notes also describe the symptoms."""
    note = re.sub(r"\s+", " ", note or "").strip()
    if re.search(r"dispatch status: cancel", note, re.I) and not re.search(r"resolution notes", note, re.I):
        return ""
    hits = list(FIX_MARKERS.finditer(note))
    if hits:
        return note[hits[-1].end():].strip()
    if len(note) <= FIX_TAIL_CHARS:
        return note
    tail = note[-FIX_TAIL_CHARS:]
    cut = max(tail.find(". "), tail.find(" -"))
    return tail[cut + 2:].strip() if cut >= 0 else tail[tail.find(" ") + 1:].strip()


def _best(text, rules, default):
    best, best_hits = default, 0
    for name, regs in rules:
        hits = sum(1 for r in regs if r.search(text))
        if hits > best_hits:
            best, best_hits = name, hits
    return best


def _best_issue(text):
    """Issue type with the most keyword hits. V1: on a tie between a device-health class and another class, the other
    class wins (rule order used to favour the device-health classes, which are listed first)."""
    text = NOT_DEVICE_WORDS.sub(" ", text)
    hits = [(name, sum(1 for r in regs if r.search(text))) for name, regs in _ISSUE_RE]
    top = max(h for _, h in hits)
    if top == 0:
        return "Other"
    tied = [name for name, h in hits if h == top]
    return next((n for n in tied if n not in C.HW_ISSUE_TYPES), tied[0])


def model_text(df):
    """The only ticket text a model may read (config MODEL_TEXT_FIELDS: title + description). Work notes, close notes
    and close codes may decide labels (labels_v5) but are never model inputs (LABEL_ONLY_FIELDS)."""
    fields = list(C.MODEL_TEXT_FIELDS)
    if set(fields) & set(C.LABEL_ONLY_FIELDS):
        raise ValueError(f"label-only fields cannot be model inputs: {set(fields) & set(C.LABEL_ONLY_FIELDS)}")
    out = df[fields[0]].fillna("")
    for f in fields[1:]:
        out = out + " " + df[f].fillna("")
    return out


def ticket_text(df):
    return (df["short_description"].fillna("") + " " + df["description"].fillna("") + " "
            + df["category"].fillna("") + " " + df["subcategory"].fillna("")).str.lower()


def label_incidents(inc):
    text = ticket_text(inc)
    res_text = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
                for n, c in zip(inc["close_notes"].fillna(""), inc["close_code"].fillna(""))]
    out = inc.copy()
    out["issue_type"] = ["Software / Application" if NOT_DEVICE_RE.search(t) else
                         "Peripheral / Accessory" if PERIPHERAL_RE.search(t) else _best_issue(t)
                         for t in text]
    out["resolution"] = [_best(t, _RES_RE, "Unresolved / other") if t.strip() else "Unresolved / other"
                         for t in res_text]
    out["is_hardware"] = out["issue_type"].isin(C.HW_ISSUE_TYPES)
    return out


def resolution_target(resolution):
    if resolution in HW_RES:
        return 1
    if resolution in SW_RES:
        return 0
    return -1


def ticket_template(df):
    """Ticket title with digits removed - catalog tickets share a template, so splits can hold whole templates out."""
    return df["short_description"].fillna("").str.lower().str.replace(r"\d+", "#", regex=True).str.strip()


def strict_template(df):
    """First 4 words of the title with digits and punctuation removed: also merges near-duplicate templates (T11)."""
    words = df["short_description"].fillna("").str.lower().str.replace(r"[^a-z ]", " ", regex=True).str.split()
    return words.str[:4].str.join(" ")


def strict_template_auc(lab, x, y):
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE)
                  .split(x, y, strict_template(lab).values))
    return float(roc_auc_score(y[te], E.build_text().fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]))


def text_dataset(inc):
    y_all = inc["resolution"].map(resolution_target)
    lab = inc[y_all >= 0]
    x = model_text(lab).values
    return lab, x, y_all[y_all >= 0].values, ticket_template(lab).values


def train_text_model(inc, log=print):
    """Signal A: learn P(hardware root cause) from ticket words, labeled by how it was fixed. V3: only tickets opened
    up to LABEL_END (later fixes are not known at the label cut-off)."""
    inc = inc[inc["opened_at"] < pd.Timestamp(C.LABEL_END) + pd.Timedelta(days=1)]
    lab, x, y, groups = text_dataset(inc)
    pipe = E.build_text()
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=C.RANDOM_STATE)
    proba = pipe.fit(x_tr, y_tr).predict_proba(x_te)[:, 1]
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, groups))
    g_proba = E.build_text().fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    metrics = {"algorithm": C.TEXT_MODEL_CFG["algorithm"], "n_labeled": int(len(y)), "n_hardware": int(y.sum()),
               "test_auc": float(roc_auc_score(y_te, proba)),
               "test_f1_macro": float(f1_score(y_te, (proba >= 0.5).astype(int), average="macro")),
               "unseen_template_auc": float(roc_auc_score(y[te], g_proba)),
               "strict_template_auc": strict_template_auc(lab, x, y),
               "unseen_template_f1_macro": float(f1_score(y[te], (g_proba >= 0.5).astype(int), average="macro"))}
    pipe = E.build_text().fit(x, y)
    joblib.dump({"pipeline": pipe, "metrics": metrics}, C.TEXT_MODEL)
    log(f"  text model ({metrics['algorithm']}): {metrics['n_labeled']:,} labeled tickets | AUC random split "
        f"{metrics['test_auc']:.3f} | unseen templates {metrics['unseen_template_auc']:.3f} | strict templates "
        f"(headline) {metrics['strict_template_auc']:.3f}")
    return metrics


def run(log=print):
    log("[labels] classifying incident issue types + resolutions")
    inc = pd.read_parquet(C.INCIDENTS)
    inc = label_incidents(inc)
    inc.to_parquet(C.INCIDENTS, index=False)
    log(f"  hardware/device-health tickets: {int(inc['is_hardware'].sum()):,} of {len(inc):,}")
    log("[labels] training Signal A text model")
    train_text_model(inc, log)
    return inc


def text_hardware_proba(df):
    bundle = joblib.load(C.TEXT_MODEL)
    text = model_text(df).values
    return bundle["pipeline"].predict_proba(text)[:, 1] if len(text) else np.array([])
