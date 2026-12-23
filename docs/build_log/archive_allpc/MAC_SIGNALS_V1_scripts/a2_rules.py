"""A2: which issue rule put each ticket into its issue, Mac against Windows (counts, shares, hours; no model, no identifier, no ticket text).

The rules are those of docs/eda/issues/scripts/issue_rules.py (title words, category / subcategory part); a0_build.py split every rule into its parts and checked that the parts together equal the rule
and the rule equals the issue flag stored in P. Each ticket is counted once under its first issue in training order (as in the funnel); a ticket can fire several parts of its issue's rule.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/a2_rules.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

BLOCKS = ["train", "validation", "train+validation"]
PLATS = ["Mac", "Windows"]
DEVICE_CATEGORIES = ["Hardware", "End user equipment"]
MIN_N = 10                      # a rule is judged on a platform only when at least this many tickets fire it


def sel(df: pd.DataFrame, plat: str, block: str) -> pd.DataFrame:
    d = df[df["cls"] == plat]
    return d if block == "train+validation" else d[d["block"] == block]


def sh(a, b):
    return float(a) / float(b) if b else np.nan


def fired_stats(d: pd.DataFrame) -> dict:
    """Kind-of-request indicators of a set of tickets: label type, speed, category."""
    lab = d[d["class_known"] | d["ft_known"]]
    h = d["hours"].dropna()
    return {"labelled": len(lab), "not_a_device_fault": int(lab["nondev"].sum()), "share_not_a_device_fault_of_labelled": sh(lab["nondev"].sum(), len(lab)),
            "resolved": len(h), "median_hours": float(h.median()) if len(h) else np.nan, "closed_within_1h": int((h <= 1).sum()), "share_closed_within_1h_of_resolved": sh((h <= 1).sum(), len(h)),
            "device_category": int(d["category"].isin(DEVICE_CATEGORIES).sum()), "share_device_category": sh(d["category"].isin(DEVICE_CATEGORIES).sum(), len(d))}


def main() -> None:
    C.guard("a2 start")
    T = pd.read_parquet(C.TMP / "tickets8.parquet")
    T = T[T["cls"].isin(PLATS)].copy()
    info = json.loads((C.TMP / "rule_info.json").read_text())
    issues_once = [C.TARGETS.index(x) for x in C.ONCE_ORDER]

    # ---------------------------------------------------------------- 1. issue mix: each ticket once, and every issue a ticket fits
    rows = []
    for b in BLOCKS:
        base = {p: sel(T, p, b) for p in PLATS}
        for ti in issues_once:
            rec = {"block": b, "issue": C.SHORT[ti]}
            for p in PLATS:
                d = base[p]
                once = int((d["prim"] == ti).sum())
                fits = int(d[f"rule_any_{ti}"].sum())
                rec[f"{p.lower()}_tickets_once"], rec[f"{p.lower()}_share_once"] = once, sh(once, len(d))
                rec[f"{p.lower()}_tickets_fit"], rec[f"{p.lower()}_share_fit"] = fits, sh(fits, len(d))
            rec["mac_to_windows_ratio_once"] = sh(rec["mac_share_once"], rec["windows_share_once"])
            rec["mac_to_windows_ratio_fit"] = sh(rec["mac_share_fit"], rec["windows_share_fit"])
            rows.append(rec)
        rows.append({"block": b, "issue": "all 8 issues", "mac_tickets_once": len(base["Mac"]), "mac_share_once": 1.0, "windows_tickets_once": len(base["Windows"]), "windows_share_once": 1.0})
    C.write_csv(pd.DataFrame(rows), "a2_issue_mix.csv")

    # ---------------------------------------------------------------- 2. every part of every rule: how many tickets of the issue it puts there, alone or first, and what kind of request they are
    rows = []
    for b in BLOCKS:
        for ti in issues_once:
            parts = [r for r in info if r["issue_index"] == ti]
            cols = [r["col"] for r in parts]
            for pi_, r in enumerate(parts):
                rec = {"block": b, "issue": C.SHORT[ti], "rule_part": r["rule"]}
                for p in PLATS:
                    d_all = sel(T, p, b)
                    d = d_all[d_all["prim"] == ti]
                    fires = d[r["col"]].to_numpy(bool)
                    earlier = d[cols[:pi_]].to_numpy(bool).any(1) if pi_ else np.zeros(len(d), bool)
                    others = d[[c for c in cols if c != r["col"]]].to_numpy(bool).any(1) if len(cols) > 1 else np.zeros(len(d), bool)
                    f = d[fires]
                    rec[f"{p.lower()}_issue_tickets"] = len(d)
                    rec[f"{p.lower()}_fires"] = int(fires.sum())
                    rec[f"{p.lower()}_share_of_issue_tickets"] = sh(fires.sum(), len(d))
                    rec[f"{p.lower()}_first_part_that_fires"] = int((fires & ~earlier).sum())
                    rec[f"{p.lower()}_only_part_that_fires"] = int((fires & ~others).sum())
                    rec[f"{p.lower()}_fires_among_all_tickets"] = int(d_all[r["col"]].sum())
                    rec[f"{p.lower()}_share_of_all_tickets"] = sh(d_all[r["col"]].sum(), len(d_all))
                    for k, v in fired_stats(f).items():
                        rec[f"{p.lower()}_{k}"] = v
                rec["mac_to_windows_ratio_of_issue_tickets"] = sh(rec["mac_share_of_issue_tickets"], rec["windows_share_of_issue_tickets"])
                rows.append(rec)
    det = pd.DataFrame(rows)
    C.write_csv(det, "a2_rule_parts.csv")

    # ---------------------------------------------------------------- 3. rules where Mac tickets look like a different kind of request (pooled train + validation)
    pool = det[det["block"] == "train+validation"].copy()
    flags = []
    for _, r in pool.iterrows():
        why = []
        if r["mac_fires"] >= MIN_N or r["windows_fires"] >= MIN_N:
            ratio = r["mac_to_windows_ratio_of_issue_tickets"]
            if (r["mac_fires"] >= MIN_N or r["windows_fires"] >= MIN_N) and pd.notna(ratio) and (ratio >= 2 or ratio <= 0.5):
                why.append("share of issue tickets 2x different")
            if r["mac_fires"] == 0 and r["windows_fires"] >= MIN_N or r["windows_fires"] == 0 and r["mac_fires"] >= MIN_N:
                why.append("one platform only")
        if r["mac_fires"] >= MIN_N:
            if r["mac_labelled"] >= MIN_N and r["windows_labelled"] >= MIN_N and r["mac_share_not_a_device_fault_of_labelled"] - r["windows_share_not_a_device_fault_of_labelled"] >= 0.20:
                why.append("not a device fault +20 points")
            if r["mac_resolved"] >= MIN_N and r["windows_resolved"] >= MIN_N and abs(r["mac_share_closed_within_1h_of_resolved"] - r["windows_share_closed_within_1h_of_resolved"]) >= 0.25:
                why.append("closed within 1 h differs 25 points")
            if r["windows_fires"] >= MIN_N and abs(r["mac_share_device_category"] - r["windows_share_device_category"]) >= 0.25:
                why.append("device category differs 25 points")
        if why:
            flags.append({"issue": r["issue"], "rule_part": r["rule_part"], "mac_fires": r["mac_fires"], "windows_fires": r["windows_fires"], "mac_share_of_issue_tickets": r["mac_share_of_issue_tickets"],
                          "windows_share_of_issue_tickets": r["windows_share_of_issue_tickets"], "mac_share_not_a_device_fault_of_labelled": r["mac_share_not_a_device_fault_of_labelled"],
                          "windows_share_not_a_device_fault_of_labelled": r["windows_share_not_a_device_fault_of_labelled"], "mac_share_closed_within_1h_of_resolved": r["mac_share_closed_within_1h_of_resolved"],
                          "windows_share_closed_within_1h_of_resolved": r["windows_share_closed_within_1h_of_resolved"], "mac_share_device_category": r["mac_share_device_category"],
                          "windows_share_device_category": r["windows_share_device_category"], "why_flagged": "; ".join(why)})
    C.write_csv(pd.DataFrame(flags), "a2_rule_flags.csv")

    # ---------------------------------------------------------------- 4. category and subcategory of the tickets of each issue (the kind of request), pooled
    rows = []
    for ti in issues_once:
        for field in ("category", "subcategory"):
            v = T[field].fillna("(empty)").astype(str)
            sub = T[T["prim"] == ti]
            tot = sub[field].fillna("(empty)").astype(str).value_counts()
            keep = [x for x in tot.index if tot[x] >= 10][:8]
            for p in PLATS:
                d = sub[sub["cls"] == p]
                vv = d[field].fillna("(empty)").astype(str)
                for x in keep:
                    k = int((vv == x).sum())
                    rows.append({"issue": C.SHORT[ti], "field": field, "platform": p, "value": x, "tickets": k, "share_of_issue_tickets": sh(k, len(d)), "issue_tickets": len(d)})
                rest = int((~vv.isin(keep)).sum())
                rows.append({"issue": C.SHORT[ti], "field": field, "platform": p, "value": "(other values)", "tickets": rest, "share_of_issue_tickets": sh(rest, len(d)), "issue_tickets": len(d)})
    C.write_csv(pd.DataFrame(rows), "a2_issue_category.csv")

    # ---------------------------------------------------------------- 5. tickets that fire no part with a plain device meaning: Boot/power on 'power' only, Disk on 'storage' only, Freezing on 'hang' only, Slow on 'performance' only
    rows = []
    for ti in issues_once:
        parts = [r for r in info if r["issue_index"] == ti]
        cols = [r["col"] for r in parts]
        for p in PLATS:
            d = sel(T, p, "train+validation")
            d = d[d["prim"] == ti]
            for r in parts:
                others = [c for c in cols if c != r["col"]]
                sole = d[r["col"]].to_numpy(bool) & ~(d[others].to_numpy(bool).any(1) if others else np.zeros(len(d), bool))
                f = d[sole]
                rec = {"issue": C.SHORT[ti], "platform": p, "rule_part_as_only_reason": r["rule"], "tickets": int(sole.sum()), "share_of_issue_tickets": sh(sole.sum(), len(d))}
                rec.update(fired_stats(f))
                rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a2_rule_part_alone.csv")
    C.log(f"a2 done; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
