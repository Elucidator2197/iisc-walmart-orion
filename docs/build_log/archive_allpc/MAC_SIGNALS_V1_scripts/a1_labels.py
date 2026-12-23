"""A1: Mac against Windows, 8-issue tickets of train W22-W31 and validation W32-W36 (counts, shares and hours only; no model, no identifier, no ticket text).

Reads the scratch table of a0_build.py. Writes reports/mac_signals_v1/a1_*.csv.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/a1_labels.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

BLOCKS = ["train", "validation", "train+validation"]
PLATS = ["Mac", "Windows"]


def sel(df: pd.DataFrame, plat: str, block: str) -> pd.DataFrame:
    d = df[df["cls"] == plat]
    return d if block == "train+validation" else d[d["block"] == block]


def sh(a, b):
    return float(a) / float(b) if b else np.nan


def hours_stats(d: pd.DataFrame) -> dict:
    h = d["hours"].dropna()
    return {"tickets": len(d), "with_resolved_time": len(h), "no_resolved_time": len(d) - len(h), "median_hours": float(h.median()) if len(h) else np.nan, "mean_hours": float(h.mean()) if len(h) else np.nan,
            "p90_hours": float(h.quantile(0.9)) if len(h) else np.nan, "closed_within_1h": int((h <= 1).sum()), "share_closed_within_1h_of_resolved": sh((h <= 1).sum(), len(h)),
            "share_closed_within_1h_of_all": sh((h <= 1).sum(), len(d)), "over_7_days": int((h > 168).sum()), "share_over_7_days_of_resolved": sh((h > 168).sum(), len(h)), "total_hours": float(h.sum())}


def desk_of(name) -> str:
    s = "" if name is None or (isinstance(name, float) and np.isnan(name)) else str(name).lower()
    if re.search(r"tech ?spot|tech ?bar|techbar|tech corner|tech spots", s):
        return "Tech Spot / Techbar desk (walk-in)"
    if "global tech support" in s or re.search(r"\bl1\b", s):
        return "Global tech support L1"
    if "mac engineering" in s:
        return "Mac engineering"
    return "other group"


def main() -> None:
    C.guard("a1 start")
    T = pd.read_parquet(C.TMP / "tickets8.parquet")
    T = T[T["cls"].isin(PLATS)].copy()
    T["any_label"] = T["class_known"] | T["ft_known"]
    T["desk"] = T["assignment_group"].map(desk_of)
    T["issue"] = T["prim"].map(lambda i: C.SHORT[int(i)])
    issues_once = [C.SHORT[C.TARGETS.index(x)] for x in C.ONCE_ORDER]

    # ---------------------------------------------------------------- 1. exclusive miss groups (first match a > b > c > d > rest), hours and closing speed per group
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            n, hs = len(d), d["hours"].sum()
            for g in C.GROUPS + ["all tickets"]:
                m = d if g == "all tickets" else d[d["group"] == g]
                hh = hours_stats(m)
                rows.append({"block": b, "platform": p, "group": g, "tickets": len(m), "share_of_tickets": sh(len(m), n), "total_hours": hh["total_hours"], "share_of_hours": sh(hh["total_hours"], hs),
                             "median_hours": hh["median_hours"], "share_closed_within_1h_of_resolved": hh["share_closed_within_1h_of_resolved"]})
    C.write_csv(pd.DataFrame(rows), "a1_groups.csv")

    # ---------------------------------------------------------------- 2. each attribute on its own (not first match), with label coverage
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            n = len(d)
            wr = d[d["has_row"]]
            lab = d[d["any_label"]]
            cl = d[d["class_known"]]
            ft = d[d["ft_known"]]
            rows.append({"block": b, "platform": p, "tickets": n,
                         "no_frame_row": int((~d["has_row"]).sum()), "share_no_frame_row": sh((~d["has_row"]).sum(), n),
                         "with_frame_row": len(wr), "new_pc_of_those_with_row": int(wr["new"].sum()), "share_new_pc_of_those_with_row": sh(wr["new"].sum(), len(wr)),
                         "repeat_14d": int(d["repeat"].sum()), "share_repeat_14d_of_all": sh(d["repeat"].sum(), n), "repeat_14d_of_those_with_row": int(wr["repeat"].sum()), "share_repeat_14d_of_those_with_row": sh(wr["repeat"].sum(), len(wr)),
                         "with_class_label": len(cl), "share_with_class_label": sh(len(cl), n), "with_fix_type": len(ft), "share_with_fix_type": sh(len(ft), n), "with_any_label": len(lab), "share_with_any_label": sh(len(lab), n),
                         "not_a_device_fault": int(d["nondev"].sum()), "share_not_a_device_fault_of_all": sh(d["nondev"].sum(), n),
                         "share_not_a_device_fault_of_labelled": sh(lab["nondev"].sum(), len(lab)),
                         "by_class_n": int(cl["nondev_class"].sum()), "share_by_class_of_class_labelled": sh(cl["nondev_class"].sum(), len(cl)),
                         "by_fix_type_n": int(ft["nondev_type"].sum()), "share_by_fix_type_of_fix_typed": sh(ft["nondev_type"].sum(), len(ft))})
    C.write_csv(pd.DataFrame(rows), "a1_flags.csv")

    # ---------------------------------------------------------------- 3. what the 'not a device fault' tickets are: the 2 classes and the 9 fix types
    lab = pd.read_csv(C.FT_LABELS, usecols=["name", "words"]).set_index("name")["words"].to_dict()
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            cl, ft = d[d["class_known"]], d[d["ft_known"]]
            for c_ in C.NON_DEVICE_CLASSES:
                k = int((cl["res_class"] == c_).sum())
                rows.append({"block": b, "platform": p, "kind": "resolution class", "label": c_, "meaning": "", "tickets": k, "denominator": len(cl), "share_of_labelled": sh(k, len(cl)), "share_of_all_tickets": sh(k, len(d))})
            for code, desc in C.NON_DEVICE_TYPES.items():
                k = int((ft["fixtype"] == code).sum())
                rows.append({"block": b, "platform": p, "kind": "fix type", "label": code, "meaning": desc, "tickets": k, "denominator": len(ft), "share_of_labelled": sh(k, len(ft)), "share_of_all_tickets": sh(k, len(d))})
    C.write_csv(pd.DataFrame(rows), "a1_not_device_fault_types.csv")

    # ---------------------------------------------------------------- 4. the same by issue (each ticket once under its first issue)
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d0 = sel(T, p, b)
            for iss in issues_once + ["all 8 issues"]:
                d = d0 if iss == "all 8 issues" else d0[d0["issue"] == iss]
                lab_ = d[d["any_label"]]
                hh = hours_stats(d)
                rows.append({"block": b, "platform": p, "issue": iss, "tickets": len(d), "share_of_platform_tickets": sh(len(d), len(d0)), "with_any_label": len(lab_), "share_with_any_label": sh(len(lab_), len(d)),
                             "not_a_device_fault": int(lab_["nondev"].sum()), "share_not_a_device_fault_of_labelled": sh(lab_["nondev"].sum(), len(lab_)),
                             "median_hours": hh["median_hours"], "mean_hours": hh["mean_hours"], "share_closed_within_1h_of_resolved": hh["share_closed_within_1h_of_resolved"],
                             "share_no_frame_row": sh((~d["has_row"]).sum(), len(d))})
    C.write_csv(pd.DataFrame(rows), "a1_by_issue.csv")

    # ---------------------------------------------------------------- 5. hours
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            rows.append({"block": b, "platform": p, **hours_stats(sel(T, p, b))})
    C.write_csv(pd.DataFrame(rows), "a1_hours.csv")
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d0 = sel(T, p, b)
            for iss in issues_once:
                rows.append({"block": b, "platform": p, "issue": iss, **hours_stats(d0[d0["issue"] == iss])})
    C.write_csv(pd.DataFrame(rows), "a1_hours_by_issue.csv")

    # ---------------------------------------------------------------- 6. top 10 fix types (overall, and for Macs); shares of the tickets that have a fix type
    both = T[T["ft_known"]]
    top_all = both["fixtype"].value_counts().head(10).index.tolist()
    top_mac = T[(T["cls"] == "Mac") & T["ft_known"]]["fixtype"].value_counts().head(10).index.tolist()
    rows = []
    for basis, codes in (("top 10 over Mac + Windows", top_all), ("top 10 for Macs", top_mac)):
        for rank, code in enumerate(codes, 1):
            words = " ".join(str(lab.get(code, "")).split()[:4])
            for b in BLOCKS:
                rec = {"rank_basis": basis, "rank": rank, "fix_type": code, "top_words": words, "counts_as_not_a_device_fault": code in C.NON_DEVICE_TYPES, "block": b}
                for p in PLATS:
                    ft = sel(T, p, b)
                    ft = ft[ft["ft_known"]]
                    k = int((ft["fixtype"] == code).sum())
                    rec[f"{p.lower()}_tickets"], rec[f"{p.lower()}_share_of_fix_typed"] = k, sh(k, len(ft))
                rec["mac_to_windows_share_ratio"] = sh(rec["mac_share_of_fix_typed"], rec["windows_share_of_fix_typed"]) if rec["windows_share_of_fix_typed"] else np.nan
                rows.append(rec)
    C.write_csv(pd.DataFrame(rows), "a1_fix_types_top10.csv")
    # coverage line of the fix types: tickets with a fix type (needs close notes, resolved before 7 Sep)
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            rows.append({"block": b, "platform": p, "tickets": len(d), "with_fix_type": int(d["ft_known"].sum()), "share_with_fix_type": sh(d["ft_known"].sum(), len(d)), "with_class_label": int(d["class_known"].sum()), "share_with_class_label": sh(d["class_known"].sum(), len(d))})
    C.write_csv(pd.DataFrame(rows), "a1_label_coverage.csv")

    # ---------------------------------------------------------------- 7. resolution classes, shares of the tickets that have a class
    classes = sorted(set(T["res_class"].dropna()))
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            cl = d[d["class_known"]]
            for c_ in classes:
                k = int((cl["res_class"] == c_).sum())
                rows.append({"block": b, "platform": p, "resolution_class": c_, "tickets": k, "share_of_class_labelled": sh(k, len(cl)), "share_of_all_tickets": sh(k, len(d))})
    C.write_csv(pd.DataFrame(rows), "a1_resolution_classes.csv")

    # ---------------------------------------------------------------- 8. channel: contact type (counts), closing type and close code; record producer, assignment desk
    def counts_table(field: str, name: str, min_total: int = 5, top: int | None = None) -> pd.DataFrame:
        """Values with at least `min_total` tickets over Mac + Windows; with `top` the values with the most Mac tickets come first and only `top` are kept."""
        v = T[field].fillna("(empty)").astype(str)
        tot = v.value_counts()
        keep = [x for x in tot.index if tot[x] >= min_total]
        if top is not None:
            mac_n = v[T["cls"] == "Mac"].value_counts()
            keep = sorted(keep, key=lambda x: (-int(mac_n.get(x, 0)), x))[:top]
        rows_ = []
        for b in BLOCKS:
            for p in PLATS:
                d = sel(T, p, b)
                vv = d[field].fillna("(empty)").astype(str)
                for x in keep:
                    k = int((vv == x).sum())
                    rows_.append({"field": name, "block": b, "platform": p, "value": x, "tickets": k, "share_of_platform_tickets": sh(k, len(d))})
                rest = int((~vv.isin(keep)).sum())
                rows_.append({"field": name, "block": b, "platform": p, "value": "(other values, small counts)", "tickets": rest, "share_of_platform_tickets": sh(rest, len(d))})
        return pd.DataFrame(rows_)
    ch = [counts_table("contact_type", "contact_type"), counts_table("u_resolution_type", "u_resolution_type", top=14), counts_table("close_code_t", "close_code"),
          counts_table("desk", "assignment desk (from the group name)", 1), counts_table("assignment_group", "assignment_group (the 14 with most Mac tickets)", 5, top=14),
          counts_table("u_record_producer", "u_record_producer", 5), counts_table("category", "category"), counts_table("u_ci_class_name", "u_ci_class_name", 5, top=10)]
    # u_opened_from holds references to contact records, not a channel name: only how often it is filled
    rows = []
    for b in BLOCKS:
        for p in PLATS:
            d = sel(T, p, b)
            k = int(d["u_opened_from"].fillna("").astype(str).str.strip().ne("").sum())
            rows.append({"field": "u_opened_from (a contact record reference: only filled or empty)", "block": b, "platform": p, "value": "filled", "tickets": k, "share_of_platform_tickets": sh(k, len(d))})
    ch.append(pd.DataFrame(rows))
    C.write_csv(pd.concat(ch, ignore_index=True), "a1_channel.csv")

    # contact type and desk against the label type, speed and frame row
    rows = []
    for field, nm in (("contact_type", "contact_type"), ("desk", "assignment desk")):
        vals = T[field].fillna("(empty)").astype(str)
        keep = [x for x, k in vals.value_counts().items() if k >= 10]
        for b in ("train+validation",):
            for p in PLATS:
                d0 = sel(T, p, b)
                v0 = d0[field].fillna("(empty)").astype(str)
                for x in keep:
                    d = d0[v0 == x]
                    if not len(d):
                        continue
                    lab_ = d[d["any_label"]]
                    hh = hours_stats(d)
                    rows.append({"field": nm, "value": x, "block": b, "platform": p, "tickets": len(d), "share_of_platform_tickets": sh(len(d), len(d0)), "with_any_label": len(lab_), "not_a_device_fault": int(lab_["nondev"].sum()),
                                 "share_not_a_device_fault_of_labelled": sh(lab_["nondev"].sum(), len(lab_)), "median_hours": hh["median_hours"], "share_closed_within_1h_of_resolved": hh["share_closed_within_1h_of_resolved"],
                                 "share_no_frame_row": sh((~d["has_row"]).sum(), len(d))})
    C.write_csv(pd.DataFrame(rows), "a1_channel_by_label_and_speed.csv")

    # ---------------------------------------------------------------- 9. how common are new PCs (first seen under 43 days) among all eligible PC-Saturdays, against the tickets
    rows = []
    for plat, d in (("Windows", C.WIN_FRAME), ("Mac", C.MAC_FRAME)):
        for blk in ("train", "validation"):
            R = pd.read_parquet(d / f"rows_{blk}.parquet", columns=["weight", "label"])
            fs = pd.read_parquet(d / f"inputs_{blk}_raw_PROFILE.parquet", columns=["pf_first_seen_days"])["pf_first_seen_days"].to_numpy(float)
            w = R["weight"].to_numpy(float)
            ok = ~np.isnan(fs)
            base = float((w * (ok & (fs < 43))).sum() / (w * ok).sum())
            cases = (R["label"].to_numpy() == 1) & ok
            case_share = float((fs[cases] < 43).mean())
            tk = T[(T["cls"] == plat) & (T["block"] == blk) & T["has_row"] & T["fs"].notna()]
            tk_share = float((tk["fs"] < 43).mean())
            o = np.argsort(fs[ok])
            cw = np.cumsum(w[ok][o])
            wmed = float(fs[ok][o][np.searchsorted(cw, cw[-1] / 2)])
            rows.append({"platform": plat, "block": blk, "pc_saturdays_weighted": float((w * ok).sum()), "share_new_among_all_eligible_pc_saturdays": base, "weighted_median_first_seen_days": wmed,
                         "case_rows": int(cases.sum()), "share_new_among_case_rows": case_share, "tickets_with_row": len(tk), "share_new_among_tickets_with_row": tk_share, "ticket_share_over_base_share": tk_share / base if base else np.nan,
                         "share_fs_unknown_rows": float((~ok).mean())})
    C.write_csv(pd.DataFrame(rows), "a1_new_pc_base_rate.csv")
    C.log(f"a1 done; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
