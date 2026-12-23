"""Steps 2-4 of link_v2: accuracy of the caller rules against the name and serial links, the extra tickets and hours, and the decision. Counts, hours and shares only.

Only tickets of the windows W05-W36 are used (tickets opened up to the end of the validation window); no ticket of the test weeks W37-W41 or the live weeks W42-W43 is counted. Blocks: train W22-W31,
validation W32-W36, 'before' W05-W21.
Accuracy = among the check-set tickets for which a rule gives a PC (exactly one Windows registry PC has the caller that day), the share where that PC is the PC of the name / serial link. Recall = the same
count over ALL check-set tickets. Intervals: 95%, 1,000 resamples of PCs.
Variants (extra, not in the brief): 'stable' = the same unique last-user PC on the day before, the day and the day after; 'agree' = last and primary rule give the same PC; 'stable and agree'.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.core import config
from ew.frame_v3b import settings as FS
from ew.link_v2 import settings as S

BLOCKS = ["before", "train", "validation"]
MAXW = 36
RULES = ["last", "primary"]
VARIANTS = ["stable", "agree", "stable and agree"]
SHORT = dict(zip(S.ISSUES, S.SHORT))


def block_name(w: pd.Series) -> pd.Series:
    return pd.Series(np.where(w <= 21, "before", np.where(w <= 31, "train", "validation")), index=w.index)


def load() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    c = pd.read_parquet(S.sub("links") / "check.parquet")
    e = pd.read_parquet(S.sub("links") / "extras.parquet")
    P = FS.load_population()
    sat = S.saturday_of(P["opened"])
    P["week"] = S.week_of_saturday(sat)
    P = P[(P["week"] >= 5) & (P["week"] <= MAXW) & (pd.to_datetime(P["opened"]).dt.year == 2026)].copy()
    P["block"] = block_name(P["week"])
    c = c[(c["week"] >= 5) & (c["week"] <= MAXW)].copy()
    e = e[(e["week"] >= 5) & (e["week"] <= MAXW)].copy()
    c["block"], e["block"] = block_name(c["week"]), block_name(e["week"])
    return c, e, P


def pick(c: pd.DataFrame, name: str) -> Tuple[pd.Series, pd.Series]:
    """(linked mask, the PC key the rule gives) of a rule or variant on the check set."""
    if name in RULES:
        return c[f"{name}_n"] == 1, c[f"{name}_pc"]
    stable = (c["last_n"] == 1) & (c["last_n_m1"] == 1) & (c["last_n_p1"] == 1) & (c["last_pc"] == c["last_pc_m1"]) & (c["last_pc"] == c["last_pc_p1"])
    agree = (c["last_n"] == 1) & (c["primary_n"] == 1) & (c["last_pc"] == c["primary_pc"])
    m = {"stable": stable, "agree": agree, "stable and agree": stable & agree}[name]
    return m, c["last_pc"]


class Boot:
    def __init__(self, codes: np.ndarray, n: int):
        self.codes = codes
        rng = np.random.RandomState(int(FS.fv()["reference_seed"]))
        self.W = rng.poisson(1.0, size=(1000, n)).astype(np.float64)

    def ratio(self, num: np.ndarray, den: np.ndarray) -> Tuple[float, float, float]:
        n_pc = self.W.shape[1]
        a = np.bincount(self.codes, weights=num.astype(float), minlength=n_pc)
        b = np.bincount(self.codes, weights=den.astype(float), minlength=n_pc)
        A, B = self.W @ a, self.W @ b
        r = A / np.maximum(B, 1)
        v = a.sum() / b.sum() if b.sum() else np.nan
        return float(v), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def acc_row(c: pd.DataFrame, boot: Boot, mask: pd.Series, name: str, label: Dict) -> Dict:
    linked, pc = pick(c, name)
    same = linked & (pc == c["pc_key_v5"])
    m = mask.to_numpy()
    n_m = int(m.sum())
    nl, ns = int((linked & mask).sum()), int((same & mask).sum())
    acc = boot.ratio((same & mask).to_numpy(), (linked & mask).to_numpy()) if nl else (np.nan, np.nan, np.nan)
    rec = boot.ratio((same & mask).to_numpy(), mask.to_numpy()) if n_m else (np.nan, np.nan, np.nan)
    if name in RULES:
        n2 = int(((c[f"{name}_n"] >= 2) & mask).sum())
        n0 = int(((c[f"{name}_n"] == 0) & mask).sum())
    else:
        n2 = n0 = np.nan
    return {**label, "rule": name, "check_tickets": n_m, "no PC for the caller": n0, "dropped, caller used 2+ PCs that day": n2, "linked": nl, "same PC": ns, "accuracy": acc[0], "accuracy_lo": acc[1], "accuracy_hi": acc[2],
            "recall_of_all_check_tickets": rec[0]}


def accuracy_tables(c: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    codes, uniq = pd.factorize(c["pc_key_v5"])
    boot = Boot(codes, len(uniq))
    allm = pd.Series(True, index=c.index)
    names = RULES + VARIANTS
    out: Dict[str, pd.DataFrame] = {}
    out["accuracy_overall"] = pd.DataFrame([acc_row(c, boot, allm, n, {"set": "all check tickets W05-W36"}) for n in names])
    out["accuracy_by_link_rule"] = pd.DataFrame([acc_row(c, boot, c["link_v5"] == lr, n, {"existing link rule": lr}) for lr in ("full name", "serial", "short name") for n in RULES])
    out["accuracy_by_block"] = pd.DataFrame([acc_row(c, boot, c["block"] == b, n, {"block": b}) for b in BLOCKS for n in RULES])
    out["accuracy_by_caller_form"] = pd.DataFrame([acc_row(c, boot, c["caller_space"] == sp, n, {"caller value has a space": bool(sp)}) for sp in (False, True) for n in RULES])
    out["accuracy_without_short_name_link"] = pd.DataFrame([acc_row(c, boot, c["link_v5"] != "short name", n, {"set": "check tickets without the short-name link"}) for n in names])
    rows = []
    tcols = [f"t{i}" for i in range(S.K)]
    xcols = [f"x{i}" for i in range(7)]
    groups = [(SHORT[S.ISSUES[i]], c[f"t{i}"]) for i in range(S.K)] + [("8 issues (any)", c[tcols].any(axis=1)), ("7 left-out device issues (any)", c[xcols].any(axis=1)),
                                                                    ("not a device issue", ~c[tcols + xcols].any(axis=1))]
    for lab, m in groups:
        for n in RULES:
            rows.append(acc_row(c, boot, m, n, {"issue (a ticket counts under each issue it fits)": lab}))
    out["accuracy_by_issue"] = pd.DataFrame(rows)
    rows = []
    for b in BLOCKS:
        for lab, m in groups[:S.K + 1]:
            for n in RULES:
                rows.append(acc_row(c, boot, m & (c["block"] == b), n, {"block": b, "issue": lab}))
    out["accuracy_by_issue_and_block"] = pd.DataFrame(rows)
    c = c.assign(month=pd.to_datetime(c["opened"]).dt.strftime("%Y-%m"))
    out["accuracy_by_month"] = pd.DataFrame([acc_row(c, boot, c["month"] == mth, n, {"month": mth}) for mth in sorted(c["month"].unique()) for n in RULES])
    return out


# ------------------------------------------------------------------------------------------------ extra tickets
def extras_for(e: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Extra tickets of a rule: 'last', 'primary', or 'either' (the last-user PC, else the primary-user PC)."""
    if rule == "either":
        use_last = e["last_n"] == 1
        m = use_last | (e["primary_n"] == 1)
        x = e[m].copy()
        x["pc"] = np.where(use_last[m], x["last_pc"], x["primary_pc"])
        x["p_ok"] = np.where(use_last[m], x["first_reading_ok_last"], x["first_reading_ok_primary"])
        return x
    x = e[e[f"{rule}_n"] == 1].copy()
    x["pc"] = x[f"{rule}_pc"]
    x["p_ok"] = x[f"first_reading_ok_{rule}"]
    return x


def summarize(df: pd.DataFrame, pcol_ok: str = None) -> Dict:
    t = [f"t{i}" for i in range(S.K)]
    x = [f"x{i}" for i in range(7)]
    d = df
    dev = d[t + x].any(axis=1)
    tg = d[t].any(axis=1)
    h = d["res_hours"]
    return {"tickets": len(d), "device tickets (8 + 7 left-out)": int(dev.sum()), "8-issue tickets": int(tg.sum()), "8-issue tickets without a resolved time": int((tg & ~d["has_resolved"]).sum()),
            "8-issue hours": float(h[tg].sum()), "all hours": float(h.sum())}


def extra_tables(e: pd.DataFrame, P: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    out: Dict[str, pd.DataFrame] = {}
    P = P.assign(has_resolved=P["res_hours"].notna() | P["resolved"].notna())
    base_sets = {b: P[P["block"] == b] for b in BLOCKS}
    base_sets["W05-W36"] = P
    rows = []
    for b, d in base_sets.items():
        rows.append({"rule": "existing P (name, serial, text name)", "block": b, **summarize(d)})
    sets = {}
    for rule in ("last", "primary", "either"):
        x = extras_for(e, rule)
        sets[rule] = x
        for b in BLOCKS + ["W05-W36"]:
            xb = x if b == "W05-W36" else x[x["block"] == b]
            lk = summarize(xb)
            xp = xb[xb["p_ok"]]
            pp = summarize(xp)
            base = base_sets[b]
            bs = summarize(base)
            rows.append({"rule": f"{rule}: extra tickets linked", "block": b, **{k: lk[k] for k in ("tickets", "device tickets (8 + 7 left-out)", "8-issue tickets", "8-issue hours")}})
            rows.append({"rule": f"{rule}: extra P tickets (the PC has a reading before the ticket)", "block": b, **pp})
            rows.append({"rule": f"{rule}: extra P tickets as a share of the existing P", "block": b, "tickets": pp["tickets"] / max(bs["tickets"], 1), "device tickets (8 + 7 left-out)": pp["device tickets (8 + 7 left-out)"] / max(bs["device tickets (8 + 7 left-out)"], 1),
                         "8-issue tickets": pp["8-issue tickets"] / max(bs["8-issue tickets"], 1), "8-issue hours": pp["8-issue hours"] / max(bs["8-issue hours"], 1)})
    out["extra_tickets_summary"] = pd.DataFrame(rows)
    rows = []
    for rule in ("last", "primary", "either"):
        x = sets[rule]
        xp = x[x["p_ok"]]
        for b in BLOCKS + ["W05-W36"]:
            xb = xp if b == "W05-W36" else xp[xp["block"] == b]
            pb = P if b == "W05-W36" else P[P["block"] == b]
            for i in range(S.K):
                m, mb = xb[f"t{i}"], pb[f"t{i}"]
                h = xb["res_hours"][m]
                rows.append({"rule": rule, "block": b, "issue": SHORT[S.ISSUES[i]], "existing P tickets": int(mb.sum()), "existing P hours": float(pb["res_hours"][mb].sum()),
                             "extra P tickets": int(m.sum()), "extra without a resolved time": int((m & ~xb["has_resolved"]).sum()), "extra hours": float(h.sum()),
                             "extra as a share of existing (tickets)": float(m.sum() / max(mb.sum(), 1))})
            tg = xb[[f"t{i}" for i in range(S.K)]].any(axis=1)
            pg = pb[[f"t{i}" for i in range(S.K)]].any(axis=1)
            rows.append({"rule": rule, "block": b, "issue": "any of the 8 (each ticket once)", "existing P tickets": int(pg.sum()), "existing P hours": float(pb["res_hours"][pg].sum()), "extra P tickets": int(tg.sum()),
                         "extra without a resolved time": int((tg & ~xb["has_resolved"]).sum()), "extra hours": float(xb["res_hours"][tg].sum()), "extra as a share of existing (tickets)": float(tg.sum() / max(pg.sum(), 1))})
    out["extra_8_issue_tickets_per_issue_and_block"] = pd.DataFrame(rows)
    return out


def decision(acc: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in acc.iterrows():
        rows.append({"rule": r["rule"], "accuracy_on_the_check_set": r["accuracy"], "ci_lo": r["accuracy_lo"], "ci_hi": r["accuracy_hi"], "bar": S.ACCURACY_BAR, "meets_the_bar": bool(r["accuracy"] >= S.ACCURACY_BAR),
                     "decision": "adopt" if r["accuracy"] >= S.ACCURACY_BAR else "do not adopt"})
    return pd.DataFrame(rows)


def run(log=S.log) -> Dict[str, pd.DataFrame]:
    c, e, P = load()
    log(f"check set W05-W36: {len(c):,} tickets; extra tickets W05-W36: {len(e):,}; existing P W05-W36: {len(P):,}")
    out = accuracy_tables(c)
    out.update(extra_tables(e, P))
    out["decision"] = decision(out["accuracy_overall"])
    for k, v in out.items():
        v.to_csv(S.report_dir() / f"{k}.csv", index=False)
    log("tables written: " + ", ".join(out))
    return out
