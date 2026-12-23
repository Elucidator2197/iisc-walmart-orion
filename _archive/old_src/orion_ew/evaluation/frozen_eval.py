"""M5 - The frozen model on genuinely new weeks (prospective test).

The model frozen on 13 Sep (artifacts/frozen/2026-09-13/, trained on W35-W37 before the S0 pull) scores devices in
the four weeks after the label cut-off: W38-W41 (14 Sep - 10 Oct; W41 partial). Nothing from these weeks reached any
training, tuning or calibration step.
  * positives: devices whose first device-health ticket in the period opens in it and that had no ticket in the
    RECENT_TICKET_DAYS before it (the product's "new early warning" population);
  * other-ticket negatives (D11): devices whose first ticket in the period is not device health, with no
    device-health ticket in the period and no ticket in the RECENT_TICKET_DAYS before;
  * clean controls: no ticket in any pulled SNOW week, reference dates drawn from the positives' dates;
  * features: each model's own window (frozen: its freeze-time settings; current: today's tuned settings); a device
    must meet both coverage rules, so every score is on the same rows.
Compared: frozen model, current production model (labels <= 13 Sep), hardware-model ticket rate.
Run: python3 -m orion_ew.evaluation.frozen_eval
"""

import json

import joblib
import numpy as np
import pandas as pd

from orion_ew.evaluation import baselines as BL
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.models import model as M
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.frozen_eval")["RESULTS"]
FROZEN = _paths("evaluation.frozen_eval")["FROZEN"]
_FT = json.loads((FROZEN / "tuned_params.json").read_text()) if (FROZEN / "tuned_params.json").exists() else {}
FROZEN_LOOKBACK = _FT.get("window", {}).get("lookback", 21)
FROZEN_MIN_COVERAGE = _FT.get("window", {}).get("min_coverage", 7)
FROZEN_PROFILE = _FT.get("features", {}).get("profile", True)
PERIOD = _cfg("evaluation", "frozen_eval")["PERIOD"]
N_BOOT = _cfg("evaluation", "frozen_eval")["N_BOOT"]
GROUPS = _cfg("evaluation", "frozen_eval")["GROUPS"]
FRESH_PRED = _paths("evaluation.frozen_eval")["FRESH_PRED"]
FRESH_INFO = _paths("evaluation.frozen_eval")["FRESH_INFO"]


def frozen_x(store, hosts, ends, devices, history=None):
    """The frozen model's own inputs (window, coverage rule, profile as at freeze), not today's tuned settings."""
    x, cov = F.feature_matrix(store, list(hosts), list(ends), FROZEN_LOOKBACK - C.GAP)
    if FROZEN_PROFILE:
        x = np.hstack([x, F.profile_codes(list(hosts), devices, list(ends), history)])
    return x, cov >= FROZEN_MIN_COVERAGE


def fresh_store():
    """D1 fresh controls in their own store (never mixed into training data); VMs dropped (D10)."""
    if not C.FRESH_TELEMETRY.exists():
        return None, None, 0
    dev = pd.read_parquet(C.FRESH_DEVICES)
    vms = set(dev.loc[dev["is_virtual"] == "Yes", "host"]) if C.EXCLUDE_VIRTUAL else set()
    tel = pd.read_parquet(C.FRESH_TELEMETRY)
    return F.TelemetryStore(tel[~tel["host"].isin(vms)]), dev, len(vms)


def trained_hosts():
    """Devices either model was trained on: the frozen model's training set and the current one."""
    seen = set(pd.read_parquet(C.TRAINING_SET, columns=["host"])["host"])
    p = C.ARTIFACTS / "pre_s0" / "training_set.parquet"
    return seen | (set(pd.read_parquet(p, columns=["host"])["host"]) if p.exists() else set())


def fresh_cohort(rows, log=print):
    """Fresh controls with reference dates drawn from the positives' (as for the clean controls), same two coverage
    rules; inputs built from their own store and profile history."""
    st, dev, n_vm = fresh_store()
    if st is None:
        return None
    hosts = sorted(st.index)
    rng = np.random.default_rng(C.RANDOM_STATE + 1)
    refs = rows.loc[rows["group"] == "y", "ref_date"].values
    fr = pd.DataFrame({"host": hosts, "ref_date": pd.to_datetime(rng.choice(refs, len(hosts))), "group": "fresh"})
    ends = np.array([F.to_day(r) - C.GAP for r in fr["ref_date"]])
    x, cov = F.feature_matrix(st, hosts, list(ends), C.LOOKBACK - C.GAP)
    xf, ok_frozen = frozen_x(st, hosts, ends, dev, C.FRESH_PROFILE_HISTORY)
    keep = (cov >= C.MIN_COVERAGE) & ok_frozen
    fr = fr[keep].reset_index(drop=True)
    fr["y"] = 0
    fr["week"] = "W" + fr["ref_date"].dt.isocalendar()["week"].astype(str)
    fr = pd.concat([fr, pd.DataFrame(x[keep], columns=C.FEATURE_COLS)], axis=1)
    xm = np.hstack([x[keep], F.profile_codes(fr["host"], dev, ends[keep], C.FRESH_PROFILE_HISTORY)]) \
        if C.PROFILE else x[keep]
    info = {"fresh_pulled": len(dev), "fresh_vms": n_vm, "fresh_scored": int(keep.sum()),
            "fresh_eligible_share": float(keep.sum() / len(dev))}
    log(f"  fresh controls: {info['fresh_scored']:,} of {len(dev):,} scored ({n_vm} VMs, {int((~keep).sum())} short "
        "coverage)")
    return fr, xm, xf[keep], dev, info


def cohort(store, log=print):
    inc = pd.read_parquet(C.INCIDENTS)
    inc = inc[inc["host"].fillna("").isin(store.index)]
    devices = pd.read_parquet(C.DEVICES)
    lo, hi = pd.Timestamp(PERIOD[0]), pd.Timestamp(PERIOD[1]) + pd.Timedelta(days=1)
    inp = inc[(inc["opened_at"] >= lo) & (inc["opened_at"] < hi)].sort_values("opened_at")
    hw_hosts = set(inp.loc[inp["is_hardware"].astype(bool), "host"])
    first_hw = inp[inp["is_hardware"].astype(bool)].groupby("host").first().reset_index()
    first_other = inp[~inp["host"].isin(hw_hosts)].groupby("host").first().reset_index()
    cand = pd.concat([first_hw.assign(group="y"), first_other.assign(group="other")], ignore_index=True)
    # No ticket of any kind in the RECENT_TICKET_DAYS before the reference ticket: a new warning, not a known problem.
    t = inc[["host", "opened_at"]].merge(cand[["host", "opened_at"]].rename(columns={"opened_at": "ref"}), on="host")
    recent = set(t.loc[(t["opened_at"] < t["ref"]) &
                       (t["opened_at"] >= t["ref"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
    cand = cand[~cand["host"].isin(recent)]
    pos = pd.DataFrame({"host": cand["host"], "ref_date": cand["opened_at"].dt.normalize(), "group": cand["group"]})
    ctrl = sorted(set(devices.loc[devices["pool"] == "control_pull", "host"]) - set(inc["host"]))
    rng = np.random.default_rng(C.RANDOM_STATE)
    refs = pos.loc[pos["group"] == "y", "ref_date"].values
    neg = pd.DataFrame({"host": ctrl, "ref_date": pd.to_datetime(rng.choice(refs, len(ctrl))), "group": "control"})
    rows = pd.concat([pos, neg], ignore_index=True)
    rows["y"] = (rows["group"] == "y").astype(int)
    iso = rows["ref_date"].dt.isocalendar()
    rows["week"] = "W" + iso["week"].astype(str)
    ends = np.array([F.to_day(r) - C.GAP for r in rows["ref_date"]])
    x, cov = F.feature_matrix(store, rows["host"].tolist(), list(ends), C.LOOKBACK - C.GAP)
    xf, ok_frozen = frozen_x(store, rows["host"].tolist(), ends, devices)
    # One cohort for every score: eligible under the current rule AND the frozen model's own rule.
    keep = (cov >= C.MIN_COVERAGE) & ok_frozen
    rows = rows[keep].reset_index(drop=True)
    rows = pd.concat([rows, pd.DataFrame(x[keep], columns=C.FEATURE_COLS)], axis=1)
    xm = np.hstack([x[keep], F.profile_codes(rows["host"], devices, ends[keep])]) if C.PROFILE else x[keep]
    n = rows["group"].value_counts()
    log(f"  W38-W41 cohort: {n.get('y', 0)} device-health, {n.get('other', 0):,} other-ticket, "
        f"{n.get('control', 0):,} clean controls ({int((~keep).sum())} dropped: < {C.MIN_COVERAGE} days in the current "
        f"window or < {FROZEN_MIN_COVERAGE} days in the frozen model's {FROZEN_LOOKBACK}-day lookback)")
    return rows, xm, devices, xf[keep]


def scores(rows, xm, devices, xf):
    frozen = joblib.load(FROZEN / "model.joblib")["models"]["hw"]
    current = M.load()["models"]["hw"]
    train = pd.read_parquet(C.TRAINING_SET)
    train = M.target_frame(train[train["source"] != "feedback"], "hw")[0]
    model_of = devices.drop_duplicates("host").set_index("host")["model"]
    hw_tr = train["host"].map(model_of).fillna("unknown").astype(str).to_numpy()
    hw_te = rows["host"].map(model_of).fillna("unknown").astype(str).to_numpy()
    # B2: the same baseline fitted only on what was known at freeze time (the frozen model's own training set).
    old = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "training_set.parquet")
    old = old[(old["source"] != "feedback") & ((old["label_hw"] == 1) | (old["label_any"] == 0))]
    old_model = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "devices.parquet").drop_duplicates("host") \
        .set_index("host")["model"]
    hw_old = old["host"].map(old_model).fillna("unknown").astype(str).to_numpy()
    return {"Frozen model (13 Sep, before S0)": frozen.predict_proba(xf)[:, 1],
            "Current model (D10 + D11, retuned, labels <= 13 Sep)": current.predict_proba(xm)[:, 1],
            "Hardware-model ticket rate": BL.scores(train, rows, train["label_hw"].to_numpy(), hw_tr,
                                                    hw_te)["base_hw_model_rate"],
            "Hardware-model ticket rate, frozen-time (fair baseline for the frozen model)":
                BL.scores(old, rows, old["label_hw"].to_numpy(), hw_old, hw_te)["base_hw_model_rate"]}


CONTRASTS = _cfg("evaluation", "frozen_eval")["CONTRASTS"]
FRESH_CONTRASTS = _cfg("evaluation", "frozen_eval")["FRESH_CONTRASTS"]


def table(rows, sc, n_boot, contrasts=CONTRASTS):
    out, frozen = [], list(sc.values())[0]
    for cname, negs in contrasts.items():
        m = rows["group"].isin(("y",) + negs).to_numpy()
        y = rows["y"].to_numpy()[m]
        for name, s in sc.items():
            a, ap = EV.auc_with_ci(y, s[m], n_boot), EV.pr_auc_with_ci(y, s[m], n_boot)
            out.append({"contrast": cname, "score": name, "positives": int(y.sum()), "negatives": int((y == 0).sum()),
                        "ROC-AUC": f"{a['value']:.3f} ({a['ci_low']:.3f}-{a['ci_high']:.3f})",
                        "PR-AUC": f"{ap['value']:.3f} (base {ap['base_rate']:.3f})",
                        "DeLong p vs frozen": "-" if s is frozen else f"{EV.delong_test(y, frozen[m], s[m])['p_value']:.3g}"})
    return pd.DataFrame(out)


def by_week(rows, sc):
    from sklearn.metrics import roc_auc_score
    out = []
    for wk, part in rows.groupby("week"):
        r = {"week": wk, "device health": int(part["y"].sum()), "other ticket": int((part["group"] == "other").sum()),
             "clean controls": int((part["group"] == "control").sum())}
        for cname, negs in (("vs clean", ("control",)), ("vs everyone", ("control", "other"))):
            m = (rows["week"] == wk).to_numpy() & rows["group"].isin(("y",) + negs).to_numpy()
            y = rows["y"].to_numpy()[m]
            for name, s in sc.items():
                r[f"{name.split(' (')[0]} {cname}"] = round(roc_auc_score(y, s[m]), 3) if 0 < y.sum() < len(y) else None
        out.append(r)
    return pd.DataFrame(out)


def d11_check(store, rows, xm, n_boot, seeds=3):
    """Same data and settings, trained with and without other-ticket negatives (D11); seed-averaged scores."""
    inc, dev = pd.read_parquet(C.INCIDENTS), pd.read_parquet(C.DEVICES)
    flag, seed0, sc = C.OTHER_TICKETS_AS_NEGATIVES, C.RANDOM_STATE, {}
    try:
        for name, other in (("Clean controls only", False), ("D11: + other-ticket devices", True)):
            C.OTHER_TICKETS_AS_NEGATIVES = other
            tr = F.build_training_set(store, inc, dev, None, lambda *a: None, write=False)
            df = M.target_frame(tr[tr["source"] != "feedback"], "hw")[0]
            runs = []
            for k in range(seeds):
                C.RANDOM_STATE = seed0 + k
                runs.append(M.fit(M.model_x(df), df["label_hw"].to_numpy()).predict_proba(xm)[:, 1])
            sc[name] = np.mean(runs, axis=0)
    finally:
        C.OTHER_TICKETS_AS_NEGATIVES, C.RANDOM_STATE = flag, seed0
    return table(rows, sc, n_boot)


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[M5] frozen model on the new weeks W38-W41")
    store = F.TelemetryStore()
    rows, xm, devices, xf = cohort(store, log)
    sc = scores(rows, xm, devices, xf)
    seen = set(pd.read_parquet(C.ARTIFACTS / "pre_s0" / "training_set.parquet", columns=["host"])["host"]) \
        if (C.ARTIFACTS / "pre_s0" / "training_set.parquet").exists() else set()
    unseen = ~rows["host"].isin(seen).to_numpy()
    t_all = table(rows, sc, n_boot)
    t_new = table(rows[unseen].reset_index(drop=True), {k: v[unseen] for k, v in sc.items()}, n_boot)
    t_fresh = t_fresh_unseen = None
    fresh = fresh_cohort(rows, log)
    if fresh is not None:
        fr, xmf, xff, fdev, finfo = fresh
        scf = scores(fr, xmf, pd.concat([devices, fdev], ignore_index=True), xff)
        tk = rows["group"].isin(("y", "other")).to_numpy()
        cols = ["host", "ref_date", "group", "y", "week"]
        comb = pd.concat([rows.loc[tk, cols], fr[cols]], ignore_index=True)
        csc = {k: np.r_[v[tk], scf[k]] for k, v in sc.items()}
        un = ~comb["host"].isin(trained_hosts()).to_numpy()
        t_fresh = table(comb, csc, n_boot, FRESH_CONTRASTS)
        t_fresh_unseen = table(comb[un].reset_index(drop=True), {k: v[un] for k, v in csc.items()}, n_boot,
                               FRESH_CONTRASTS)
        pd.DataFrame({"unseen_by_both_models": un, "y": comb["y"], "group": comb["group"], "week": comb["week"],
                      **csc}).to_parquet(FRESH_PRED, index=False)
        finfo.update({"positives": int(comb["y"].sum()), "positives_unseen": int((comb["y"].to_numpy() == 1)[un].sum()),
                      "other_ticket": int((comb["group"] == "other").sum()),
                      "other_ticket_unseen": int(((comb["group"] == "other").to_numpy() & un).sum())})
        FRESH_INFO.write_text(json.dumps(finfo, indent=2))
        for _, r in t_fresh.iterrows():
            log(f"    {r['contrast']:<34} {r['score']}: ROC-AUC {r['ROC-AUC']}, p vs frozen {r['DeLong p vs frozen']}")
    weeks = by_week(rows, sc)
    t_d11 = d11_check(store, rows, xm, n_boot)
    for _, r in t_d11.iterrows():
        log(f"    D11 check {r['contrast']:<18} {r['score']}: ROC-AUC {r['ROC-AUC']}, p {r['DeLong p vs frozen']}")
    old = C.EVAL / "m5_w40_predictions.parquet"
    if old.exists():
        old.unlink()
    pd.DataFrame({"host_seen_in_frozen_training": ~unseen, "y": rows["y"], "group": rows["group"], "week": rows["week"],
                  **sc}).to_parquet(C.EVAL / "m5_new_weeks_predictions.parquet", index=False)
    for _, r in t_all.iterrows():
        log(f"    {r['contrast']:<18} {r['score']}: ROC-AUC {r['ROC-AUC']}, p vs frozen {r['DeLong p vs frozen']}")
    card = json.loads((FROZEN / "model_card.json").read_text())["targets"]["hw"]
    lines = ["# M5 - Frozen model on the new weeks (W38-W41)", "",
             f"*The model frozen on 13 Sep (trained on W35-W37 before the S0 pull) scores the four weeks after the label "
             f"cut-off ({PERIOD[0]} - {PERIOD[1]}; W41 partial). Nothing from these weeks reached training, tuning or "
             f"calibration. Positives: first device-health ticket in the period, no ticket in the {C.RECENT_TICKET_DAYS} "
             "days before. Other-ticket negatives: first ticket in the period is not device health, no device-health "
             "ticket in the period, none in the days before. Clean controls: no ticket in any pulled SNOW week, "
             "reference dates drawn from the positives'. Virtual machines excluded (D10). Each model is scored with "
             f"its own inputs: the frozen model with its freeze-time window ({FROZEN_LOOKBACK}-day lookback, >= "
             f"{FROZEN_MIN_COVERAGE} days{', device profile' if FROZEN_PROFILE else ''}), the current model with "
             f"today's ({C.LOOKBACK}-day lookback, >= {C.MIN_COVERAGE} days{', device profile' if C.PROFILE else ''}); "
             f"devices must meet both coverage rules. 95% CIs: bootstrap ({n_boot}); p: DeLong.*", "",
             f"Frozen model on its own locked week W37 (vs clean controls, reference): ROC-AUC {card['auc']:.3f}.", "",
             "## How to read this report (F3)", "",
             "- **Primary, clean out-of-time test: the frozen model** (`artifacts/frozen/2026-09-13/`, frozen 9 Oct "
             "with labels up to 13 Sep, before any W38-W41 result was looked at; a partial W38-W40 ticket pull "
             "existed then but was never used). Nothing about it was chosen after seeing these weeks.",
             "- **Secondary, post-hoc: the current model.** Its W38-W41 numbers are not a clean test. The first M5 run "
             "(W40, 10 Oct) was seen before decisions D10 (exclude VMs) and D11 (other-ticket negatives), the retune "
             "(minimum coverage 7 -> 14 days) and the Orion top-up were made, and the same weeks are scored here. "
             "Labels still stop at 13 Sep and no setting was tuned on W38-W41, but the design choices were made "
             "with these weeks in view. Treat current-model rows, the D11 check and current-vs-frozen p-values as "
             "supporting evidence only.",
             "- Two hardware-model ticket-rate baselines (B2): the **frozen-time** one is fitted only on the frozen "
             "model's own training set (labels to 13 Sep, the data known on 9 Oct; 11,941 devices) and is the fair "
             "comparison for the frozen model. The other is fitted on the current, larger training set (same label "
             "cut-off, more devices linked after the S0 pull) and goes with the current model.", "",
             "The frozen model was trained against clean controls only; the current model also against other-ticket "
             "devices (D11), so 'vs other tickets' is where they should differ most.", "",
             "## All devices (frozen = primary; current = secondary, post-hoc)", "", EV._md(t_all, index=False), "",
             "## By week (ROC-AUC, point values; current-model columns are post-hoc)", "",
             EV._md(weeks, index=False), "",
             "## Devices the frozen model never saw in training", "", EV._md(t_new, index=False), "",
             *([] if t_fresh is None else [
                 "## Device-disjoint test: fresh controls (v4 Tier 3, D1-D2)", "",
                 f"The clean controls above were pulled before training, and the current model trained on them. Here "
                 f"the negatives are {finfo['fresh_scored']:,} **fresh controls**: random Orion devices active in "
                 f"W38-W41, never pulled before and with no ticket in any SNOW pull (hostname or serial), pulled on 12 "
                 f"Oct and never trained on ({finfo['fresh_pulled']:,} pulled, {finfo['fresh_vms']} VMs dropped, the "
                 "rest below the coverage rules). Reference dates are drawn from the positives', as for the clean "
                 "controls; each model uses its own inputs. Positives and other-ticket devices are the same as above.",
                 "", "### All positives", "", EV._md(t_fresh, index=False), "",
                 f"### Device-disjoint: devices neither model trained on ({finfo['positives_unseen']} of "
                 f"{finfo['positives']} positives, {finfo['other_ticket_unseen']:,} of {finfo['other_ticket']:,} "
                 "other-ticket devices, every fresh control)", "",
                 EV._md(t_fresh_unseen, index=False), ""]),
             "## D11 check: the same model with and without other-ticket negatives (post-hoc)", "",
             "The frozen model differs from the current one in more than D11 (pre-S0 data, 7-day minimum coverage, "
             "VMs in), so "
             "this isolates D11: current data and settings, labels <= 13 Sep, trained twice (scores averaged over 3 "
             "seeds), scored on the same new-week devices. The p column compares with the first row of each contrast.",
             "", EV._md(t_d11, index=False), "",
             "## Coverage", "",
             "The S0 Orion pull chose ticket devices from the SNOW tickets known at pull time (up to the partial W40 "
             "pull); the top-up pull of 10 Oct added core telemetry for the 6,897 ticket devices found through the "
             "W38-W41 tickets, so every week is covered.", "",
             "## Caveats", "",
             "- W41 is partial (SNOW pulled 10 Oct; telemetry to 9 Oct).",
             "- Only tickets that link to an Orion device count, as everywhere in the thesis.", ""]
    old_md = RESULTS / "m5_frozen_w40.md"
    if old_md.exists():
        old_md.unlink()
    (RESULTS / "m5_frozen_new_weeks.md").write_text("\n".join(lines), encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/m5_frozen_new_weeks.md")


if __name__ == "__main__":
    run()
