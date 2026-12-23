"""Steps 1-3 of link_v2: link tickets through the caller's PC and measure it.

For every ticket of the active store (W05-W44 files, 3,998,450 tickets) the caller field is turned into its key form and looked up in the user map for the ticket's opening day by two rules:
  last     the PC of which the caller is the last logged-in user that day;
  primary  the PC of which the caller is the primary user that day.
A rule links a ticket only when exactly one Windows registry PC has the caller on the day (two or more = the caller used several PCs that day = dropped).
Check set  = tickets already tied by rules 1-3 (full name, short name, serial: link_v5 with pc_key_v5): how often each rule picks the same PC.
Extra set  = tickets that no current rule ties to a PC (ticket_links has no PC) but a caller rule does; they become P tickets when the PC has an Orion reading on a day before the ticket opened, as P.
Both sets are written (results/link_v2/links/check.parquet and extras.parquet) with a salted ticket key, the PC key, the block, the issue flags of the unchanged issue rules and the hours; no caller, name or number.
"""

from __future__ import annotations

import time
from typing import Dict, List

import numpy as np
import pandas as pd

from ew.core import paths
from ew.core import config
from ew.core.privacy import key as pc_key
from ew.issue_b import population as POP
from ew.link_v2 import settings as S
from ew.link_v2 import usermap as UM
from ew.vpn import users as U

COLS = ["number", "caller_id", "opened_at_ts", "resolved_at", "category", "subcategory", "u_ci_class_name", "short_description", "link_v5", "pc_key_v5"]
RESOLVED_BEFORE = "2026-10-29"
CHECK_RULES = ("full name", "short name", "serial")


def ldir():
    return S.sub("links")


def flags_of(df: pd.DataFrame, rules_mod, tk_cfg) -> pd.DataFrame:
    cat = df["category"].fillna("").astype(str)
    sub = df["subcategory"].fillna("").astype(str)
    ci = df["u_ci_class_name"].fillna("").astype(str)
    title = df["short_description"].fillna("").astype(str).str.lower()
    rules = {r[0]: r[3].to_numpy() for r in rules_mod.build(cat, sub, ci, title)}
    out = pd.DataFrame(index=df.index)
    for i, n in enumerate(tk_cfg["target_issues"]):
        out[f"t{i}"] = rules[n]
    for i, n in enumerate(tk_cfg["excluded_hardware_issues"]):
        out[f"x{i}"] = rules[n]
    return out


def run(log=S.log) -> Dict[str, int]:
    t0 = time.time()
    S.check_disk("link_v2 links")
    cfg = config.load_contest_config("issue_b")["tickets"]
    rules_mod = POP.load_rules(cfg["rules_file"])
    log("link_v2 steps 1-3: user map (about 18 million change rows) then the 33 weekly ticket files; estimate about 12 min, 1 GB of disk, 8 GB of memory; free disk %.1f GB" % S.free_gb())
    um = UM.UserMap(log)
    first = POP.first_reading_day()
    tl = pd.read_parquet(paths.get_ticket_store() / "ticket_links.parquet")[["number", "pc_key_fleet"]]
    tl_idx = tl.set_index("number")["pc_key_fleet"]
    cache: Dict[str, tuple] = {}
    chk_parts: List[pd.DataFrame] = []
    ext_parts: List[pd.DataFrame] = []
    totals = {"tickets": 0, "tied": 0, "unlinked": 0, "unlinked_with_caller_key": 0}
    files = sorted(paths.get_ticket_store().glob("2026-W*.parquet"))
    for f in files:
        t = pd.read_parquet(f, columns=COLS)
        n0 = len(t)
        t["fleet_pc"] = t["number"].map(tl_idx)
        t["opened"] = pd.to_datetime(t["opened_at_ts"], errors="coerce")
        t = t[t["opened"].notna()].copy()
        cv = t["caller_id"].fillna("").astype(str)
        k = cv.map(lambda x: cache.setdefault(x, (U.normalise(x) or "", U.key_form(x) or ""))[1])
        t["caller_key"] = k
        t["caller_space"] = cv.str.contains(" ")
        t["day"] = t["opened"].dt.normalize()
        kk = t["caller_key"].where(t["caller_key"] != "", None).fillna("\u0000")
        for rule in ("last", "primary"):
            pc, cnt = um.lookup(rule, kk, t["day"])
            t[f"{rule}_pc"] = um.pc_key(pc)
            t[f"{rule}_n"] = cnt
            for sfx, dd in (("m1", -1), ("p1", 1)):                         # the same rule on the day before / after (stability of the link)
                pc2, cnt2 = um.lookup(rule, kk, t["day"] + pd.Timedelta(days=dd))
                t[f"{rule}_pc_{sfx}"] = um.pc_key(pc2)
                t[f"{rule}_n_{sfx}"] = cnt2
        tied = t["fleet_pc"].notna()
        totals["tickets"] += n0
        totals["tied"] += int(tied.sum())
        unl = ~tied
        totals["unlinked"] += int(unl.sum())
        totals["unlinked_with_caller_key"] += int((unl & (t["caller_key"] != "")).sum())
        chk = t["link_v5"].isin(CHECK_RULES) & t["pc_key_v5"].notna()
        ext = unl & (t["caller_key"] != "") & ((t["last_n"] == 1) | (t["primary_n"] == 1))
        sel = t[chk | ext].copy()
        if len(sel):
            sel["set"] = np.where(chk[sel.index], "check", "extra")
            fl = flags_of(sel, rules_mod, cfg)
            sel = pd.concat([sel, fl], axis=1)
            sel["tk"] = [pc_key(n, "tk") for n in sel["number"]]
            res = pd.to_datetime(sel["resolved_at"], errors="coerce")
            h = (res - sel["opened"]).dt.total_seconds() / 3600
            bad = (h < 0) | (sel["opened"] < "2026-01-01") | (res >= RESOLVED_BEFORE)
            sel["res_hours"] = h.where(~bad)
            sel["has_resolved"] = res.notna()
            sat = S.saturday_of(sel["opened"])
            sel["sat"] = sat
            sel["week"] = S.week_of_saturday(sat)
            sel["block"] = [S.block_of_week(w) if s.year == 2026 else "other" for w, s in zip(sel["week"], sat)]
            keep = ["set", "tk", "link_v5", "pc_key_v5", "fleet_pc", "last_pc", "last_n", "primary_pc", "primary_n", "last_pc_m1", "last_n_m1", "last_pc_p1", "last_n_p1", "primary_pc_m1", "primary_n_m1", "primary_pc_p1", "primary_n_p1", "opened", "sat", "week", "block", "res_hours", "has_resolved", "caller_space"] + \
                   [c for c in sel.columns if c[0] in "tx" and c[1:].isdigit()]
            sel = sel[keep]
            sel["first_reading_ok_last"] = (sel["last_pc"].map(first) < sel["opened"].dt.normalize()).fillna(False)
            sel["first_reading_ok_primary"] = (sel["primary_pc"].map(first) < sel["opened"].dt.normalize()).fillna(False)
            sel["first_reading_ok_tied"] = (sel["pc_key_v5"].map(first) < sel["opened"].dt.normalize()).fillna(False)
            chk_parts.append(sel[sel["set"] == "check"])
            ext_parts.append(sel[sel["set"] == "extra"])
        log(f"  {f.stem}: {n0:,} tickets, {int(chk.sum()):,} in the check set, {int(ext.sum()):,} extra; {time.time() - t0:.0f} s")
    # the check set needs the rule PC of EVERY check ticket, also those where the rule found none: it is in the kept columns (last_pc / primary_pc and the counts)
    pd.concat(chk_parts, ignore_index=True).to_parquet(ldir() / "check.parquet", index=False, compression="zstd")
    pd.concat(ext_parts, ignore_index=True).to_parquet(ldir() / "extras.parquet", index=False, compression="zstd")
    pd.DataFrame([totals]).to_csv(S.report_dir() / "link_totals.csv", index=False)
    log(f"links done in {time.time() - t0:.0f} s; {totals}; free disk {S.free_gb():.1f} GB")
    return totals
