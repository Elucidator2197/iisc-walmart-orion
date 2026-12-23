"""Local check of the user-to-PC map of job F (step 10c: written, NOT run; it runs after the second VPN session, no network).

For the tickets that rules 1-3 of ew.cases.link already tie to a PC (link_v5 = full name, short name or serial; the PC is pc_key_v5) it measures how often the ticket's caller is the primary
user, or the last logged-in user, of THAT PC on the day the ticket was opened:
  - the caller field (caller_id) is joined to the map's values directly: lower-cased and trimmed as job F did (users.normalise) and in its key form (users.key_form), no salt, no hash;
  - the map is the change rows of job F turned into intervals (a value holds from its change day to the day before the next change row of the PC, or to the last day of the pull);
  - match rate = tickets whose caller equals the primary (last) user of the ticket's PC on the ticket day, among tickets whose PC has a map row that day; reported for the full value
    and for the key form, by link rule and by month, next to a chance level (the same tickets with their PC drawn at random from the tickets of the same ISO week; seed 7);
  - how many PCs a caller is the primary user of on the day (0, 1, 2, 3 or more) for the tickets that were linked and for those that were not: counts only, nothing is linked by this step;
  - the format of the two sides: caller values and the map's format profile (share with '@', with a backslash, with a space, mean length), counts only.
The map holds the user values (data/raw only) and the tickets hold the callers: both are used in memory, only counts are written. No user name goes to docs/ or reports/. Output docs/build_log/USERS_LINK_CHECK.md and .csv.

  python -m ew.vpn rebuild-users
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.vpn import core as K
from ew.vpn import users as U

RULES_1_TO_3 = ("full name", "short name", "serial")
SEED = 7


def read_map(users_dir: Path) -> pd.DataFrame:
    """The change rows of job F (host, day, primary, primary_key, last, last_key), all weeks."""
    parts = [pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted(Path(users_dir).glob("2026-W*.csv.gz"))]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=U.HEADER)


def to_pc_keys(m: pd.DataFrame, log: Callable[..., None] = print) -> pd.DataFrame:
    """Host names -> the pc_key of the registry (as rebuild_orion.convert_history); hosts that are not in the registry are dropped."""
    from ew.detectors.log import l0
    reg = l0.registry_groups()
    keys = set(reg["pc_key"])
    mp = l0.names_to_pc_keys(m["host"].unique().tolist(), reg)
    out = m.assign(pc_key=m["host"].map(mp.where(mp.isin(keys)))).dropna(subset=["pc_key"]).drop(columns="host")
    log(f"user map: {len(m):,} change rows, {len(out):,} for registry PCs")
    return out


def caller_values(values: pd.Series) -> pd.DataFrame:
    """caller -> (the value lower-cased and trimmed, its key form), in memory; '' when empty. The same rules as job F (users.normalise / users.key_form)."""
    cache: Dict[str, tuple] = {}
    v, k = [], []
    for x in values.fillna("").astype(str):
        if x not in cache:
            cache[x] = (U.normalise(x) or "", U.key_form(x) or "")
        v.append(cache[x][0])
        k.append(cache[x][1])
    return pd.DataFrame({"caller_v": v, "caller_k": k}, index=values.index)


def intervals(m: pd.DataFrame, end: Optional[str] = None) -> pd.DataFrame:
    """Change rows -> (pc_key, d0, d1, primary, primary_key, last, last_key): a value holds from d0 to d1 (the day before the PC's next change row, or `end`, the last day of the pull)."""
    m = m.copy()
    m["d0"] = pd.to_datetime(m["day"])
    m = m.sort_values(["pc_key", "d0"]).drop_duplicates(["pc_key", "d0"], keep="last")
    nxt = m.groupby("pc_key")["d0"].shift(-1)
    m["d1"] = (nxt - pd.Timedelta(days=1)).fillna(pd.Timestamp(end) if end else m["d0"].max())
    return m.drop(columns=["day"])


def _state(tk: pd.DataFrame, iv: pd.DataFrame) -> pd.DataFrame:
    """The map row of each ticket's PC on the ticket day (NaN when none): merge_asof on d0, then the d1 test."""
    t = tk.sort_values("day").copy()
    t["day"] = pd.to_datetime(t["day"])
    j = pd.merge_asof(t, iv.sort_values("d0")[["pc_key", "d0", "d1", "primary", "primary_key", "last", "last_key"]], left_on="day", right_on="d0", by="pc_key", direction="backward")
    ok = j["d0"].notna() & (j["day"] <= j["d1"])
    for c in ("primary", "primary_key", "last", "last_key"):
        j[c] = j[c].where(ok)
    j["has_state"] = ok
    return j


def _rate(sel: pd.Series, n: int) -> float:
    return round(100 * float(sel.sum()) / n, 1) if n else float("nan")


def match_table(j: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for g, d in j[j["has_state"]].groupby(by, sort=True):
        n = len(d)
        ck = d["caller_k"] != ""
        rows.append({by: g, "tickets with a map row": n,
                     "caller = primary user, % (value)": _rate((d["caller_v"] == d["primary"]) & (d["caller_v"] != ""), n),
                     "caller = primary user, % (key form)": _rate((d["caller_k"] == d["primary_key"]) & ck, n),
                     "caller = last logged-in user, % (value)": _rate((d["caller_v"] == d["last"]) & (d["caller_v"] != ""), n),
                     "caller = last logged-in user, % (key form)": _rate((d["caller_k"] == d["last_key"]) & ck, n),
                     "caller = either, % (key form)": _rate(((d["caller_k"] == d["primary_key"]) | (d["caller_k"] == d["last_key"])) & ck, n)})
    return pd.DataFrame(rows)


def chance(j: pd.DataFrame, iv: pd.DataFrame, seed: int = SEED) -> Dict[str, float]:
    """The same tickets with the PC drawn at random from the tickets of the same ISO week: the share of key-form matches by chance."""
    rng = np.random.RandomState(seed)
    t = j[["pc_key", "day", "caller_k", "caller_v"]].copy()
    wk = t["day"].dt.strftime("%G-W%V")
    shuffled = t["pc_key"].copy()
    for _, idx in t.groupby(wk).groups.items():
        shuffled.loc[idx] = rng.permutation(t.loc[idx, "pc_key"].to_numpy())
    r = _state(t.assign(pc_key=shuffled), iv)
    d = r[r["has_state"]]
    n = len(d)
    ck = d["caller_k"] != ""
    return {"tickets": n, "primary_key_pct": _rate((d["caller_k"] == d["primary_key"]) & ck, n), "last_key_pct": _rate((d["caller_k"] == d["last_key"]) & ck, n)}


def users_per_caller(tk: pd.DataFrame, iv: pd.DataFrame) -> pd.DataFrame:
    """For each ticket (any link): the number of PCs of which the caller is the primary user on the ticket day (key form): 0, 1, 2, 3 or more. Counts only."""
    t = tk[tk["caller_k"] != ""][["day", "caller_k"]].copy()
    t["day"] = pd.to_datetime(t["day"])
    j = t.reset_index().merge(iv[["pc_key", "d0", "d1", "primary_key"]], left_on="caller_k", right_on="primary_key", how="left")
    j = j[(j["d0"] <= j["day"]) & (j["day"] <= j["d1"])]
    n = j.groupby("index")["pc_key"].nunique().reindex(t.index, fill_value=0)
    return n.clip(upper=3).value_counts().sort_index().rename_axis("PCs the caller is the primary user of").reset_index(name="tickets")


def format_rows(callers: pd.Series, profile: Optional[pd.DataFrame]) -> pd.DataFrame:
    """Share of the caller values with '@', with a backslash, with a space, and the mean length; next to the map's profile (counts from job F). No value is shown."""
    v = callers.fillna("").astype(str).str.strip().str.lower()
    v = v[v != ""]
    n = max(1, len(v))
    rows = [{"side": "ticket caller_id", "values": len(v), "with @ %": round(100 * v.str.contains("@").sum() / n, 1), "with backslash %": round(100 * v.str.contains("\\\\", regex=False).sum() / n, 1),
             "with space %": round(100 * v.str.contains(" ").sum() / n, 1), "mean length": round(float(v.str.len().mean()), 1)}]
    if profile is not None:
        for r in profile.itertuples(index=False):
            nf = max(1.0, float(r.n_filled))
            rows.append({"side": f"map {r.column} (job F)", "values": int(float(r.n_filled)), "with @ %": round(100 * float(r.n_at) / nf, 1), "with backslash %": round(100 * float(r.n_backslash) / nf, 1),
                         "with space %": round(100 * float(r.n_space) / nf, 1), "mean length": round(float(r.mean_length), 1)})
    return pd.DataFrame(rows)


def check(m: pd.DataFrame, tickets: pd.DataFrame, profile: Optional[pd.DataFrame] = None, window: Optional[tuple] = None) -> Dict[str, pd.DataFrame]:
    """The tables. m: pc_key, day, primary, primary_key, last, last_key. tickets: pc_key (pc_key_v5 or empty), day (opened), caller (caller_id), link (link_v5). window = (first, last) day of the
    pull (configs/vpn_pull.yaml users)."""
    u = K.settings()["users"]
    first, last = window or (u["from_day"], u["to_day"])
    iv = intervals(m, last)
    lo, hi = pd.Timestamp(first), pd.Timestamp(last)
    tk = tickets.reset_index(drop=True).copy()
    tk["pc_key"] = tk["pc_key"].astype(object)          # the ticket store holds the key as the pandas string type, the map as text objects: merge_asof needs the same type
    iv["pc_key"] = iv["pc_key"].astype(object)
    tk["day"] = pd.to_datetime(tk["day"])
    tk = tk[(tk["day"] >= lo) & (tk["day"] <= hi)]
    tk = pd.concat([tk, caller_values(tk["caller"])], axis=1)
    linked = tk[tk["link"].isin(RULES_1_TO_3) & tk["pc_key"].notna() & (tk["pc_key"] != "")].copy()
    j = _state(linked, iv)
    j["rule"] = j["link"]
    j["month"] = j["day"].dt.strftime("%Y-%m")
    out: Dict[str, pd.DataFrame] = {}
    summary = [{"what": "tickets opened in the map's days", "tickets": len(tk)},
               {"what": "tied to a PC by rules 1-3 (full name, short name, serial)", "tickets": len(linked)},
               {"what": "of those, the PC has a map row on the ticket day", "tickets": int(j["has_state"].sum())},
               {"what": "of those, the caller field is not empty", "tickets": int((j["has_state"] & (j["caller_v"] != "")).sum())}]
    out["tickets used"] = pd.DataFrame(summary)
    tot = match_table(j.assign(all="all tickets of rules 1-3"), "all")
    out["match rate, all"] = tot
    out["match rate, by link rule"] = match_table(j, "rule")
    out["match rate, by month of the ticket"] = match_table(j, "month")
    c = chance(j, iv)
    out["chance level (PC drawn at random from the tickets of the same ISO week)"] = pd.DataFrame([{"tickets with a map row": c["tickets"], "caller = primary user, % (key form)": c["primary_key_pct"], "caller = last logged-in user, % (key form)": c["last_key_pct"]}])
    unl = tk[~tk.index.isin(linked.index)]
    out["PCs the caller is the primary user of on the ticket day (tickets tied by rules 1-3)"] = users_per_caller(linked, iv)
    out["PCs the caller is the primary user of on the ticket day (all other tickets; counts only, nothing is linked)"] = users_per_caller(unl, iv)
    out["format of the two sides"] = format_rows(tk["caller"], profile)
    return out


def load_tickets(weeks: Optional[List[str]] = None) -> pd.DataFrame:
    """From the current ticket store: pc_key (pc_key_v5), day (opened), caller (caller_id), link (link_v5). Read only."""
    from ew.core import paths
    d = paths.get_ticket_store()
    cols = ["pc_key_v5", "opened_at_ts", "caller_id", "link_v5"]
    parts = [pd.read_parquet(f, columns=cols) for f in sorted(d.glob("2026-W*.parquet")) if not weeks or f.stem in weeks]
    t = pd.concat(parts, ignore_index=True)
    t = t.rename(columns={"pc_key_v5": "pc_key", "caller_id": "caller", "link_v5": "link"})
    t["day"] = pd.to_datetime(t["opened_at_ts"]).dt.normalize()
    return t.drop(columns="opened_at_ts").dropna(subset=["day"])


def run(log: Callable[..., None] = print) -> Dict[str, Any]:
    from ew.core import paths
    from ew.vpn import refresh_compare as RC
    udir = U.out_dir()
    m = to_pc_keys(read_map(udir), log)
    prof_p = udir / "_format_profile.csv"
    profile = pd.read_csv(prof_p) if prof_p.exists() else None
    tables = check(m, load_tickets(), profile)
    docs = paths.get_build_log_dir()
    RC.write_compare(tables, docs / "USERS_LINK_CHECK.md", docs / "USERS_LINK_CHECK.csv",
                     "How often the caller of a ticket is the primary user (ad_primary_user) or the last logged-in user of the PC the ticket is already tied to by rules 1-3, on the day the ticket was opened. "
                     "The map (job F) holds the user values as they are, lower-cased and trimmed, in data/raw only; they are joined to the callers directly in memory. 'Key form' = the text after the last backslash and before the first @. "
                     "Counts only; no user name; no ticket is linked by this check.", title="User-to-PC map: link check")
    log("written docs/build_log/USERS_LINK_CHECK.md / .csv")
    return {"tables": {k: len(v) for k, v in tables.items()}}
