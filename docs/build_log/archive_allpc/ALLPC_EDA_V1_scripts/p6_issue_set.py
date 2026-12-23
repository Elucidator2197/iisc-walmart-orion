"""ALLPC_EDA_V1, part 6: ranking of every candidate issue and the proposed issue set for ALL PCs.

Inputs: part 3b (candidate flags), part 4 (tickets, hours), part 5 (cases per block, one-input AUCs). Criteria = the ones of the first analysis (quoted in the document):
  K1  at least 50 tickets in P                                   (03_issues.py MIN_N = 50: 'An issue is listed only if it has >= 50 tickets in P')
  K2  at least 30 in every block                                 (03_issues.py MIN_BLOCK = 30; T3b/T3d/T4 flag_under_30; frame_v3b min_positives 30). Here: 30 cases (PC x Saturday with readings) in
      train W22-W31 and in validation W32-W36, and 30 tickets in test W37-W41 (counted only); live W42-W43 below 30 is a flag, not a cut (as in T3b).
  K3  the ticket is about the PC itself (DECISIONS.md 28A: the 8 issues of issue_rules.py are the PC health issues; the 7 hardware issues of the same file are left out). The kind of each candidate
      (PC fault / peripheral or physical / process, template or state) is a judgement written in KIND below, with its reason.
  K4  Orion shows a signal (docs/eda/orion item 9: strongest column per issue, Cohen d of 0.2 or more; 0.2 corresponds to a ROC-AUC of 0.556). Here: the best one-input AUC inside classes
      (part 5; direction free; at least half of the issue's cases scored) is 0.56 or more and at least 3 standard errors above 0.5.
  K5  success measure = tickets named and their hours (DECISIONS.md 28E): tickets and capped hours are ranked beside the AUC.
Verdict: 'in' = K1, K2, K4 and kind PC fault; 'watch' = a PC fault or a peripheral that fails one of K1/K2/K4 or whose only signal is a 'who has a dock / which site' effect; 'out' = process, template or state.
Writes reports/allpc_eda_v1/p6_*.csv and configs/issues_allpc_proposal.yaml.

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p6_issue_set.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
import yaml

import common as C

CAP_H = 720.0
KIND = {
    "Slow / unresponsive": ("PC fault", "the PC is slow or not answering"),
    "Freezing / hanging": ("PC fault", "the PC or an application freezes"),
    "Crash / blue screen / restart": ("PC fault", "blue screen, crash or unplanned restart"),
    "Boot / power": ("PC fault", "does not start or lose power"),
    "Disk space / storage": ("PC fault", "the disk is full"),
    "Driver reinstall": ("PC fault", "a driver has to be reinstalled (a Windows work item)"),
    "Wi-Fi": ("PC fault", "the PC does not connect to Wi-Fi"),
    "Battery / charger": ("PC fault", "battery or charger fault"),
    "Component failure": ("PC fault", "category Hardware, subcategory Component Failure: a part of the PC failed"),
    "Windows OS issue": ("PC fault", "title says Windows OS / operating system"),
    "Memory (RAM)": ("PC fault", "memory fault"),
    "Network connectivity": ("PC fault", "the PC has no network connection (VPN titles removed by C1)"),
    "Monitor / display / screen": ("peripheral or physical", "the monitor or the screen: Orion has no monitor sensor"),
    "Keyboard / mouse / dock": ("peripheral or physical", "peripheral: no sensor in Orion"),
    "Headset / camera / audio": ("peripheral or physical", "peripheral: no sensor in Orion"),
    "KVM switch": ("peripheral or physical", "peripheral: no sensor in Orion"),
    "Peripherals / cables": ("peripheral or physical", "peripheral or cable"),
    "Physical damage": ("peripheral or physical", "cracked, broken, spilled: the cause is physical"),
    "PC offline": ("process, template or state", "the PC is offline: the absence of readings is the symptom, so readings cannot predict it"),
    "PC whole-unit / hardware replacement": ("process, template or state", "a replacement order or refresh request (Mac: 88% are the hardware-standards template), not a fault"),
    "Hardware issue validation": ("process, template or state", "a validation template"),
    "Peripherals validation / request": ("process, template or state", "a request template"),
    "End of life hardware": ("process, template or state", "a lifecycle request"),
    "Notebook / desktop incident (CL)": ("process, template or state", "a country template (Chile)"),
    "PC failure report (MX, falla)": ("process, template or state", "a country template (Mexico)"),
    "Laptop repair (CAM)": ("process, template or state", "a country template (Central America)"),
    "PC troubleshooting (generic)": ("process, template or state", "a generic troubleshooting template (Windows only)"),
    "Mac hardware": ("process, template or state", "the Mac hardware-standards template"),
    "Recovery lock (Mac)": ("process, template or state", "a lock-status request"),
    "Hardware category, no fault word in the title (new)": ("process, template or state", "category Hardware with a title that names no fault"),
}


def main() -> None:
    C.guard("start p6")
    cases = pd.read_csv(C.OUT / "p5_cases_by_block.csv")
    auc = pd.read_csv(C.OUT / "p5_auc_one_input.csv")
    hrs = pd.read_csv(C.OUT / "p4_candidates_hours.csv")
    meta = pd.read_csv(C.OUT / "p3b_candidates.csv", keep_default_na=False).set_index("candidate")
    D = pd.read_parquet(C.TMP / "p_cand.parquet")
    auc["wb"] = np.where(auc["auc_within_class"].notna(), np.maximum(auc["auc_within_class"], 1 - auc["auc_within_class"]), np.nan)
    auc["z"] = (auc["wb"] - 0.5) / auc["auc_se"]
    cand = list(meta.index)

    def base(c):
        return meta.loc[c, "base_issue"] if meta.loc[c, "base_issue"] else c

    # ------------------------------------------------------------------ per candidate and PC type
    rows = []
    for c in cand:
        for g in ["ALL PCs"] + C.WORK:
            cs = cases[(cases["candidate"] == c) & (cases["ptype"] == g)].set_index("block")
            h = hrs[(hrs["candidate"] == c) & (hrs["ptype"] == g)].set_index("block")
            a = auc[(auc["candidate"] == c) & (auc["ptype"] == g) & (auc["share_of_cases_scored"] >= 0.5) & auc["wb"].notna()]
            if len(a):
                i = a["wb"].idxmax()
                bi, bw, bz, bcov, bfix = a.loc[i, "input"], a.loc[i, "wb"], a.loc[i, "z"], a.loc[i, "share_of_cases_scored"], a.loc[i, "auc_fixed_direction"]
                second = a.sort_values("wb", ascending=False).iloc[1]["input"] if len(a) > 1 else ""
            else:
                bi, bw, bz, bcov, bfix, second = "", np.nan, np.nan, np.nan, np.nan, ""
            r = {"candidate": c, "base_issue": base(c), "version": meta.loc[c, "version"], "ptype": g, "kind": KIND[base(c)][0], "kind_reason": KIND[base(c)][1],
                 "tickets_whole": int(h.loc["whole period", "tickets"]), "distinct_pcs": int(h.loc["whole period", "distinct_pcs"]),
                 **{f"tickets {b}": int(h.loc[b, "tickets"]) for b in C.BLOCKS}, "cases train": cs.loc["train W22-W31", "cases_pc_saturday"], "cases validation": cs.loc["validation W32-W36", "cases_pc_saturday"],
                 "hours_uncapped": h.loc["whole period", "hours_uncapped"], "hours_capped_30d": h.loc["whole period", "hours_capped_30d"], "median_hours": h.loc["whole period", "median_hours"],
                 "mean_hours_capped_30d": h.loc["whole period", "mean_hours_capped_30d"], "share_no_resolved_time": h.loc["whole period", "share_no_resolved_time"],
                 "tickets_per_1000_pc_weeks_train": h.loc["train W22-W31", "tickets_per_1000_pc_weeks"], "tickets_per_1000_pc_weeks_validation": h.loc["validation W32-W36", "tickets_per_1000_pc_weeks"],
                 "best_input": bi, "best_auc_within_class": round(float(bw), 4) if bw == bw else np.nan, "best_auc_fixed_direction": bfix, "best_auc_z": round(float(bz), 1) if bz == bz else np.nan,
                 "best_input_share_of_cases_scored": bcov, "second_best_input": second}
            r["K1 tickets >= 50"] = r["tickets_whole"] >= C.MIN_N
            r["K2 cases >= 30 train and validation"] = bool(r["cases train"] >= C.MIN_BLOCK and r["cases validation"] >= C.MIN_BLOCK)
            r["K2 test tickets >= 30"] = r["tickets test W37-W41"] >= C.MIN_BLOCK
            r["live tickets < 30 (flag)"] = r["tickets live W42-W43"] < C.MIN_BLOCK
            r["K4 signal"] = bool(bw == bw and bw >= 0.56 and bz >= 3)
            rows.append(r)
    T = pd.DataFrame(rows)
    # ranks among the candidates of ALL PCs, each base issue once (the proposed version replaces the current one when it exists)
    A = T[T["ptype"] == "ALL PCs"].copy()
    keep_names = {meta.loc[c, "base_issue"] if meta.loc[c, "base_issue"] else c: c for c in cand if meta.loc[c, "version"].startswith("proposed")}
    use_names = [keep_names.get(base(c), c) if meta.loc[c, "version"] == "current rules" else c for c in cand if meta.loc[c, "version"] != "variant"]
    use = A[A["candidate"].isin(set(use_names))]
    for col, name in (("tickets_whole", "rank by tickets"), ("hours_capped_30d", "rank by capped hours"), ("best_auc_within_class", "rank by best AUC")):
        T[name] = np.nan
        T.loc[use.index, name] = use[col].rank(ascending=False, method="min")
    T["rank mean of the three"] = T[["rank by tickets", "rank by capped hours", "rank by best AUC"]].mean(axis=1)
    ver = []
    for _, r in T.iterrows():
        k = KIND[r["base_issue"]][0]
        why = []
        if not r["K1 tickets >= 50"]:
            why.append("under 50 tickets")
        if not r["K2 cases >= 30 train and validation"]:
            why.append("under 30 cases in train or validation")
        if not r["K2 test tickets >= 30"]:
            why.append("under 30 test tickets")
        if not r["K4 signal"]:
            why.append("no clear signal (best AUC under 0.56 or under 3 standard errors)")
        if r["version"] == "variant":
            v = "variant (not ranked)"
            why = ["split or merge variant of " + r["base_issue"]] + why
        elif k == "process, template or state":
            v = "out"
            why = ["process, template or state: " + KIND[r["base_issue"]][1]] + why
        elif k == "peripheral or physical":
            v = "watch"
            why = ["peripheral or physical: Orion has no sensor for the part itself"] + why
        else:
            v = "in" if not why else "watch"
        ver.append((v, "; ".join(why)))
    T["verdict"] = [v for v, _ in ver]
    T["verdict_reasons"] = [w for _, w in ver]
    C.write_csv(T, "p6_candidates_all_types.csv")
    A = T[T["ptype"] == "ALL PCs"].copy()

    # ------------------------------------------------------------------ the set: current rules and proposed rules
    cur8 = list(C.TARGETS)
    cur15 = list(C.DEVICE15)
    prop_name = {meta.loc[c, "base_issue"]: c for c in cand if meta.loc[c, "version"].startswith("proposed")}

    def pick(issue, use_prop):
        return prop_name[issue] if use_prop and issue in prop_name else issue

    # verdict is read on the proposed version when it exists, otherwise on the current rules
    vmap = {}
    for issue in set(meta.loc[meta["version"] != "variant", "base_issue"].replace("", np.nan).dropna()) | set(c for c in cand if meta.loc[c, "base_issue"] == ""):
        c = prop_name.get(issue, issue)
        vmap[issue] = A.set_index("candidate").loc[c, "verdict"]
    new_in = [i for i, v in vmap.items() if v == "in"]
    order_cur = {n: i for i, n in enumerate(C.ONCE_ORDER_8 + C.ONCE_ORDER_7)}
    new_in = sorted(new_in, key=lambda n: order_cur.get(n, 99))
    C.log(f"new set: {new_in}")
    sets = {"current 8 (current rules)": [(i, False) for i in cur8], "current 15 (current rules)": [(i, False) for i in cur15],
            "proposed set (current rules)": [(i, False) for i in new_in], "proposed set (proposed rule changes)": [(i, True) for i in new_in],
            "current 8 (proposed rule changes)": [(i, True) for i in cur8]}
    ptype = D["ptype"].to_numpy()
    blocks = {b: (D["block"] == b).to_numpy() for b in C.BLOCKS}
    blocks["whole period"] = np.ones(len(D), bool)
    groups = {"ALL PCs": np.isin(ptype, C.WORK), "Windows": ptype == "Windows", "Mac": ptype == "Mac", "VM": ptype == "VM", "retired": ptype == "retired", "registry total": np.ones(len(D), bool)}
    H = D["h"].to_numpy(dtype=float)
    dev15 = np.any([D["c::" + n].to_numpy() for n in cur15], axis=0)
    rows = []
    for sname, members in sets.items():
        m_any = np.any([D["c::" + pick(i, up)].to_numpy() for i, up in members], axis=0)
        for g, gm in groups.items():
            for b, bm in blocks.items():
                m = m_any & gm & bm
                h = H[m]
                hv = h[~np.isnan(h)]
                tot = gm & bm
                dv = dev15 & gm & bm
                hall = H[tot]
                hall = hall[~np.isnan(hall)]
                hdev = H[dv]
                hdev = hdev[~np.isnan(hdev)]
                rows.append({"set": sname, "issues_in_set": len(members), "ptype": g, "block": b, "tickets": int(m.sum()), "share_of_P_tickets": round(float(m.sum() / tot.sum()), 4) if tot.sum() else np.nan,
                             "share_of_current_15_tickets": round(float((m & dv).sum() / dv.sum()), 4) if dv.sum() else np.nan,
                             "hours_uncapped": round(float(hv.sum()), 1), "hours_capped_30d": round(float(np.minimum(hv, CAP_H).sum()), 1),
                             "share_of_P_hours_capped": round(float(np.minimum(hv, CAP_H).sum() / np.minimum(hall, CAP_H).sum()), 4) if len(hall) else np.nan,
                             "share_of_current_15_hours_capped": round(float(np.minimum(H[m & dv][~np.isnan(H[m & dv])], CAP_H).sum() / np.minimum(hdev, CAP_H).sum()), 4) if len(hdev) else np.nan,
                             "tickets_no_resolved_time": int(m.sum() - len(hv))})
    S = pd.DataFrame(rows)
    C.write_csv(S, "p6_set_coverage.csv")

    # overlaps between the eligible candidates (ALL PCs, whole period)
    names = [i for i in new_in] + [i for i in cur15 if i not in new_in]
    flags = {i: D["c::" + pick(i, True)].to_numpy() & groups["ALL PCs"] for i in names}
    ov = []
    for i, a_ in enumerate(names):
        for b_ in names[i + 1:]:
            both = int((flags[a_] & flags[b_]).sum())
            smaller = min(flags[a_].sum(), flags[b_].sum())
            union = int((flags[a_] | flags[b_]).sum())
            if both and (both / smaller >= 0.1):
                ov.append({"issue_a": a_, "issue_b": b_, "tickets_a": int(flags[a_].sum()), "tickets_b": int(flags[b_].sum()), "tickets_in_both": both, "share_of_the_smaller": round(both / smaller, 3), "jaccard": round(both / union, 3)})
    C.write_csv(pd.DataFrame(ov).sort_values("share_of_the_smaller", ascending=False), "p6_overlap_between_issues.csv")

    # ------------------------------------------------------------------ per type: does the issue have enough cases for the type?
    mt = []
    for issue in names:
        c = pick(issue, True)
        for g in C.WORK:
            r = T[(T["candidate"] == c) & (T["ptype"] == g)].iloc[0]
            mt.append({"issue": issue, "ptype": g, "cases train": r["cases train"], "cases validation": r["cases validation"], "tickets test": r["tickets test W37-W41"], "tickets live": r["tickets live W42-W43"],
                       "enough_cases (>=30 in train and validation)": bool(r["K2 cases >= 30 train and validation"]), "best_input": r["best_input"], "best_auc_within_class": r["best_auc_within_class"],
                       "signal": bool(r["K4 signal"])})
    C.write_csv(pd.DataFrame(mt), "p6_issue_by_type.csv")

    # ------------------------------------------------------------------ the YAML
    cur = A.set_index("candidate")
    def row(i, up):
        r = cur.loc[pick(i, up)]
        return {"issue": i, "rules": ("proposed rule (see issue_rules_proposal.yaml)" if up and i in prop_name else "current rules"), "kind": r["kind"], "verdict": r["verdict"],
                "tickets_all_pcs": int(r["tickets_whole"]), "cases_train": int(r["cases train"]), "cases_validation": int(r["cases validation"]), "tickets_test": int(r["tickets test W37-W41"]), "tickets_live": int(r["tickets live W42-W43"]),
                "hours_capped_30d": round(float(r["hours_capped_30d"]), 1), "median_hours": float(r["median_hours"]), "best_input": r["best_input"], "best_auc_within_class": float(r["best_auc_within_class"]), "reasons": r["verdict_reasons"]}
    cov = S[(S["block"] == "whole period") & (S["ptype"].isin(["ALL PCs", "Windows", "Mac", "VM"]))]
    prop = {"contest": "allpc_eda_v1", "status": "PROPOSAL ONLY. Not applied to any live config; the owner decides.", "written": "2026-11-01",
            "criteria_quoted": {"K1": "at least 50 tickets in P (docs/eda/issues/scripts/03_issues.py: MIN_N = 50, 'An issue is listed only if it has >= 50 tickets in P')",
                                "K2": "at least 30 in every block (03_issues.py MIN_BLOCK = 30; T3b/T3d/T4 flag_under_30; frame_v3b.yaml min_positives: 30)",
                                "K3": "the ticket is about the PC itself (DECISIONS.md 28A: the 8 issues of issue_rules.py; the 7 hardware issues of the same file are excluded; one issue per row, one model per issue)",
                                "K4": "Orion shows a signal (docs/eda/orion/SUMMARY.md item 9: strongest column per issue, Cohen d >= 0.2); here AUC >= 0.56 and >= 3 standard errors above 0.5",
                                "K5": "success = tickets named correctly and their hours (DECISIONS.md 28E)"},
            "current_8": cur8, "proposed_set": [row(i, True) for i in new_in],
            "added_to_current_8": [i for i in new_in if i not in cur8], "dropped_from_current_8": [i for i in cur8 if i not in new_in],
            "kept_from_current_8": [i for i in cur8 if i in new_in],
            "watch": [row(i, True) for i in names if vmap.get(i) == "watch"], "out": [i for i in names if vmap.get(i) == "out"],
            "coverage_whole_period": {f"{r.set} | {r.ptype}": {"tickets": int(r.tickets), "share_of_P_tickets": float(r.share_of_P_tickets), "hours_capped_30d": float(r.hours_capped_30d), "share_of_P_hours_capped": float(r.share_of_P_hours_capped)}
                                      for r in cov.itertuples() if r.ptype == "ALL PCs"}}
    (C.ROOT / "configs" / "issues_allpc_proposal.yaml").write_text(yaml.safe_dump(prop, sort_keys=False, allow_unicode=True, width=200, default_flow_style=False))
    C.log("proposal written; free disk " + C.free_text())


if __name__ == "__main__":
    main()
