#!/usr/bin/env python3
"""v5 weekly splits - dry run: build every example and fold, print COUNTS only (no model is trained or scored).

  python3 scripts/build_splits.py --dry-run [--out runs/<date>_splits_dry_run]

Prints and saves (counts.json, no identifiers): examples and device-health cases per week and role, the 4 forward
folds, final training (checked identical to what tuning reads), the locked test for all / seen / unseen PCs before and
after the alert list's known-problem rule, the fresh-PC test; the one-week-per-PC and no-overlap checks; the leak check
and its self-test; the pull check (can a quick model tell fresh-control negatives from unseen locked-test negatives?);
the handling of the last days; and what the v5 ticket link (exactly one machine) changes compared with v4's link.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import hashlib

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402


def table(df):
    g = df.groupby(["week", "role"])
    out = pd.DataFrame({"examples": g.size(), "device_health": g["label_hw"].sum(),
                        "other_ticket_neg": g.apply(lambda d: int(((d["label_any"] == 1) & (d["label_hw"] == 0)).sum()),
                                                    include_groups=False),
                        "clean_neg": g.apply(lambda d: int((d["label_any"] == 0).sum()), include_groups=False)})
    return out.reset_index()


def kinds(d):
    return {"examples": int(len(d)), "device_health": int(d["label_hw"].sum()),
            "other_ticket_neg": int(((d["label_any"] == 1) & (d["label_hw"] == 0)).sum()),
            "clean_neg": int((d["label_any"] == 0).sum())}


def frame_hash(d):
    cols = ["host", "ref_date", "label_any", "label_hw", "issue_type", "source", "role", "week", "coverage_days"] \
        + C.FEATURE_COLS + C.PROFILE_COLS
    d = d[cols].sort_values(["host", "ref_date"]).reset_index(drop=True)
    return hashlib.sha256(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes()).hexdigest()[:16]


def pull_check(fresh_neg, unseen_neg, seed=0):
    """Quick check model (not the product model): 5-fold CV ROC-AUC of telling fresh-control negatives (1) from unseen
    locked-test negatives (0) on the 135 inputs, and the 5 inputs whose permutation lowers the held-out AUC most."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    x = pd.concat([fresh_neg[C.FEATURE_COLS], unseen_neg[C.FEATURE_COLS]]).to_numpy(float)
    y = np.r_[np.ones(len(fresh_neg), int), np.zeros(len(unseen_neg), int)]
    oof, fold_auc, imp = np.zeros(len(y)), [], np.zeros(x.shape[1])
    for tr, va in StratifiedKFold(5, shuffle=True, random_state=seed).split(x, y):
        m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, random_state=seed).fit(x[tr], y[tr])
        oof[va] = m.predict_proba(x[va])[:, 1]
        fold_auc.append(round(float(roc_auc_score(y[va], oof[va])), 4))
        imp += permutation_importance(m, x[va], y[va], scoring="roc_auc", n_repeats=3, random_state=seed,
                                      n_jobs=1).importances_mean / 5
    top = np.argsort(-imp)[:5]
    fr, un = pd.DataFrame(x[y == 1], columns=C.FEATURE_COLS), pd.DataFrame(x[y == 0], columns=C.FEATURE_COLS)
    return {"fresh_negatives": int(y.sum()), "unseen_locked_test_negatives": int((y == 0).sum()),
            "roc_auc_out_of_fold": round(float(roc_auc_score(y, oof)), 4), "roc_auc_per_fold": fold_auc,
            "top5_inputs": [{"input": C.FEATURE_COLS[i], "auc_drop_when_permuted": round(float(imp[i]), 4),
                             "median_fresh": round(float(fr.iloc[:, i].median()), 4),
                             "median_unseen": round(float(un.iloc[:, i].median()), 4)} for i in top],
            "flag_above_0.60": bool(roc_auc_score(y, oof) > 0.60)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", required=True)
    ap.add_argument("--out", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_splits_dry_run"))
    a = ap.parse_args()
    if not SP.v5():
        sys.exit("configs/splits.yaml PROTOCOL is not v5")
    res = {"protocol": SP.describe(), "window": None}
    full, st = V5.build(include_test=True, log=lambda *x: None)
    res["window"], res["build"] = st["window"], {k: v for k, v in st.items() if k != "window"}
    full["fold"] = [V5.fold_of(w) if r == "train" else "" for w, r in zip(full["week"], full["role"])]

    # ---- per week and role
    per = table(full)
    res["per_week_role"] = per.to_dict("records")
    # ---- folds
    tr_rows = full[full["role"] == "train"]
    folds = []
    for lab, trm, vam in SP.fold_masks(tr_rows["week"].to_numpy()):
        folds.append({"fold": lab, "train_examples": int(trm.sum()), "train_device_health": int(tr_rows["label_hw"][trm].sum()),
                      "validate_examples": int(vam.sum()), "validate_device_health": int(tr_rows["label_hw"][vam].sum())})
    res["folds"] = folds
    res["final_training"] = {"weeks": SP.P["final_training_weeks"], "examples": int(len(tr_rows)),
                             "device_health": int(tr_rows["label_hw"].sum())}
    # step 1: the training rows are exactly what tuning reads (built separately with data cut at the label cut-off)
    tune, _ = V5.build(include_test=False, log=lambda *x: None)
    res["final_training"]["identical_to_tuning_frame"] = bool(len(tune) == len(tr_rows)
                                                              and frame_hash(tune) == frame_hash(tr_rows))
    res["final_training"]["fingerprint"] = frame_hash(tr_rows)
    lt_all = full[full["role"] == "test"]
    fr = full[full["role"] == "fresh_test"]
    lv = full[full["role"] == "live"]
    res["live_check"] = {"weeks": SP.P.get("live_check", {}).get("weeks"),
                         **{name: {"before_rule": kinds(d), "scored": kinds(d[~d["known_problem"]])}
                            for name, d in (("all", lv), ("seen", lv[lv["seen"]]), ("unseen", lv[~lv["seen"]]))}}
    # ---- locked test as the product scores it: all / seen / unseen, before and after the known-problem rule
    lt = lt_all[~lt_all["known_problem"]]
    res["locked_test"] = {"weeks": SP.P["locked_test_weeks"],
                          "known_problem_rule": f"any ticket opened in the {C.RECENT_TICKET_DAYS} days up to and "
                                                f"including the scoring day (window end = reference day - {C.GAP})"}
    for name in ("all", "seen", "unseen"):
        def part(d):
            return d if name == "all" else d[d["seen"] == (name == "seen")]
        b, k = part(lt_all), part(lt_all[lt_all["known_problem"]])
        res["locked_test"][name] = {"before_rule": kinds(b), "removed_by_known_problem_rule": kinds(k),
                                    "scored": kinds(part(lt))}
    lt_pos = lt[(lt["label_hw"] == 1) & ~lt["seen"]]
    res["fresh_pc_test"] = {"positives (= unseen locked-test device-health PCs, never in training)": int(len(lt_pos)),
                            "fresh_negatives": int(len(fr)), "examples": int(len(lt_pos) + len(fr)),
                            "fresh_negatives_removed_by_known_problem_rule": int(fr["known_problem"].sum())}
    # ---- step 6: pull check
    unseen_neg = lt[(lt["label_hw"] == 0) & ~lt["seen"]]
    res["pull_check"] = pull_check(fr, unseen_neg)
    res["pull_check"]["clean_only_variant (unseen clean negatives only)"] = {
        k: v for k, v in pull_check(fr, unseen_neg[unseen_neg["label_any"] == 0]).items() if k != "top5_inputs"}
    # ---- guarantees
    unseen, seen = lt_all[~lt_all["seen"]], lt_all[lt_all["seen"]]
    tr_hosts, fr_hosts = set(tr_rows["host"]), set(fr["host"])
    inc_lt = lt_all[lt_all["source"] == "incident"]
    res["checks"] = {
        "one_training_row_per_pc": bool(tr_rows["host"].is_unique),
        "one_locked_test_row_per_pc": bool(lt_all["host"].is_unique),
        "one_fresh_row_per_pc": bool(fr["host"].is_unique),
        "unseen_test_pcs_in_training": len(tr_hosts & set(unseen["host"])),
        "seen_test_pcs_without_training_row": len(set(seen["host"]) - tr_hosts),
        "fresh_pcs_in_training_or_locked_test": len(fr_hosts & (tr_hosts | set(lt_all["host"]))),
        "fresh_positives_in_training": len(set(lt_pos["host"]) & tr_hosts),
        "test_labels_outside_28Sep_10Oct": int((~inc_lt["ref_date"].between(pd.Timestamp(SP.P["test_days"]["first"]),
                                                                            pd.Timestamp(SP.P["test_days"]["last"]))).sum()),
        "training_rows_after_cutoff": int((tr_rows["ref_date"] > SP.label_cutoff()).sum()),
        "training_rows_outside_W35_W39": int((~tr_rows["week"].isin(SP.P["final_training_weeks"])).sum()),
        "test_rows_outside_W40_W41": int((~pd.concat([lt_all, fr])["week"].isin(SP.P["locked_test_weeks"])).sum()),
        "live_rows_outside_W42_W43": int((~lv["week"].isin(SP.P.get("live_check", {}).get("weeks", []))).sum()),
        "live_labels_outside_12_21_oct": int((~lv.loc[lv["source"] == "incident", "ref_date"].between(
            pd.Timestamp(SP.P["live_check"]["first"]), pd.Timestamp(SP.P["live_check"]["last"]))).sum())
        if SP.P.get("live_check") else 0,
        "latest_window_end": str((full["ref_date"] - pd.Timedelta(days=C.GAP)).max().date()),
        "telemetry_end": SP.P["telemetry_end"]}
    # leak check self-test: a test-week row or a late ticket in a training frame must stop the run
    leak = {}
    for name, d in (("final training rows (full build)", tr_rows.drop(columns=["seen", "known_problem", "fold"])),
                    ("tuning frame", tune)):
        try:
            SP.check_no_leak(d, "dry run")
            leak[name] = "passed"
        except SP.LeakError as e:
            leak[name] = f"FAILED: {e}"
    res["leak_check"] = leak
    sample = tr_rows.head(50).copy()
    trips = {}
    for name, bad in (("a W40 row", pd.concat([sample, lt.head(1)])),
                      ("a ticket opened after the cut-off", sample.assign(ref_date=sample["ref_date"].where(
                          sample.index != sample.index[0], pd.Timestamp("2026-09-30"))))):
        try:
            SP.check_no_leak(bad, "self-test")
            trips[name] = "NOT STOPPED"
        except SP.LeakError:
            trips[name] = "stopped (LeakError)"
    if SP.population() == "store":           # population check: a row from a pull selected by tickets must stop the run
        try:
            SP.check_population(sample.assign(pull="new_or_text"), "self-test")
            trips["a row from a pull selected by tickets"] = "NOT STOPPED"
        except SP.LeakError:
            trips["a row from a pull selected by tickets"] = "stopped (LeakError)"
        res["population"] = {"variant": SP.VARIANT, "population": SP.population(),
                             "pulls_in_examples": {f"{r} / {p}": int(n) for (r, p), n in full.groupby(["role", "pull"]).size().items()}}
    res["leak_check_self_test"] = trips
    # ---- last days of the locked test
    t = lt_all[lt_all["label_hw"] == 1]
    res["last_days"] = {
        "device_health_by_day_W41": {str(d.date()): int(n) for d, n in t[t["week"] == "2026-W41"]["ref_date"].value_counts().sort_index().items()},
        "negative_days_drawn_from": f"{SP.P['test_days']['first']}..{SP.P['test_days']['last']} excluding "
                                    f"{', '.join(SP.P['test_days']['exclude'])}",
        "11 Oct examples": int((full["ref_date"] == pd.Timestamp("2026-10-11")).sum())}
    # ---- step 7: v5 link (exactly one machine) vs v4 link
    t5, t4 = ST.tickets_v5(), ST.tickets_v5(link="v4")
    m = t5[["number", "host", "match", "is_hardware"]].merge(t4[["number", "host"]], on="number", suffixes=("_v5", "_v4"))
    ch = m[m["host_v5"] != m["host_v4"]]
    pcs = ST.usable_pcs_v5(("main",))
    a4, _ = V5.assign(t4, pcs, set(), include_test=True)
    a5, _ = V5.assign(t5, pcs, set(), include_test=True)
    a4 = a4[~a4["seen"] & (a4["role"] != "live")]       # one membership row per PC, as compared before
    a5 = a5[~a5["seen"] & (a5["role"] != "live")]
    j = a5.merge(a4, on="host", suffixes=("_v5", "_v4"))
    diff = j[(j["role_v5"] != j["role_v4"]) | (j["label_hw_v5"] != j["label_hw_v4"]) | (j["ref_date_v5"] != j["ref_date_v4"])]
    res["link_v5_vs_v4"] = {
        "tickets_linked_v4": int((m["host_v4"] != "").sum()), "tickets_linked_v5": int((m["host_v5"] != "").sum()),
        "tickets_changed": int(len(ch)), "device_health_tickets_changed": int(ch["is_hardware"].astype(bool).sum()),
        "changed_by_reason_v5": ch["match"].value_counts().to_dict(),
        "pcs_with_changed_tickets": int(len(set(ch["host_v5"]) | set(ch["host_v4"]) - {""})),
        "examples_with_label_or_role_changed": int(((j["role_v5"] != j["role_v4"]) | (j["label_hw_v5"] != j["label_hw_v4"])
                                                    | (j["label_any_v5"] != j["label_any_v4"])).sum()),
        "examples_with_only_reference_day_shifted": int(((j["role_v5"] == j["role_v4"]) & (j["label_hw_v5"] == j["label_hw_v4"])
                                                         & (j["label_any_v5"] == j["label_any_v4"])
                                                         & (j["ref_date_v5"] != j["ref_date_v4"])).sum()),
        "device_health_pcs_changed": int(((j["label_hw_v5"] == 1) ^ (j["label_hw_v4"] == 1)).sum()),
        "device_health_examples_v4_vs_v5": [int(a4["label_hw"].sum()), int(a5["label_hw"].sum())],
        "registry": json.load(open(C.DATA / "_build" / "pc_keys.json"))}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "counts.json").write_text(json.dumps(res, indent=1, default=str))
    pd.set_option("display.width", 200)
    print(f"[dry run] {SP.describe()}")
    print(f"window: lookback {st['window']['lookback']}d, gap {st['window']['gap']}d, min coverage "
          f"{st['window']['min_coverage']}d | dropped for low coverage: {st['dropped_low_coverage']}")
    print(per.to_string(index=False))
    print(pd.DataFrame(folds).to_string(index=False))
    print(f"final_training: {res['final_training']}")
    print(f"{'locked test':<10} {'':<34} examples  device_health  other_ticket_neg  clean_neg")
    for name in ("all", "seen", "unseen"):
        for stage in ("before_rule", "removed_by_known_problem_rule", "scored"):
            c = res["locked_test"][name][stage]
            print(f"{name:<10} {stage:<34} {c['examples']:>8}  {c['device_health']:>13}  {c['other_ticket_neg']:>16}  "
                  f"{c['clean_neg']:>9}")
    for k in ("live_check", "fresh_pc_test", "pull_check", "checks", "leak_check", "leak_check_self_test", "last_days"):
        print(f"{k}: {res[k]}")
    print("link_v5_vs_v4:", {k: v for k, v in res["link_v5_vs_v4"].items() if k != "registry"})
    print(f"saved {out / 'counts.json'}")


if __name__ == "__main__":
    main()
