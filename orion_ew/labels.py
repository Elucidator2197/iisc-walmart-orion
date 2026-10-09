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

from . import config as C
from . import estimators as E

# Ordered: on a tie in hit count, the earlier type wins.
ISSUE_RULES = [
    ("Disk / Storage", [r"\bdisk\b", r"disk space", r"low disk", r"\bstorage\b", r"hard drive",
                        r"\bhdd\b", r"\bssd\b", r"c:? ?drive", r"drive (is )?full"]),
    ("Crash / Freeze", [r"\bcrash", r"blue ?screen", r"\bbsod\b", r"freez", r"\bhang", r"hung",
                        r"not responding", r"unresponsive", r"black screen"]),
    ("Performance / Slowness", [r"\bslow\b", r"slowness", r"performance", r"sluggish", r"\blag",
                                r"high cpu", r"\bcpu\b", r"\bmemory\b", r"\bram\b",
                                r"out of memory"]),
    ("Boot / Power", [r"won'?t boot", r"not boot", r"\bboot", r"won'?t (turn|power) on",
                      r"\bpower\b", r"\bshut ?down", r"\breboot", r"\brestart", r"battery"]),
    ("Hardware Fault", [r"hardware", r"overheat", r"\bfan\b", r"thermal", r"motherboard",
                        r"\bdriver\b", r"device manager", r"keyboard", r"\bmouse\b", r"\bmonitor\b",
                        r"docking", r"\bdock\b", r"printer", r"scanner", r"peripheral"]),
    ("Network", [r"network", r"\bwi-?fi\b", r"wireless", r"\blan\b", r"ethernet",
                 r"connectivity", r"no internet", r"latency", r"\bdns\b", r"\bvpn\b",
                 r"\bip address\b", r"outage"]),
    ("Access / Account", [r"password", r"2-?step", r"verification", r"\bmfa\b", r"log ?in",
                          r"\baccount\b", r"unlock", r"locked out", r"\baccess\b",
                          r"permission", r"authentication", r"enroll"]),
    ("Software / Application", [r"install", r"license", r"outlook", r"\bemail\b", r"mailbox",
                                r"\bteams\b", r"sharepoint", r"onedrive", r"application",
                                r"software", r"update", r"error message", r"\bapp\b"]),
]

RESOLUTION_RULES = [
    ("Hardware replaced / repaired", [r"replac", r"\brma\b", r"swap", r"new (unit|device|drive|battery|laptop|pc)",
                                      r"repair", r"reseat", r"whole unit", r"depot",
                                      r"laptop is ready", r"collect the (laptop|device|pc)",
                                      r"hardware (issue|fault|failure)"]),
    ("Reimage / rebuild", [r"reimag", r"re-?image", r"rebuild", r"re-?build", r"wipe",
                           r"reinstall(ed)? (os|windows)"]),
    ("Disk cleanup", [r"clean ?up", r"cleared (space|disk|temp)", r"freed", r"disk space",
                      r"deleted (files|temp)", r"temp files"]),
    ("Restart / power cycle", [r"reboot", r"restart", r"power ?cycle", r"power cycled"]),
    ("Driver / patch update", [r"driver", r"\bpatch(ed|es|ing)?\b", r"bios", r"firmware", r"windows update",
                               r"os (was )?updated", r"cumulative update"]),
    ("Software fix / reinstall", [r"reinstall", r"repaired (app|application|office)",
                                  r"cleared cache", r"configured", r"\bprofile\b",
                                  r"certificate", r"license", r"redeploy", r"re-?deploy",
                                  r"vm is (in )?running", r"cache", r"connexus", r"cookies", r"browser",
                                  r"application (was )?(re)?installed"]),
    ("Access / account fix", [r"reset password", r"password reset", r"unlock", r"enroll",
                              r"access (granted|provided)", r"permission", r"\bsamp\b", r"\bvip\b",
                              r"2sv", r"two step", r"2-?step", r"\bsso\b", r"appsso", r"credential",
                              r"password", r"account (is )?expired", r"\bvpn\b", r"security checks",
                              r"\bmfa\b", r"authenticat", r"added .* to the .*group", r"sharepoint"]),
    ("Network fix", [r"network", r"\bwi-?fi\b", r"cable", r"\bport\b", r"switch", r"\bnic\b",
                     r"\bdns\b", r"\bdhcp\b", r"pc is online", r"back online", r"connectivity"]),
    ("Auto-cleared / monitoring", [r"auto(matically)? (resolved|closed|cleared)",
                                   r"alert cleared", r"self[- ]resolved", r"no longer",
                                   r"cleared", r"recovered", r"task associated with alert",
                                   r"\balert\d+", r"recycler is closed"]),
    ("Known problem / workaround", [r"workaround", r"parent prb", r"related problem", r"\bprb\d+",
                                    r"known (issue|error)"]),
    ("User guidance / no fault", [r"guided", r"assisted (the )?user", r"no issue", r"working as",
                                  r"no fault", r"resolved by caller", r"closed by caller",
                                  r"user confirmed", r"duplicate", r"advised the user",
                                  r"issue (got )?resolved", r"able to (login|connect|access)"]),
]

_ISSUE_RE = [(name, [re.compile(p) for p in pats]) for name, pats in ISSUE_RULES]
_RES_RE = [(name, [re.compile(p) for p in pats]) for name, pats in RESOLUTION_RULES]
# PC telemetry cannot observe these devices failing, so they are never device-health tickets.
PERIPHERAL_RE = re.compile(r"printer|scanner|signature pad|lexmark|epson|zebra|keyboard|\bmouse\b|"
                           r"\bmonitor\b|\bdock|headset|webcam|charging cable|peripheral|label printer")
HW_RES = {"Hardware replaced / repaired", "Reimage / rebuild", "Disk cleanup",
          "Restart / power cycle", "Driver / patch update"}
SW_RES = {"Software fix / reinstall", "Access / account fix"}
FIX_MARKERS = re.compile(r"(resolution notes?|resolution|action taken|root cause|fix|resolved by|solution)\s*[:\-]",
                         re.I)
FIX_TAIL_CHARS = 400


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


def ticket_text(df):
    return (df["short_description"].fillna("") + " " + df["description"].fillna("") + " "
            + df["category"].fillna("") + " " + df["subcategory"].fillna("")).str.lower()


def label_incidents(inc):
    text = ticket_text(inc)
    res_text = [(fix_section(n) + " " + c).lower() if fix_section(n) or not n.strip() else ""
                for n, c in zip(inc["close_notes"].fillna(""), inc["close_code"].fillna(""))]
    out = inc.copy()
    out["issue_type"] = ["Peripheral / Accessory" if PERIPHERAL_RE.search(t) else _best(t, _ISSUE_RE, "Other")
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


def text_dataset(inc):
    y_all = inc["resolution"].map(resolution_target)
    lab = inc[y_all >= 0]
    x = (lab["short_description"].fillna("") + " " + lab["description"].fillna("")).values
    return lab, x, y_all[y_all >= 0].values, ticket_template(lab).values


def train_text_model(inc, log=print):
    """Signal A: learn P(hardware root cause) from ticket words, labeled by how it was fixed."""
    _, x, y, groups = text_dataset(inc)
    pipe = E.build_text()
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=C.RANDOM_STATE)
    proba = pipe.fit(x_tr, y_tr).predict_proba(x_te)[:, 1]
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, groups))
    g_proba = E.build_text().fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    metrics = {"algorithm": C.TEXT_MODEL_CFG["algorithm"], "n_labeled": int(len(y)), "n_hardware": int(y.sum()),
               "test_auc": float(roc_auc_score(y_te, proba)),
               "test_f1_macro": float(f1_score(y_te, (proba >= 0.5).astype(int), average="macro")),
               "unseen_template_auc": float(roc_auc_score(y[te], g_proba)),
               "unseen_template_f1_macro": float(f1_score(y[te], (g_proba >= 0.5).astype(int), average="macro"))}
    pipe = E.build_text().fit(x, y)
    joblib.dump({"pipeline": pipe, "metrics": metrics}, C.TEXT_MODEL)
    log(f"  text model ({metrics['algorithm']}): {metrics['n_labeled']:,} labeled tickets | AUC random split "
        f"{metrics['test_auc']:.3f} | AUC on unseen ticket templates {metrics['unseen_template_auc']:.3f}")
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
    text = (df["short_description"].fillna("") + " " + df["description"].fillna("")).values
    return bundle["pipeline"].predict_proba(text)[:, 1] if len(text) else np.array([])
