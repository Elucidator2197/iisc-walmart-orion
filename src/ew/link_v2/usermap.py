"""The user map of job F as a daily lookup: for a (user key, day), the PC(s) of which that user is the LAST logged-in user, or the PRIMARY user, on that day.

Change rows (host, day, primary, primary_key, last, last_key) -> registry PCs of Windows (hosts of the map that are not registry PCs, or whose registry operating system is not Windows, are dropped) ->
intervals (a value holds from its change day to the day before the PC's next change row, or to the last day of the pull) -> one row per PC and day for each rule. For a (key, day) the rule gives a PC when
exactly one PC has that key on the day; two or more PCs = the caller used several PCs that day = no link (counted). Key form = the text after the last backslash and before the first @ (users.key_form).
User values are read in memory only; nothing of them is written.
"""

from __future__ import annotations

import time
from typing import Callable, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import paths
from ew.link_v2 import settings as S
from ew.vpn import rebuild_users as RU
from ew.vpn import users as U

NDAY = (S.MAP_LAST - S.MAP_FIRST).days + 1
SH = 10                                                      # combined key = user code * 512 + day index (day index < 512)


def windows_registry() -> pd.Series:
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "operating_system"])
    ok = reg["operating_system"].astype(str).str.startswith("Windows")
    return reg.loc[ok, "pc_key"]


class UserMap:
    """Daily lookup tables for the two rules."""

    def __init__(self, log: Callable[[str], None] = S.log):
        t0 = time.time()
        files = sorted(U.out_dir().glob("2026-W*.csv.gz"))
        parts = [pd.read_csv(f, usecols=["host", "day", "primary_key", "last_key"], dtype=str, keep_default_na=False) for f in files]
        m = pd.concat(parts, ignore_index=True)
        log(f"user map: {len(m):,} change rows from {len(files)} weekly files; free disk {S.free_gb():.1f} GB")
        from ew.detectors.log import l0
        reg = l0.registry_groups()
        mp = l0.names_to_pc_keys(m["host"].unique().tolist(), reg)
        win = set(windows_registry())
        pck = m["host"].map(mp.where(mp.isin(set(reg["pc_key"])) & mp.isin(win)))
        n_all = len(m)
        m = m.assign(pc_key=pck).dropna(subset=["pc_key"]).drop(columns="host")
        log(f"  {len(m):,} of {n_all:,} change rows are for Windows registry PCs ({m['pc_key'].nunique():,} PCs)")
        m["d0"] = ((pd.to_datetime(m["day"]) - S.MAP_FIRST).dt.days).astype(np.int32)
        m = m.sort_values(["pc_key", "d0"], kind="mergesort").drop_duplicates(["pc_key", "d0"], keep="last")
        pc_codes, pc_index = pd.factorize(m["pc_key"])
        m["pc"] = pc_codes.astype(np.int32)
        nxt = m.groupby("pc")["d0"].shift(-1)
        m["d1"] = (nxt - 1).fillna(NDAY - 1).astype(np.int32)
        self.pc_index = pc_index.astype(object)
        self.n_pc = len(pc_index)
        self.m = m.drop(columns=["day", "pc_key"])
        # key codes shared by both columns
        allk = pd.Index(pd.unique(np.concatenate([self.m["last_key"].to_numpy(dtype=object), self.m["primary_key"].to_numpy(dtype=object)])))
        self.keys = allk
        self.code = {"last": allk.get_indexer(self.m["last_key"]), "primary": allk.get_indexer(self.m["primary_key"])}
        blank = allk.get_loc("") if "" in allk else -2
        for r in self.code:
            self.code[r] = np.where(self.code[r] == blank, -1, self.code[r])
        self.tab: Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        for rule in ("last", "primary"):
            self.tab[rule] = self._daily(rule)
            log(f"  rule '{rule}': {len(self.tab[rule][0]):,} (user, day) cells; {int((self.tab[rule][2] > 1).sum()):,} with 2+ PCs; {time.time() - t0:.0f} s")

    def _daily(self, rule: str):
        """Sorted (user*512 + day) cells with the number of PCs and the PC (the first when several)."""
        code = self.code[rule]
        ok = code >= 0
        d0, d1, pc = self.m["d0"].to_numpy()[ok], self.m["d1"].to_numpy()[ok], self.m["pc"].to_numpy()[ok]
        k = code[ok].astype(np.int64)
        ln = (d1 - d0 + 1).astype(np.int64)
        rep = np.repeat(np.arange(len(k)), ln)
        off = np.arange(ln.sum()) - np.repeat(np.cumsum(ln) - ln, ln)
        comb = (k[rep] << SH) + (d0[rep] + off)
        pcs = pc[rep]
        del rep, off
        order = np.argsort(comb, kind="stable")
        comb, pcs = comb[order], pcs[order]
        u, first, cnt = np.unique(comb, return_index=True, return_counts=True)
        return u, pcs[first], cnt

    def lookup(self, rule: str, keys: pd.Series, days: pd.Series) -> Tuple[np.ndarray, np.ndarray]:
        """(PC index or -1, number of PCs of that user that day: 0 = none) for tickets with caller key form `keys` opened on `days`."""
        u, pc, cnt = self.tab[rule]
        kc = self.keys.get_indexer(keys)
        di = (pd.to_datetime(days) - S.MAP_FIRST).dt.days.to_numpy()
        ok = (kc >= 0) & (di >= 0) & (di < NDAY)
        comb = np.where(ok, (kc.astype(np.int64) << SH) + di, -1)
        pos = np.searchsorted(u, comb)
        pos = np.minimum(pos, len(u) - 1)
        hit = ok & (u[pos] == comb)
        return np.where(hit, pc[pos], -1), np.where(hit, cnt[pos], 0)

    def pc_key(self, pc: np.ndarray) -> np.ndarray:
        return np.where(pc >= 0, self.pc_index[np.maximum(pc, 0)], None)
