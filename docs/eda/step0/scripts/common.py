"""Shared helpers for the Step 0 data-dictionary scripts (read-only on all project data)."""
import datetime as dt
import json
import os
import re
import shutil
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
STEP0 = os.path.join(ROOT, "docs/eda/step0")
WORK = os.path.join(STEP0, "_work")
DICT = os.path.join(STEP0, "dict")
SCRATCH = os.environ.get(
    "STEP0_SCRATCH",
    "<tmp>
os.makedirs(WORK, exist_ok=True)
os.makedirs(DICT, exist_ok=True)
os.makedirs(SCRATCH, exist_ok=True)
LOG = os.path.join(STEP0, "run.log")
IDS_DB = os.path.join(SCRATCH, "ids.duckdb")
TODAY = dt.date.today()
MIN_FREE_GB = float(os.environ.get("STEP0_MIN_FREE_GB", "15"))  # user waived 15 GB; run with 5 as hard floor


class StopRun(Exception):
    pass


def log(msg):
    line = f"{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    with open(LOG, "a") as f:
        f.write(line + "\n")
    print(line, flush=True)


def free_gb(path=ROOT):
    return shutil.disk_usage(path).free / 1e9


def check_disk():
    g = free_gb()
    if g < MIN_FREE_GB:
        raise StopRun(f"free disk {g:.1f} GB < {MIN_FREE_GB} GB")
    return g


def salt():
    p = os.path.join(SCRATCH, "salt.txt")
    if not os.path.exists(p):
        import secrets
        open(p, "w").write(secrets.token_hex(16))
    return open(p).read().strip()


def load_registry():
    return json.load(open(os.path.join(WORK, "registry.json")))


def qi(name):
    """quote a SQL identifier"""
    return '"' + str(name).replace('"', '""') + '"'


def ql(s):
    """quote a SQL string literal"""
    return "'" + str(s).replace("'", "''") + "'"


# ---------------------------------------------------------------- column name heuristics
ID_TOKENS = ("computer|hostname|host|pc|device|machine|node|asset|serial|sys_id|cmdb|ci|caller|user|usr|owner|"
             "email|upn|assigned|opened_by|closed_by|resolved_by|created_by|updated_by|manager|number|ticket|"
             "incident|task|imei|uuid|guid|fqdn|sid|login|mac|ip|wwn|principal|employee|requester|contact|phone|"
             "sys_created_by|sys_updated_by|reopened_by|promoted_by|proposed_by|on_behalf_of|watch_list|group_list|"
             "assignee|poc")
ID_NAME_RX = re.compile(r"(^|_)(" + ID_TOKENS + r")(s?_|s?$|\d)", re.I)
STRICT_ID_RX = re.compile(r"((^|_)(computer|hostname|host|pc|serial|asset|sys_id|cmdb|caller|user|usr|owner|email|upn|"
                          r"assigned|manager|number|ticket|incident|imei|uuid|guid|fqdn|sid|login|mac|wwn|principal|"
                          r"employee|requester|assignee|poc|key)(s?_|s?$|\d))|_by$|on_behalf_of|watch_list|"
                          r"group_list", re.I)
PC_RX = re.compile(r"(^|_)(computer|hostname|host|pc|device|machine|node|asset|serial|cmdb_ci|ci_host|fqdn|mac|"
                   r"imei|wwn|ci)(s?_|s?$|\d)", re.I)
TICKET_RX = re.compile(r"(^number$|ticket|incident|^sys_id$|(^|_)task(_|$)|parent_incident|problem_id|(^|_)rfc$|"
                       r"correlation_id|caused_by)", re.I)
USER_RX = re.compile(r"(^|_)(user|usr|caller|owner|email|upn|opened_by|closed_by|resolved_by|created_by|updated_by|"
                     r"assigned_to|assignee|manager|login|principal|employee|requester|contact|phone|on_behalf_of|"
                     r"reopened_by|promoted_by|proposed_by|poc|watch_list)(_|$)", re.I)
NAME_RX = re.compile(r"(^|_)name(s)?(_|$)", re.I)
TEXT_NAME_RX = re.compile(r"(description|notes?|comments?|message|(^|_)text|body|summary|resolution|stack|trace|"
                          r"workaround|steps_to|justification|statement|callback_info|conference|possible_root|"
                          r"(^|_)cause$|payload|raw_|(^|_)log(_|$)|command_?line|cmdline|details?$)", re.I)
SAFE_CAT_RX = re.compile(r"(model|manufacturer|vendor|chassis|operating_system|(^|_)os(_|$)|country|category|"
                         r"subcategory|state|status|type|class|priority|impact|urgency|source|reason|code|region|"
                         r"role|version|group|label|issue|kind|level|severity|rule|flag|mode|pull|week|version)", re.I)
DATE_NAME_RX = re.compile(r"(date|time|(^|_)ts($|_)|_at$|_on$|epoch|timestamp|(^|_)day$|(^|_)days?_|first_|last_|"
                          r"(^|_)week|(^|_)wk$|created|updated|opened|closed|resolved|start|end)", re.I)
PRIMARY_DATE_PREF = ["load_date", "date", "day", "opened_at_ts", "opened_at", "sys_created_on", "created_at",
                     "week", "wk", "first_day", "start"]


def type_group(t):
    t = t.upper()
    if t.endswith("]"):
        return "list"
    if t.startswith("VARCHAR"):
        return "str"
    if t in ("DATE",) or t.startswith("TIMESTAMP"):
        return "date"
    if t == "BOOLEAN":
        return "bool"
    if t.startswith(("STRUCT", "MAP", "UNION")):
        return "nested"
    if t.endswith("]"):
        return "list"
    if t == "JSON":
        return "json"
    if t.startswith(("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UTINYINT", "USMALLINT", "UINTEGER",
                     "UBIGINT", "UHUGEINT", "FLOAT", "DOUBLE", "DECIMAL", "REAL")):
        return "num"
    return "other"


def iso_week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def week_range(first, last):
    """all ISO week labels between two dates (inclusive)"""
    d = first - dt.timedelta(days=first.isoweekday() - 1)
    out = []
    while d <= last:
        out.append(iso_week(d))
        d += dt.timedelta(days=7)
    return out


def fmt_int(x):
    if x is None:
        return "n/a"
    try:
        return f"{int(x):,}"
    except Exception:  # noqa: BLE001
        return str(x)


def fmt_num(x):
    if x is None:
        return ""
    try:
        f = float(x)
    except Exception:  # noqa: BLE001
        return str(x)
    if f != f:
        return "nan"
    if abs(f) >= 1e6 or (0 < abs(f) < 1e-3):
        return f"{f:.4g}"
    if f == int(f):
        return str(int(f))
    return f"{f:.4g}"


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


# value patterns that must never be shown even if the column name looked harmless
VALUE_PII_RX = re.compile(r"((INC|CHG|PRB|RITM|REQ|TASK|SCTASK|STASK|CTASK|PTASK|KB|RFC)\d{5,})|"
                          r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})|"
                          r"(^[0-9a-f]{32}$)|([A-Z][A-Z0-9]{1,9}-\d{2,8})|(^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$)|"
                          r"(^\d{1,3}(\.\d{1,3}){3}$)")


def hash_expr_sql(qcols):
    """SQL expression hashing all given quoted columns (nested in blocks of 90 so the argument list stays small)."""
    blocks = [qcols[i:i + 90] for i in range(0, len(qcols), 90)]
    inner = ["hash(" + ",".join(b) + ")" for b in blocks]
    return inner[0] if len(inner) == 1 else "hash(" + ",".join(inner) + ")"
