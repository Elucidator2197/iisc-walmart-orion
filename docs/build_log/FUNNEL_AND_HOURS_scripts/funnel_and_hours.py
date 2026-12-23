"""Full funnel of the tickets and hours per issue (docs/build_log/FUNNEL_AND_HOURS.md and .csv).

Read-only on the data: the active ticket store (ew.core.paths.get_ticket_store), its ticket_links.parquet and the refreshed population
results/issue_b_refresh/population/P.parquet. Nothing is written except the two documents. One process, no pool.
Counts, hours and issue names only: no PC name, serial, user name, ticket number or ticket text is read into a table or written.

Run from the project root:  PYTHONPATH=src .venv/bin/python docs/build_log/FUNNEL_AND_HOURS_scripts/funnel_and_hours.py
"""
from __future__ import annotations

import glob
import json
import time
from datetime import timedelta

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.core.privacy import key as pc_key
from ew.issue_b import population as POP

ROOT = paths.get_root()
OUT = paths.get_build_log_dir()
BLOCKS = {"train W22-W31": (22, 31), "validation W32-W36": (32, 36), "test W37-W41": (37, 41), "live W42-W43": (42, 43)}
WHOLE = "whole period W05-W43"
PRE = "W05-W21 (before the blocks)"
ROWS = []          # the CSV: one row per table cell group
T0 = time.time()


def say(msg: str) -> None:
    print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)


# ------------------------------------------------------------------------------------------------------------------------ helpers
def sat_of(day: pd.Series) -> pd.Series:
    """The Saturday on or before the day (the reference day of the window the ticket opens in)."""
    return day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")


def ref_day(week: int) -> pd.Timestamp:
    return pd.Timestamp.fromisocalendar(2026, week, 6)


def cell(h: np.ndarray, m: np.ndarray, pcs: np.ndarray | None = None, open_over7: np.ndarray | None = None) -> dict:
    """Tickets of mask m: count, distinct PCs, no resolved time, hours (sum, mean over tickets with a resolved time, median, 90th percentile), resolved tickets over 7 days and their hours."""
    hh = h[m]
    hh = hh[~np.isnan(hh)]
    n = int(m.sum())
    over = hh[hh > 168]
    return {"tickets": n, "distinct_pcs": int(pd.Series(pcs[m]).nunique()) if pcs is not None else "", "no_resolved_time": n - len(hh), "with_resolved_time": len(hh),
            "total_hours": float(hh.sum()), "mean_hours": float(hh.sum() / len(hh)) if len(hh) else np.nan, "median_hours": float(np.median(hh)) if len(hh) else np.nan,
            "p90_hours": float(np.percentile(hh, 90)) if len(hh) else np.nan, "over_7d_tickets": int(len(over)), "over_7d_hours": float(over.sum()),
            "unresolved_open_over_7d": int((m & open_over7).sum()) if open_over7 is not None else ""}


def rec(table: str, **kw) -> dict:
    ROWS.append({"table": table, **kw})
    return kw


def fmt(v, d=1):
    if v == "" or v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    if isinstance(v, (int, np.integer)):
        return f"{int(v):,}"
    return f"{v:,.{d}f}"


def md(df: pd.DataFrame, digits: dict | None = None) -> list:
    digits = digits or {}
    out = ["| " + " | ".join(df.columns) + " |", "|" + "|".join("---" for _ in df.columns) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(fmt(v, digits.get(c, 1)) if not isinstance(v, str) else v for c, v in zip(df.columns, r)) + " |")
    return out


def pct(a, b) -> str:
    return f"{100 * a / b:.2f}%" if b else ""


# ------------------------------------------------------------------------------------------------------------------------ 1. all tickets, links, conflicts, P
say("read all tickets (number, opened, resolved)")
store = paths.get_ticket_store()
files = sorted(glob.glob(str(store / "2026-W*.parquet")))
t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at", "resolved_at"]) for f in files], ignore_index=True)
assert t["number"].is_unique
t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
t = t.drop(columns=["opened_at", "resolved_at"])
assert t["opened"].notna().all()
t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600           # NaN = no resolved time; no cap, nothing left out
PULL = max(t["opened"].max(), t["resolved"].max())
period = (t["opened"].min(), t["opened"].max())
say(f"{len(t):,} tickets, opened {period[0]} .. {period[1]}")

lk = pd.read_parquet(store / "ticket_links.parquet")[["number", "pc_key_fleet"]].rename(columns={"pc_key_fleet": "pc"})
t = t.merge(lk, on="number", how="left")
tied = t["pc"].notna().to_numpy()
say(f"tied to a PC: {tied.sum():,}")

# conflicts: the same test as ew.issue_b.population._conflicts_of_week, on the tied tickets only (the step counts only those)
POP._init_link()
need = ["number", "cmdb_ci", "u_serial_number", "short_description", "description", "category", "subcategory", "u_ci_class_name"]
tied_numbers = set(t.loc[tied, "number"])
parts = []
for f in files:
    x = pd.read_parquet(f, columns=need)
    parts.append(x[x["number"].isin(tied_numbers)])
tt = pd.concat(parts, ignore_index=True)
del parts
flags = []
for ci, sn, sd, de in zip(tt["cmdb_ci"].fillna(""), tt["u_serial_number"].fillna(""), tt["short_description"].fillna(""), tt["description"].fillna("")):
    hits = set()
    ci_l = str(ci).strip().lower()
    if ci_l:
        full = pc_key(ci_l, "pc")
        if full in POP._LT.keys_ok:
            hits.add(full)
        short = POP._LT.short_to.get(ci_l.split(".")[0], [])
        if len(short) == 1:
            hits.add(short[0])
    s = str(sn).strip().lower()
    if s and s not in POP._JUNK:
        ser = POP._LT.serial_to.get(s, [])
        if len(ser) == 1:
            hits.add(ser[0])
    named = {POP._LT.name2pc[w] for w in POP._TOKEN.findall(f"{sd} {de}".lower()) if w in POP._LT.name2pc}
    if len(named) == 1:
        hits |= named
    flags.append(len(hits) > 1)
tt["conflict"] = flags
tt = tt.drop(columns=["cmdb_ci", "u_serial_number", "description"])
conf_map = dict(zip(tt["number"], tt["conflict"]))
t["conflict"] = t["number"].map(conf_map).eq(True)
noconf = tied & ~t["conflict"].to_numpy()
say(f"conflicts removed: {(tied & ~noconf).sum():,}")

# population P: the refreshed file; its tickets are matched through the ticket key
Pf = pd.read_parquet(ROOT / "results/issue_b_refresh/population/P.parquet")
cand = t.loc[noconf, "number"]
tk = pd.Series([pc_key(n, "tk") for n in cand], index=cand.index)
inP = np.zeros(len(t), bool)
inP[tk.index[tk.isin(set(Pf["tk"]))]] = True
assert int(inP.sum()) == len(Pf), (int(inP.sum()), len(Pf))
assert not (inP & ~noconf).any()
t["tk"] = ""
t.loc[tk.index, "tk"] = tk
saved = json.loads((ROOT / "results/issue_b_refresh/population/population_counts.json").read_text())
assert saved["tickets"] == len(t) and saved["tied"] == int(tied.sum()) and saved["conflicts_removed"] == int((tied & ~noconf).sum()) and saved["population"] == len(Pf), saved
say("P matches population_counts.json")

# ------------------------------------------------------------------------------------------------------------------------ 2. issue rules on P
rules_mod = POP.load_rules(config.load_contest_config("issue_b")["tickets"]["rules_file"])
cfgt = config.load_contest_config("issue_b")["tickets"]
T8, X7 = list(cfgt["target_issues"]), list(cfgt["excluded_hardware_issues"])
p = t[inP].merge(tt[["number", "short_description", "category", "subcategory", "u_ci_class_name"]], on="number", how="left").reset_index(drop=True)
assert len(p) == len(Pf)
cat, sub, ci = (p[c].fillna("").astype(str) for c in ("category", "subcategory", "u_ci_class_name"))
R = rules_mod.build(cat, sub, ci, p["short_description"].fillna("").astype(str).str.lower())
names = [r[0] for r in R]
fam = {r[0]: r[1] for r in R}
F = pd.DataFrame({r[0]: r[3].to_numpy() for r in R})
# the flags of the refreshed P file are the same flags
chk = p[["tk"]].merge(Pf, on="tk", how="left")
for i, n in enumerate(T8):
    assert (F[n].to_numpy() == chk[f"t{i}"].to_numpy(bool)).all(), n
for i, n in enumerate(X7):
    assert (F[n].to_numpy() == chk[f"x{i}"].to_numpy(bool)).all(), n
assert int(F[T8].any(axis=1).sum()) == saved["target_tickets"]
say("rule flags equal the flags of P.parquet")
DEV = T8 + X7
OTHER = [n for n in names if n not in DEV]
dev_any = F[DEV].any(axis=1).to_numpy()
oth_any = F[OTHER].any(axis=1).to_numpy()
cls = np.where(dev_any, "i", np.where(oth_any, "ii", "iii"))
any8 = F[T8].any(axis=1).to_numpy()
any7 = F[X7].any(axis=1).to_numpy()

p["day"] = p["opened"].dt.normalize()
p["sat"] = sat_of(p["day"])
p["week"] = p["sat"].dt.isocalendar().week.astype(int)
scope_of = pd.Series(PRE, index=p.index, dtype=object)
for name, (a, b) in BLOCKS.items():
    scope_of[p["week"].between(a, b)] = name
assert p["week"].between(5, 43).all()
p["block"] = scope_of
H = p["h"].to_numpy(float)
PCS = p["pc"].to_numpy()
OPEN7 = (p["resolved"].isna() & ((PULL - p["opened"]) > timedelta(days=7))).to_numpy()

# order of the issues: training block order (most to least common in the training Saturdays), the 8 first, then the 7 left-out issues
train_sats = {ref_day(w) for w in range(22, 32)}
intrain = p["sat"].isin(train_sats).to_numpy()


def order_of(group, base):
    n = {g: int((F[g].to_numpy() & intrain & base).sum()) for g in group}
    return sorted(group, key=lambda g: (-n[g], group.index(g))), n


ORD8, N8 = order_of(T8, np.ones(len(p), bool))
ORD7, N7 = order_of(X7, np.ones(len(p), bool))
PREV8 = ["Slow / unresponsive", "Driver reinstall", "Wi-Fi", "Disk space / storage", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Battery / charger"]
ORDER = ORD8 + ORD7
first = np.full(len(p), -1)
for k in range(len(ORDER) - 1, -1, -1):
    first[F[ORDER[k]].to_numpy()] = k
once = {g: first == k for k, g in enumerate(ORDER)}
say("order of the 8: " + ", ".join(ORD8))

# ------------------------------------------------------------------------------------------------------------------------ 3. funnel
Ht = t["h"].to_numpy(float)
ALL = np.ones(len(t), bool)
steps = [("a", "all tickets", ALL), ("b", "tied to a PC", tied), ("c", "conflicting links removed (two rules point to different PCs)", noconf), ("d", "population P (the PC has Orion readings before the ticket)", inP.copy())]
fun = []
prev = None
for key_, name, m in steps:
    c = cell(Ht, m)
    row = {"step": f"{key_}. {name}", "tickets": c["tickets"], "share of the step before": pct(c["tickets"], prev["tickets"]) if prev else "", "share of all": pct(c["tickets"], len(t)),
           "removed at this step": (prev["tickets"] - c["tickets"]) if prev else "", "no resolved time": c["no_resolved_time"], "total hours": c["total_hours"], "mean hours": c["mean_hours"]}
    fun.append(row)
    rec("funnel", step=key_, name=name, tickets=c["tickets"], share_of_step_before=(100 * c["tickets"] / prev["tickets"]) if prev else "", share_of_all=100 * c["tickets"] / len(t),
        removed_at_step=row["removed at this step"], no_resolved_time=c["no_resolved_time"], with_resolved_time=c["with_resolved_time"], total_hours=c["total_hours"], mean_hours=c["mean_hours"])
    prev = c
removed_rows = []
for key_, name, m in [("b-", "not tied to a PC (removed at b)", ~tied), ("c-", "conflicting links (removed at c)", tied & ~noconf), ("d-", "no Orion reading before the ticket (removed at d)", noconf & ~inP)]:
    c = cell(Ht, m)
    removed_rows.append({"removed set": name, "tickets": c["tickets"], "no resolved time": c["no_resolved_time"], "total hours": c["total_hours"], "mean hours": c["mean_hours"]})
    rec("funnel removed", step=key_, name=name, tickets=c["tickets"], no_resolved_time=c["no_resolved_time"], with_resolved_time=c["with_resolved_time"], total_hours=c["total_hours"], mean_hours=c["mean_hours"])
nP = int(inP.sum())
CP = cell(H, np.ones(len(p), bool), PCS)
sub_rows = []
split = [("e(i)", "device / hardware issues (the 8 predicted + the 7 left-out device issues)", cls == "i", "P"),
         ("e(ii)", "not about the PC itself (every other issue)", cls == "ii", "P"),
         ("e(iii)", "fitting no issue", cls == "iii", "P"),
         ("f.8", "within (i): the 8 predicted issues (each ticket once)", any8, "e(i)"),
         ("f.7", "within (i): the 7 left-out device issues (each ticket once, tickets not in the 8)", (cls == "i") & ~any8, "e(i)")]
cs = {}
for key_, name, m, base in split:
    c = cell(H, m)
    cs[key_] = c
    b = CP if base == "P" else cs["e(i)"]
    sub_rows.append({"step": f"{key_}. {name}", "tickets": c["tickets"], "share of the step before": pct(c["tickets"], b["tickets"]) + f" (of {'P' if base == 'P' else '(i)'})", "share of all": pct(c["tickets"], len(t)),
                     "share of P": pct(c["tickets"], nP), "no resolved time": c["no_resolved_time"], "total hours": c["total_hours"], "mean hours": c["mean_hours"]})
    rec("funnel", step=key_, name=name, tickets=c["tickets"], share_of_step_before=100 * c["tickets"] / b["tickets"], share_of_all=100 * c["tickets"] / len(t), no_resolved_time=c["no_resolved_time"],
        with_resolved_time=c["with_resolved_time"], total_hours=c["total_hours"], mean_hours=c["mean_hours"])
assert any7[(cls == "i") & ~any8].all()

# the 8 and the 7, each ticket once, whole funnel period
issue_once = []
for g in ORDER:
    c = cell(H, once[g], PCS)
    kind = "predicted (8)" if g in T8 else "left out (7)"
    issue_once.append({"group": kind, "issue": g, "tickets": c["tickets"], "no resolved time": c["no_resolved_time"], "total hours": c["total_hours"], "mean hours": c["mean_hours"]})

# the 10 largest non-device issues (inside (ii), a ticket counted under every non-device issue it fits; and each ticket once under its largest issue)
m2 = cls == "ii"
byflag = {n: int((F[n].to_numpy() & m2).sum()) for n in OTHER}
top = sorted(OTHER, key=lambda n: (-byflag[n], names.index(n)))
rank = {n: k for k, n in enumerate(top)}
first_o = np.full(len(p), -1)
for n in reversed(top):
    first_o[F[n].to_numpy() & m2] = rank[n]
top10 = []
for n in top[:10]:
    c = cell(H, F[n].to_numpy() & m2)
    c1 = cell(H, (first_o == rank[n]) & m2)
    top10.append({"issue": n, "family": fam[n], "tickets (fits the issue)": c["tickets"], "no resolved time": c["no_resolved_time"], "total hours": c["total_hours"], "mean hours": c["mean_hours"],
                  "tickets (each once, under its largest issue)": c1["tickets"], "hours (each once)": c1["total_hours"], "mean hours (each once)": c1["mean_hours"]})
    rec("top non-device issues", issue=n, family=fam[n], tickets=c["tickets"], no_resolved_time=c["no_resolved_time"], total_hours=c["total_hours"], mean_hours=c["mean_hours"],
        tickets_once=c1["tickets"], total_hours_once=c1["total_hours"], mean_hours_once=c1["mean_hours"])
hw_in_ii = int((m2 & F[[n for n in OTHER if fam[n] == "Hardware"]].any(axis=1).to_numpy()).sum())
hw_rules = sorted(((n, int((F[n].to_numpy() & m2).sum())) for n in OTHER if fam[n] == "Hardware"), key=lambda z: -z[1])
n_other_rules_fired = int(F[OTHER].any(axis=0).sum())

# ------------------------------------------------------------------------------------------------------------------------ 4. per issue
scopes = [WHOLE] + list(BLOCKS) + [PRE]
blockmask = {WHOLE: np.ones(len(p), bool), PRE: (p["block"] == PRE).to_numpy(), **{b: (p["block"] == b).to_numpy() for b in BLOCKS}}
res = {}


def issue_rows(basis: str):
    rows = []
    for sc in scopes:
        bm = blockmask[sc]
        for k, g in enumerate(ORDER):
            m = bm & (once[g] if basis == "once" else F[g].to_numpy())
            c = cell(H, m, PCS, OPEN7)
            res[(basis, sc, g)] = c
            rows.append({"scope": sc, "group": "predicted (8)" if g in T8 else "left out (7)", "issue": g, **c})
        groups = [("TOTAL of the 8", any8), ("TOTAL of the 7 left-out", (any7 & ~any8) if basis == "once" else any7), ("TOTAL of the 15 (each ticket once)", dev_any)]
        for gname, gm in groups:
            c = cell(H, bm & gm, PCS, OPEN7)
            res[(basis, sc, gname)] = c
            rows.append({"scope": sc, "group": "total", "issue": gname + ("" if basis == "once" or gname.startswith("TOTAL of the 15") else " (distinct tickets)"), **c})
    return pd.DataFrame(rows)


TA = issue_rows("once")
TB = issue_rows("flag")
for basis, D in (("once", TA), ("every issue it fits", TB)):
    for r in D.to_dict("records"):
        rec("per issue", basis=basis, scope=r["scope"], group=r["group"], issue=r["issue"], **{k: v for k, v in r.items() if k not in ("scope", "group", "issue")})

# ------------------------------------------------------------------------------------------------------------------------ 5. checks
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "result": "equal" if ok else "DIFFERENT", "detail": detail})
    assert ok, (name, detail)


s = {k: cell(Ht, m) for k, _, m in steps}
rem = {r["removed set"]: r for r in removed_rows}
check("tickets: all = tied + not tied", s["a"]["tickets"] == s["b"]["tickets"] + rem["not tied to a PC (removed at b)"]["tickets"], f"{s['a']['tickets']:,} = {s['b']['tickets']:,} + {rem['not tied to a PC (removed at b)']['tickets']:,}")
check("tickets: tied = after conflicts + conflicts", s["b"]["tickets"] == s["c"]["tickets"] + rem["conflicting links (removed at c)"]["tickets"], f"{s['b']['tickets']:,} = {s['c']['tickets']:,} + {rem['conflicting links (removed at c)']['tickets']:,}")
check("tickets: after conflicts = P + no reading", s["c"]["tickets"] == s["d"]["tickets"] + rem["no Orion reading before the ticket (removed at d)"]["tickets"], f"{s['c']['tickets']:,} = {s['d']['tickets']:,} + {rem['no Orion reading before the ticket (removed at d)']['tickets']:,}")
for a_, b_, r_ in (("a", "b", "not tied to a PC (removed at b)"), ("b", "c", "conflicting links (removed at c)"), ("c", "d", "no Orion reading before the ticket (removed at d)")):
    check(f"hours: step {a_} = step {b_} + removed set", abs(s[a_]["total_hours"] - s[b_]["total_hours"] - rem[r_]["total hours"]) < 1e-6, f"{s[a_]['total_hours']:,.2f} = {s[b_]['total_hours']:,.2f} + {rem[r_]['total hours']:,.2f}")
    check(f"tickets with a resolved time: step {a_} = step {b_} + removed set", s[a_]["with_resolved_time"] == s[b_]["with_resolved_time"] + rem[r_]["tickets"] - rem[r_]["no resolved time"])
check("P: (i) + (ii) + (iii) = P, tickets", cs["e(i)"]["tickets"] + cs["e(ii)"]["tickets"] + cs["e(iii)"]["tickets"] == nP, f"{cs['e(i)']['tickets']:,} + {cs['e(ii)']['tickets']:,} + {cs['e(iii)']['tickets']:,} = {nP:,}")
check("P: (i) + (ii) + (iii) = P, hours", abs(cs["e(i)"]["total_hours"] + cs["e(ii)"]["total_hours"] + cs["e(iii)"]["total_hours"] - s["d"]["total_hours"]) < 1e-6)
check("P: (i) + (ii) + (iii) = P, tickets without a resolved time", cs["e(i)"]["no_resolved_time"] + cs["e(ii)"]["no_resolved_time"] + cs["e(iii)"]["no_resolved_time"] == s["d"]["no_resolved_time"])
check("(i) = the 8 + the 7 left-out (tickets not in the 8), tickets and hours", cs["f.8"]["tickets"] + cs["f.7"]["tickets"] == cs["e(i)"]["tickets"] and abs(cs["f.8"]["total_hours"] + cs["f.7"]["total_hours"] - cs["e(i)"]["total_hours"]) < 1e-6,
      f"{cs['f.8']['tickets']:,} + {cs['f.7']['tickets']:,} = {cs['e(i)']['tickets']:,}")
check("the 15 issues, each ticket once, add up to (i)", sum(r["tickets"] for r in issue_once) == cs["e(i)"]["tickets"] and abs(sum(r["total hours"] for r in issue_once) - cs["e(i)"]["total_hours"]) < 1e-6)
check("the 8 issues, each ticket once, add up to 'the 8'", sum(r["tickets"] for r in issue_once if r["group"].startswith("predicted")) == cs["f.8"]["tickets"] == saved["target_tickets"], f"= {saved['target_tickets']:,} (target tickets of population_counts.json)")
check("every ticket of the 8 and the 7 is in exactly one 'once' row", int(sum(once[g].astype(int) for g in ORDER).max()) == 1 and int(sum(once[g].sum() for g in ORDER)) == int(dev_any.sum()))
for basis, D in (("once", TA), ("every issue it fits", TB)):
    for gname in ("TOTAL of the 15 (each ticket once)",):
        whole = D[(D["scope"] == WHOLE) & (D["issue"] == gname)].iloc[0]
        parts_ = D[(D["scope"] != WHOLE) & (D["issue"] == gname)]
        check(f"per issue ({basis}): whole period = W05-W21 + the four blocks, tickets", int(parts_["tickets"].sum()) == int(whole["tickets"]), f"{int(parts_['tickets'].sum()):,} = {int(whole['tickets']):,}")
        check(f"per issue ({basis}): whole period = W05-W21 + the four blocks, hours", abs(parts_["total_hours"].sum() - whole["total_hours"]) < 1e-6)
    for sc in scopes:
        for gname, issues in (("TOTAL of the 8", T8), ("TOTAL of the 7 left-out", X7)):
            if basis == "once":
                tot = D[(D["scope"] == sc) & (D["issue"] == gname)].iloc[0]
                sm = D[(D["scope"] == sc) & D["issue"].isin(issues)]
                check(f"per issue (once): {sc}: rows add up to {gname}", int(sm["tickets"].sum()) == int(tot["tickets"]) and abs(sm["total_hours"].sum() - tot["total_hours"]) < 1e-6)
wh = TA[(TA["scope"] == WHOLE) & (TA["issue"] == "TOTAL of the 15 (each ticket once)")].iloc[0]
check("per issue, whole period W05-W43 (31 Jan - 28 Oct) = funnel (i), tickets and hours", int(wh["tickets"]) == cs["e(i)"]["tickets"] and abs(wh["total_hours"] - cs["e(i)"]["total_hours"]) < 1e-6, f"{int(wh['tickets']):,} tickets, {wh['total_hours']:,.2f} h")
check("W05-W43 windows cover the whole funnel period", p["week"].between(5, 43).all() and period[0] >= ref_day(5) and PULL < ref_day(44), f"first ticket {period[0]}, Saturday of W05 {ref_day(5).date()}, last timestamp {PULL}")
check("tickets with no resolved time: no hours and not in the mean", all(abs(r["mean_hours"] * r["with_resolved_time"] - r["total_hours"]) < 1e-6 for r in res.values() if r["with_resolved_time"]))
# independent comparison: the refreshed ISSUE_B_TICKET_HOURS (same store, same blocks, same 8 issues, hours with unusable times left out - none are unusable in the refreshed P)
ref = pd.read_csv(ROOT / "results/issue_b_refresh/build_log/ISSUE_B_TICKET_HOURS.csv")
ref = ref[(ref["table"] == "table1") & (ref["basis"] == "primary") & ref["issue"].str.startswith("TOTAL of the 8")]
for blk in BLOCKS:
    r = ref[ref["block"] == blk]
    g = lambda metric, cap=None: float(r[(r["metric"] == metric) & ((r["cap"] == cap) if cap else r["cap"].isna())]["value"].iloc[0])
    mine = res[("once", blk, "TOTAL of the 8")]
    ok = (g("tickets") == mine["tickets"] and g("no_resolved_time") == mine["no_resolved_time"] and abs(g("hours", "uncapped") - mine["total_hours"]) < 1e-3
          and abs(g("median_hours", "uncapped") - mine["median_hours"]) < 1e-9 and abs(g("p90_hours", "uncapped") - mine["p90_hours"]) < 1e-9 and g("over_7d", "uncapped") == mine["over_7d_tickets"])
    check(f"the 8 issues, each ticket once, {blk}: equal to the refreshed ISSUE_B_TICKET_HOURS (tickets, no resolved time, hours, median, 90th percentile, over 7 days)", ok,
          f"{mine['tickets']:,} tickets, {mine['total_hours']:,.1f} h, {mine['over_7d_tickets']:,} over 7 days")
say("all checks equal")

# data quality
neg = int((t["h"] < 0).sum())
neg_h = float(t.loc[t["h"] < 0, "h"].sum())
zero = int((t["h"] == 0).sum())
neg_in_P = int((p["h"] < 0).sum())
pf_masked = int(Pf["res_hours"].isna().sum() - Pf["resolved"].isna().sum())

# ------------------------------------------------------------------------------------------------------------------------ 6. documents
L = ["# Full funnel and hours per issue", "",
     "Written for the project team. Produced by `docs/build_log/FUNNEL_AND_HOURS_scripts/funnel_and_hours.py` (one process; read-only on the data; counts, hours and issue names only: no PC name, serial, user name, ticket number or ticket text). "
     "Every number below is also in `docs/build_log/FUNNEL_AND_HOURS.csv` (column `table` tells the table).", "",
     "## Definitions", "",
     f"- **Tickets**: the active ticket store `{store.relative_to(ROOT)}` (the refreshed store of 28 Oct), {len(t):,} tickets, each counted once (ticket numbers are unique). **Period**: opened {period[0]:%Y-%m-%d %H:%M} to {period[1]:%Y-%m-%d %H:%M}, i.e. 31 Jan to 28 Oct 2026 (the pull ended on 28 Oct, 10:36). No ticket of the store is left out of the period.",
     f"- **Tied to a PC**: `ticket_links.parquet` of the store gives a PC key. **Conflicting links**: two of the linking rules (full name, short name, serial, name in the text) that fire point at different PCs; the test is the one of `ew.issue_b.population` (run here on the tied tickets). **Population P**: `results/issue_b_refresh/population/P.parquet` ({len(Pf):,} tickets); the PC has an Orion telemetry reading on a day before the ticket was opened. P equals tied minus conflicts minus the tickets whose PC has no earlier reading, and equals `population_counts.json` of the refresh ({saved['tickets']:,} / {saved['tied']:,} / {saved['conflicts_removed']:,} / {saved['population']:,}).",
     "- **Issues**: the rules of `docs/eda/issues/scripts/issue_rules.py`, unchanged (title words, category, subcategory, CI class); a ticket can fit several issues. **Device / hardware issues** = the 8 predicted issues (" + ", ".join(T8) + ") plus the 7 left-out device issues (" + ", ".join(X7) + "). **Not about the PC itself** = a ticket that fits at least one of the other rules (" + f"{len(OTHER)} rules, {n_other_rules_fired} of them fire in P) and no device issue. **Fitting no issue** = no rule fires. A ticket that fits a device issue and a non-device issue goes to device / hardware.",
     f"- **Hours** = resolved_at minus opened_at in hours, summed over the tickets, **no cap and nothing left out**. A ticket with no resolved time is counted as a ticket, has no hours, and is not in the mean. **Mean** = total hours / tickets with a resolved time. Median and 90th percentile (linear interpolation) are over the tickets with a resolved time. Data notes: {neg} tickets of the store have a resolved time before the opened time ({neg_h:+.2f} h in all; {neg_in_P} of them in P) and {zero:,} have exactly 0 h; they are included as they are. The earlier documents (ISSUE_B_TICKET_HOURS) left out 'unusable' resolved times (negative, opened before 2026, or after the pull); in the refreshed P that rule leaves out {pf_masked} tickets, so for P their hours and the ones here are the same (checked below).",
     "- **Blocks** (as in ISSUE_B_TICKET_HOURS): the block of the Saturday window the ticket opens in (window = Saturday S up to S+7 days). Train W22-W31 = tickets opened Sat 30 May to Fri 7 Aug; validation W32-W36 = Sat 8 Aug to Fri 11 Sep; test W37-W41 = Sat 12 Sep to Fri 16 Oct; "
     "live W42-W43 = Sat 17 Oct to the end of the pull (28 Oct). Window W05 starts on Saturday 31 Jan and window W43 on Saturday 24 Oct, so **the whole period W05-W43 is exactly the funnel period, 31 Jan - 28 Oct**. "
     "Tickets of the windows W05-W21 (31 Jan - 29 May) belong to no block and are shown on their own line so that everything adds up.",
     f"- **Each ticket once** = under its first issue in training-block order. The 8 predicted issues come first, in the order of their ticket counts in the training Saturdays: {', '.join(ORD8)}" + (" (the same order as in ISSUE_B_RAW_COUNTS / ISSUE_B_TICKET_HOURS)" if ORD8 == PREV8 else " (**different from the earlier order**: " + ", ".join(PREV8) + ")") + f". The 7 left-out issues follow, in the order of their ticket counts in the same Saturdays: {', '.join(ORD7)}. A ticket that fits one of the 8 is never counted under a left-out issue. **Every issue it fits** = a ticket is counted in each issue it fits (the rows add up to more than the tickets).",
     f"- **Open over 7 days**: tickets with a resolved time more than 168 h after opening (count and hours); and, in a separate column, tickets with no resolved time that have been open more than 7 days at the end of the pull ({PULL:%d %b %H:%M}); these have no hours.", ""]
L += ["## 1. Funnel (each ticket counted once; 31 Jan to 28 Oct 2026)", "", "Shares: 'of the step before' and 'of all' (all = step a). Hours: sum of resolved_at - opened_at, no cap; mean = total / tickets with a resolved time.", ""]
FD = pd.DataFrame(fun)
L += md(FD, {"total hours": 1, "mean hours": 2}) + ["", "Tickets removed at each step (the same rows seen from the other side):", ""] + md(pd.DataFrame(removed_rows), {"mean hours": 2}) + [""]
L += ["### e and f. Split of population P (" + f"{nP:,} tickets)", "", "(i), (ii), (iii) add up to P; the 8 and the 7 add up to (i). 'share of P' is added for reading.", ""]
L += md(pd.DataFrame(sub_rows), {"mean hours": 2}) + [""]
L += ["### f. Within device / hardware (i), each ticket once, whole period", "", "(order = the order of 'each ticket once'; 'tickets' of the 8 add up to the line f.8, of the 7 to f.7)", ""]
L += md(pd.DataFrame(issue_once), {"mean hours": 2}) + [""]
L += ["### The 10 largest non-device issues (inside (ii), not about the PC itself)", "",
      "Ranked by tickets that fit the issue (a ticket that fits several non-device issues is in each, so the first block of columns adds up to more than (ii)); the last three columns put each ticket under its largest issue only.", ""]
L += md(pd.DataFrame(top10), {"mean hours": 2, "mean hours (each once)": 2}) + [""]
L += [f"Note on the definition of 'device': only the 8 + 7 issues count as device issues, as asked. {hw_in_ii:,} of the {cs['e(ii)']['tickets']:,} tickets of (ii) fit a rule of the family 'Hardware' of the rule file that is not among the 15 (largest: " + ", ".join(f"{n} {k:,}" for n, k in hw_rules[:6]) + "); they stay in (ii).", ""]

dcols = ["scope", "issue", "tickets", "distinct_pcs", "no_resolved_time", "total_hours", "mean_hours", "median_hours", "p90_hours", "over_7d_tickets", "over_7d_hours", "unresolved_open_over_7d"]
head = {"scope": "scope", "issue": "issue", "tickets": "tickets", "distinct_pcs": "distinct PCs", "no_resolved_time": "no resolved time", "total_hours": "total hours", "mean_hours": "mean h", "median_hours": "median h",
        "p90_hours": "90th pct h", "over_7d_tickets": "over 7 days (resolved)", "over_7d_hours": "hours of those", "unresolved_open_over_7d": "no resolved time, open over 7 days"}
L += ["## 2. Per issue: the 8 predicted and the 7 left-out device issues", "",
      "Scopes: the whole period W05-W43 (31 Jan - 28 Oct), the four blocks, and W05-W21 (before the blocks). 'Over 7 days' = tickets resolved more than 168 h after opening, with their hours; the last column counts the tickets with no resolved time that were open more than 7 days at the end of the pull.", "",
      "### 2a. Each ticket once (under its first issue in training-block order)", ""]
for sc in scopes:
    d = TA[TA["scope"] == sc]
    L += [f"**{sc}**", ""] + md(d[dcols].rename(columns=head).drop(columns=["scope"]), {"mean h": 2, "median h": 2, "90th pct h": 1}) + [""]
L += ["### 2b. Counted under every issue it fits", "", "(a ticket that fits two issues is in both rows; the TOTAL rows count each ticket once; 'TOTAL of the 7 left-out' here counts every ticket that fits at least one of the 7, also when it fits one of the 8)", ""]
for sc in scopes:
    d = TB[TB["scope"] == sc]
    L += [f"**{sc}**", ""] + md(d[dcols].rename(columns=head).drop(columns=["scope"]), {"mean h": 2, "median h": 2, "90th pct h": 1}) + [""]
L += ["## 3. Do the totals add up?", "", "All checks are run by the script and it stops if one is different. Result:", ""] + md(pd.DataFrame(checks)) + [""]
L += ["Reading of the checks: from step a to step d every removed ticket is accounted for, in tickets, in tickets with a resolved time and in hours; (i), (ii) and (iii) add up to P and the 8 and the 7 left-out issues to (i); the per-issue tables (each ticket once) add up to the group totals, the four blocks plus W05-W21 add up to the whole period, and the whole period equals the funnel line (i). "
      "The 8 issues alone equal the 'target tickets' of the refreshed population counts, and the issue flags of this script equal the flags stored in P.parquet for every ticket and every one of the 15 issues.", ""]
(OUT / "FUNNEL_AND_HOURS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
pd.DataFrame(ROWS).to_csv(OUT / "FUNNEL_AND_HOURS.csv", index=False)
say(f"written FUNNEL_AND_HOURS.md ({len(L)} lines) and .csv ({len(ROWS)} rows)")
