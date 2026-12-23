"""Frame logic shared by 80_availability.py and 90_signal_check.py (items 8 and 9).

Frame settings read from docs/PLAN.md (not changed): look-back window of 45 days that ends 3 days before the reference day (43 calendar
days, 'from 45 days before the reference day to 3 days before it'); label horizon = a ticket within 14 days after the reference day.
Reference days: every Saturday of ISO weeks W13 to W41 of 2026.
Tickets: population P of docs/eda/issues (tickets tied to a PC by ticket_links, rule conflicts removed, PC has an Orion reading before the
ticket opened) as written by docs/eda/issues/scripts/02_funnel_and_population.py to its scratch file P.parquet.
The 8 issues are classified with the unchanged rules in docs/eda/issues/scripts/issue_rules.py (imported, not copied)."""
import os, sys
import numpy as np, pandas as pd
from common import *

P_PATH = os.environ["ORION_ISSUES_P"]   # set before running (see common.py)
ISSUES = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
WINDOW_LOOKBACK, GAP, HORIZON = 45, 3, 14
WEEKS = list(range(13, 42))


def saturdays():
    return pd.DataFrame({"week": [f"2026-W{w:02d}" for w in WEEKS], "sat": [pd.Timestamp("2025-12-29") + pd.Timedelta(days=(w - 1) * 7 + 5) for w in WEEKS]})


def ticket_flags():
    """P tickets with one boolean column per issue (name in ISSUES) and `any8`."""
    sys.path.insert(0, ROOT + "/docs/eda/issues/scripts")
    import issue_rules
    P = pd.read_parquet(P_PATH).reset_index(drop=True)
    cat = P["category"].fillna("").astype(str); sub = P["subcategory"].fillna("").astype(str); ci = P["u_ci_class_name"].fillna("").astype(str)
    t = P["short_description"].fillna("").astype(str).str.lower()
    rules = {r[0]: r[3] for r in issue_rules.build(cat, sub, ci, t)}
    out = pd.DataFrame({"pc": P["pc"], "opened": pd.to_datetime(P["opened"]).dt.normalize()})
    for i in ISSUES:
        out[i] = rules[i].to_numpy()
    out["any8"] = out[ISSUES].any(axis=1)
    return out
