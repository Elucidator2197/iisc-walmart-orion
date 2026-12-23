"""25-C part 1: reasons (TreeSHAP of the saved weekly A4 boosters) for the 1% lists of test weeks 16-18, after a control on week 15. Nothing is trained, tuned or recalibrated.

Code that made the saved validation reasons: src/ew/explain_v1/why.py (run(), lines 111-221): the weekly A4 XGBoost boosters of results/direct_daily_v1/models/weekly_A4 (one per issue, median imputer, isotonic of the last four
training weeks), inputs built by ew.direct_daily.features (build_pairs), TreeSHAP by algos "explainer"/"tree_shap" (seed 0), the three inputs with the largest positive contribution are the reasons, the fleet value is the weighted
median (share for yes/no inputs) of the frame sample of the Saturday (explain_v1 why.fleet_values). Saved output: results/explain_v1/why_direct.parquet. The test scores were made by the same boosters with ew.final_v1.score_direct
(read caps lifted as ew.final_v1.lift).

    PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/P_25C_scripts/e1_reasons.py

Stage 1 control: the 2,890 alerts of the 1% list of week 15 recomputed and compared with the saved explanation file (stops with exit code 3 on any difference).
Stage 2 test weeks 16-18: the 1% list of each week (saved 5% lists of reports/e2e_24e/_work/test_lists5.npz, the alert's issue = the PC's top issue as lists_test of 25-B), with the read caps lifted as 25-B control (c); the
  explanation is also checked against the saved test scores (raw and calibrated chance of results/final_v1/scores/test_v2).
Stage 3 fleet values: the frame sample of the validation block has no test Saturday (ew.direct.data.load_block refuses the test block), so the fleet value of a test Saturday is the median (share) over all PCs the saved
  scoring scored on that Saturday (results/final_v1/scores/test_v2/eligible.npy), for the inputs that are reasons. Week 15 is run the same way, to show how far that is from the saved sample-based value.
Writes reports/p_25c/{why_test_weeks.parquet, control_w15.json, control_w15_columns.csv, reasons_test_summary.csv, fleet_check_w15.json, e1_run.log}; the saved explanation file is only read.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ew import algos  # noqa: E402
from ew.core import paths  # noqa: E402
from ew.direct_daily import eligible as EL  # noqa: E402
from ew.direct_daily import features as DF  # noqa: E402
from ew.direct_daily import score as SCR  # noqa: E402
from ew.explain_v1 import why as W  # noqa: E402
from ew.final_v1 import settings as FINAL_S  # noqa: E402
from ew.frame_v3b import settings as FS  # noqa: E402
from ew.frame_v3b import static as SC  # noqa: E402

OUT = ROOT / "reports" / "p_25c"
WORK = OUT / "_work"
WORK.mkdir(parents=True, exist_ok=True)
E2E = ROOT / "reports" / "e2e_24e" / "_work"
SEED, K = 0, 8
T0 = time.time()
MIN_FREE_GB = 5.0
TEST_IDX = {16: 0, 17: 1, 18: 2}
CHUNK_PCS = 30000


def log(m: str) -> None:
    line = f"[{time.time() - T0:6.0f} s] {m}"
    print(line, flush=True)
    with (OUT / "e1_run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def disk() -> float:
    g = shutil.disk_usage(ROOT).free / 1e9
    assert g >= MIN_FREE_GB, f"free disk {g:.1f} GB under {MIN_FREE_GB} GB"
    return g


class Reasons:
    """The explain_v1 code path, one Saturday at a time."""

    def __init__(self):
        self.wb = SCR.WeeklyBoosters("A4")
        self.names = self.wb.names
        self.plan = DF.Plan(1)
        assert self.names == self.plan.base_names(), "the weekly A4 columns are not the A4 input set"
        self.grp = W.input_groups(self.names)
        self.gnames = W.group_names()
        gidx = np.array([self.gnames.index(g) for g in self.grp])
        self.onehot = np.zeros((len(self.names), len(self.gnames)), dtype=np.float32)
        self.onehot[np.arange(len(self.names)), gidx] = 1.0
        pl = W.plain_table()
        self.plain = np.array([pl.loc[c, "plain_name"] if c in pl.index else c for c in self.names], dtype=object)
        self.flag = np.array([(pl.loc[c, "kind"] == "flag") if c in pl.index else False for c in self.names])
        self.iso = json.loads((SCR.wdir("A4") / "isotonic.json").read_text())["last4"]
        self.con = DF.connect()
        P = FS.load_population()
        self.L = SC.long_tickets(P, SC.open_forever(P))
        self.exps = {i: algos.build("explainer", "tree_shap", None, SEED).fit(self.wb.b[i], self.names) for i in range(K)}

    def explain(self, day: pd.Timestamp, pc_keys: np.ndarray, issues: np.ndarray, fleet: np.ndarray = None) -> pd.DataFrame:
        names, wb = self.names, self.wb
        pcs, row_of = np.unique(pc_keys, return_inverse=True)
        df = DF.build_pairs(self.plan, self.con, pcs, pd.DatetimeIndex([day] * len(pcs)), self.L, with_rc=False)[names]
        X = df.to_numpy(np.float32)
        Xi = np.where(np.isnan(X), wb.med[None, :], X)
        n = len(pc_keys)
        contrib = np.zeros((n, len(names) + 1), dtype=np.float32)
        for i in range(K):
            m = np.flatnonzero(issues == i)
            if len(m):
                contrib[m] = self.exps[i].explain(Xi[row_of[m]])
        margin = contrib.sum(1)
        raw = 1.0 / (1.0 + np.exp(-margin))
        cal = np.array([np.interp(raw[j], self.iso[str(int(issues[j]))]["x"], self.iso[str(int(issues[j]))]["y"]) for j in range(n)], dtype=np.float32)
        phi = contrib[:, :-1]
        order = np.argsort(-phi, axis=1)[:, :3]
        gs = phi @ self.onehot
        rec = {"day": day, "pc_key": pc_keys, "issue": issues, "raw_probability": raw.astype(np.float32), "score": cal}
        for r in range(3):
            j = order[:, r]
            rec[f"reason{r + 1}_input"] = np.array(names, dtype=object)[j]
            rec[f"reason{r + 1}_meaning"] = self.plain[j]
            rec[f"reason{r + 1}_group"] = np.array(self.grp, dtype=object)[j]
            rec[f"reason{r + 1}_push"] = phi[np.arange(n), j]
            rec[f"reason{r + 1}_value"] = X[row_of, j]
            rec[f"reason{r + 1}_is_yes_no"] = self.flag[j]
            rec[f"reason{r + 1}_fleet"] = fleet[j] if fleet is not None else np.full(n, np.nan)
        for k, g in enumerate(self.gnames):
            rec[f"push_{g}"] = gs[:, k]
        rec["top_group_by_push"] = np.array(self.gnames, dtype=object)[np.argmax(gs, axis=1)]
        rec["top_group_of_best_input"] = rec["reason1_group"]
        return pd.DataFrame(rec)


def same_float(a: np.ndarray, b: np.ndarray):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    both_nan = np.isnan(a) & np.isnan(b)
    exact = (a == b) | both_nan
    d = np.where(both_nan, 0.0, np.abs(a - b))
    return exact, d


def control_w15(R: Reasons):
    log("stage 1: control on week 15")
    saved = pd.read_parquet(ROOT / "results" / "explain_v1" / "why_direct.parquet")
    saved["day"] = pd.to_datetime(saved["day"])
    day = saved["day"].max()
    s = saved[(saved["source"] == "alert") & (saved["day"] == day) & saved["in_1pct"]].reset_index(drop=True)
    log(f"saved 1% alerts of the last validation Saturday (week 15): {len(s):,}")
    assert len(s) == 2890, len(s)
    assert not s.duplicated(["pc_key", "issue"]).any()
    fleet = W.fleet_values(R.names, R.flag)
    log("fleet values of the validation frame sample computed (saved method)")
    new = R.explain(day, s["pc_key"].to_numpy(dtype=object), s["issue"].to_numpy(int), fleet[day])
    log(f"week 15 recomputed: {len(new):,} rows; free disk {disk():.1f} GB")
    cols = [c for c in new.columns if c not in ("day", "pc_key", "issue")]
    rows = []
    bad_alert = np.zeros(len(s), bool)
    for c in cols:
        a, b = s[c], new[c]
        if a.dtype == object or b.dtype == object or a.dtype == bool:
            same = (a.astype(str).to_numpy() == b.astype(str).to_numpy())
            rows.append({"column": c, "kind": "text/flag", "alerts_equal": int(same.sum()), "alerts_total": len(s), "max_abs_diff": 0.0 if same.all() else float("nan")})
            bad_alert |= ~same
        else:
            ex, d = same_float(a.to_numpy(), b.to_numpy())
            rel_ok = d <= 1e-6 * np.maximum(1.0, np.abs(a.to_numpy(np.float64)))     # float32 precision of the stored file
            rows.append({"column": c, "kind": "number", "alerts_equal": int(ex.sum()), "alerts_equal_to_float32": int(rel_ok.sum()), "alerts_total": len(s), "max_abs_diff": float(d.max())})
            bad_alert |= ~rel_ok
    tab = pd.DataFrame(rows)
    tab.to_csv(OUT / "control_w15_columns.csv", index=False)
    three = np.ones(len(s), bool)
    for r in (1, 2, 3):
        three &= (s[f"reason{r}_input"].to_numpy() == new[f"reason{r}_input"].to_numpy())
    exact_all = np.ones(len(s), bool)
    for c in cols:
        if c in tab["column"].tolist():
            pass
    res = {"alerts": int(len(s)), "same_three_reasons_in_order": int(three.sum()), "alerts_with_any_difference_beyond_float32": int(bad_alert.sum()), "columns_compared": len(cols),
           "columns_all_exactly_equal": int(sum(1 for r in rows if r["alerts_equal"] == r["alerts_total"])), "largest_abs_diff_any_column": float(tab["max_abs_diff"].max()),
           "passed": bool(three.all() and not bad_alert.any())}
    (OUT / "control_w15.json").write_text(json.dumps(res, indent=1))
    log(f"control week 15: {res}")
    return res, day


def test_lists():
    z = np.load(E2E / "test_lists5.npz")
    out = {}
    for no, i in TEST_IDX.items():
        day = pd.Timestamp(str(z[f"sat_{i}"][0]))
        n1 = int(round(1.0 / 100.0 * int(z[f"n_{i}"][0])))
        out[no] = {"day": day, "pc_key": z[f"keys_{i}"][:n1].astype(object), "issue": z[f"top3_{i}"][:n1, 0].astype(int), "n": n1}
    return out


def lift():
    FS.LAST_READ_DAY = max(pd.Timestamp(x) for x in FINAL_S.TEST) - pd.Timedelta(days=1)
    FS.LAST_READ_WEEK = 43
    log(f"read caps lifted as 25-B: last reading day {FS.LAST_READ_DAY.date()}, last week file W{FS.LAST_READ_WEEK}")


def test_reasons(R: Reasons):
    lift()
    lists = test_lists()
    sc_all = pd.concat([pd.read_parquet(p) for p in sorted((ROOT / "results" / "final_v1" / "scores" / "test_v2").glob("chunk*.parquet"))], ignore_index=True)
    sc_all["day"] = pd.to_datetime(sc_all["day"]).astype("datetime64[ns]")
    parts, summ = [], []
    for no, d in lists.items():
        log(f"stage 2: week {no}, {d['n']:,} alerts")
        df = R.explain(d["day"], d["pc_key"], d["issue"])
        df.insert(0, "week", no)
        sc = sc_all[sc_all["day"] == d["day"]].set_index("pc_key").loc[d["pc_key"]]
        raw_saved = sc[[f"raw_{k}" for k in range(K)]].to_numpy(np.float64)[np.arange(len(df)), d["issue"]]
        cal_saved = sc[[f"p7d_issue{k}" for k in range(K)]].to_numpy(np.float64)[np.arange(len(df)), d["issue"]]
        dr = np.abs(df["raw_probability"].to_numpy(np.float64) - raw_saved)
        dc = np.abs(df["score"].to_numpy(np.float64) - cal_saved)
        summ.append({"week": no, "alerts": len(df), "max_abs_diff_raw_vs_saved_test_score": float(np.nanmax(dr)), "max_abs_diff_calibrated_vs_saved_test_score": float(np.nanmax(dc)),
                     "alerts_calibrated_diff_over_1e-3": int((dc > 1e-3).sum())})
        log(f"  week {no}: explained; against the saved test scores raw max {summ[-1]['max_abs_diff_raw_vs_saved_test_score']:.2e}, calibrated max {summ[-1]['max_abs_diff_calibrated_vs_saved_test_score']:.2e}; free disk {disk():.1f} GB")
        parts.append(df)
    return pd.concat(parts, ignore_index=True), summ, lists


def fleet_pass(R: Reasons, need: list, days: dict):
    """Per Saturday and needed input: the fleet median (share for yes/no inputs) over the PCs the saved scoring scored on that Saturday."""
    u = EL.universe()
    ev = np.load(ROOT / "results" / "final_v1" / "scores" / "validation_v2" / "eligible.npy")
    et = np.load(ROOT / "results" / "final_v1" / "scores" / "test_v2" / "eligible.npy")
    elig = {15: ev[:, 4], **{no: et[:, i] for no, i in TEST_IDX.items()}}
    for no in elig:
        log(f"  eligible PCs, week {no}: {int(elig[no].sum()):,}")
    union = np.zeros(len(u), bool)
    for v in elig.values():
        union |= v
    pcs_all = np.flatnonzero(union)
    sats = {no: days[no] for no in elig}
    first = min(sats.values()) - pd.Timedelta(days=DF.S.SPAN)
    last = max(sats.values()) - pd.Timedelta(days=1)
    n_chunks = int(np.ceil(len(pcs_all) / CHUNK_PCS))
    log(f"stage 3: fleet values for {len(need)} inputs, {len(pcs_all):,} PCs in {n_chunks} chunks")
    nidx = {n: R.names.index(n) for n in need}
    acc = {no: {n: [] for n in need} for no in elig}
    for ci in range(n_chunks):
        f = WORK / f"fleet_chunk{ci}.npz"
        if f.exists():
            z = np.load(f)
            for no in elig:
                for n in need:
                    acc[no][n].append(z[f"{no}|{n}"])
            continue
        t0 = time.time()
        disk()
        pc_idx = pcs_all[ci * CHUNK_PCS:(ci + 1) * CHUNK_PCS]
        arrays = DF.load_arrays(R.con, R.plan, u[pc_idx].to_numpy(), first, last)
        save = {}
        for no, s in sats.items():
            pl = np.flatnonzero(elig[no][pc_idx])
            m = len(pl)
            rows = pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": s})
            stat = DF.static_features(R.plan, R.con, rows, R.L)
            end = np.full(m, (s - first).days)
            st = DF.window_stats(R.plan, arrays, pl, end)
            read, rnames = DF.assemble(R.plan, st, m, False)
            rpos = {n: k for k, n in enumerate(rnames)}
            for n in need:
                v = read[:, rpos[n]] if n in rpos else stat[n].to_numpy()
                save[f"{no}|{n}"] = np.asarray(v, np.float32)
                acc[no][n].append(save[f"{no}|{n}"])
        np.savez(f, **save)
        log(f"  chunk {ci + 1}/{n_chunks} in {time.time() - t0:.0f} s; free disk {disk():.1f} GB")
    out = {}
    for no in elig:
        vec = {}
        for n in need:
            x = np.concatenate(acc[no][n]).astype(np.float64)
            ok = ~np.isnan(x)
            if R.flag[nidx[n]]:
                vec[n] = float(x[ok].mean()) if ok.any() else np.nan
            else:
                vec[n] = W.weighted_median(x, np.ones(len(x)))
        out[no] = vec
    return out


def main():
    disk()
    R = Reasons()
    log(f"setup done: {len(R.names)} inputs, free disk {disk():.1f} GB")
    res, day15 = control_w15(R)
    if not res["passed"]:
        log("CONTROL FAILED: stopping")
        sys.exit(3)
    allw, summ, lists = test_reasons(R)
    saved = pd.read_parquet(ROOT / "results" / "explain_v1" / "why_direct.parquet")
    saved["day"] = pd.to_datetime(saved["day"])
    s15 = saved[(saved["source"] == "alert") & (saved["day"] == day15) & saved["in_1pct"]]
    need = sorted(set(pd.concat([allw[f"reason{r}_input"] for r in (1, 2, 3)]).unique()) | set(pd.concat([s15[f"reason{r}_input"] for r in (1, 2, 3)]).unique()))
    days = {15: day15, **{no: lists[no]["day"] for no in lists}}
    fl = fleet_pass(R, need, days)
    # fill the fleet column of the test weeks
    for r in (1, 2, 3):
        allw[f"reason{r}_fleet"] = [fl[int(w)][n] for w, n in zip(allw["week"], allw[f"reason{r}_input"])]
    # how far the full-fleet value is from the saved sample-based value, week 15
    chk = {}
    fleet_saved = {}
    for r in (1, 2, 3):
        for n, v, f in zip(s15[f"reason{r}_input"], s15[f"reason{r}_fleet"], s15[f"reason{r}_is_yes_no"]):
            fleet_saved.setdefault(n, (float(v), bool(f)))
    rows = []
    for n, (v, f) in fleet_saved.items():
        full = fl[15][n]
        rows.append({"input_kind": "yes/no" if f else "reading", "sample_value": v, "full_fleet_value": full, "abs_diff": abs(v - full) if not (np.isnan(v) or np.isnan(full)) else np.nan})
    d = pd.DataFrame(rows)
    chk = {"inputs_checked": int(len(d)), "identical_values": int((d["abs_diff"] == 0).sum()), "abs_diff_median": float(d["abs_diff"].median()), "abs_diff_max": float(d["abs_diff"].max()),
           "yes_no_inputs": int((d["input_kind"] == "yes/no").sum()), "yes_no_abs_diff_max": float(d.loc[d["input_kind"] == "yes/no", "abs_diff"].max())}
    (OUT / "fleet_check_w15.json").write_text(json.dumps(chk, indent=1))
    d.to_csv(OUT / "fleet_check_w15_inputs.csv", index=False)
    log(f"fleet check week 15 (full fleet against the saved sample value): {chk}")
    # fleet values for week 15 are kept for the diagnostic of build_site_v2
    pd.DataFrame([{"week": w, "input": n, "fleet": v} for w, vv in fl.items() for n, v in vv.items()]).to_csv(OUT / "fleet_values_by_week.csv", index=False)
    allw.to_parquet(OUT / "why_test_weeks.parquet", index=False, compression="zstd")
    pd.DataFrame(summ).to_csv(OUT / "reasons_test_summary.csv", index=False)
    log(f"written why_test_weeks.parquet: {len(allw):,} rows; free disk {disk():.1f} GB; done")


if __name__ == "__main__":
    main()
