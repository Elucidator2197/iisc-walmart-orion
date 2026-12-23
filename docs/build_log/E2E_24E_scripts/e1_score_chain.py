"""24-E part 1 (the one heavy step): per-ticket flags for the end-to-end chain on validation (5 Saturdays, 8 Aug - 5 Sep) and on the five test Saturdays (12, 19, 26 Sep = weeks 16-18; 3, 10 Oct = check weeks 19, 20).

Nothing is trained or tuned. It re-uses the frozen pieces of FINAL_V1 part 2 (src/ew/final_v1): the saved direct scores (scores/validation_v2 = the saved validation scores, scores/test_v2), the RECONCILE_V1 ticket
definition (day 1-7 after a Saturday, PC scored that Saturday), the history-only graph rebuilt on every Saturday from the tickets resolved before it, the 41 saved fix-type centres, the 205 saved teams and the SAVED
LTRH rankers (results/kgh_v1/alerts_w15). The saved ranker is scored on the alert queries (PC, matched issue, Saturday) of the 5% list; the 0.1 / 0.25 / 1 % lists are nested inside it. Same code path as
block2.run_period; the difference is that the per-ticket flags are written out (no names: hashed keys only) so that part 2 can count anything from them.

Run (project folder, off VPN, one heavy process):
  PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/E2E_24E_scripts/e1_score_chain.py
Writes only reports/e2e_24e/_work/ (new files). The project log of final_v1 is NOT appended to: every log call is routed to the log of this folder.
"""
import os
import sys
import time
from pathlib import Path

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))

import shutil  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ew.compare_v1 import kg as K  # noqa: E402
from ew.final_v1 import block2 as B2  # noqa: E402
from ew.final_v1 import evaluate as EV  # noqa: E402
from ew.final_v1 import kgx  # noqa: E402
from ew.final_v1 import settings as S  # noqa: E402
from ew.frame_v3b import settings as FS  # noqa: E402
from ew.kg_v2 import evaluate as E2  # noqa: E402

WORK = ROOT / "reports" / "e2e_24e" / "_work"
WORK.mkdir(parents=True, exist_ok=True)
T0 = time.time()
SHARES = [0.1, 0.25, 1.0, 5.0]
MIN_FREE_GB = 5.0


def log(m: str) -> None:
    line = f"[{time.time() - T0:6.0f} s] {m}"
    print(line, flush=True)
    with (WORK / "e1_run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def disk() -> float:
    g = shutil.disk_usage(ROOT).free / 1e9
    assert g >= MIN_FREE_GB, f"free disk {g:.1f} GB under {MIN_FREE_GB} GB"
    return g


def run_period(tag, Pd, W, meta, boosters):
    T = Pd.T
    n = len(T)
    lab = B2.labels_of(W, T["tk"].to_numpy())
    kgx.add_pcs(W, list(T["pc"]), log=log)
    # fix types with the generic ones (the 50), to tell "recorded but generic" from "no label"
    t = W.table
    row_of = pd.Series(np.arange(len(t)), index=t["tk"].to_numpy())
    r = row_of.reindex(T["tk"].to_numpy()).to_numpy().astype(int)
    fix_all = np.array(["" if x is None else x for x in W.fix_all[r]], dtype=object)
    classes = list(W.target["fixtype"].classes)
    note_idx = [classes.index(c) for c in kgx.NOTE_ONLY]
    note_only = np.isin(fix_all, kgx.NOTE_ONLY)
    sat = pd.to_datetime(T["s"]).astype("datetime64[ns]")
    F = Pd.F
    pm = {s: Pd.predicted(s, "direct") for s in SHARES}
    onl = {s: Pd.on_list(s, T["rk"].to_numpy()) for s in SHARES}
    log(f"{tag}: base {int(Pd.sc.sum())} scorable; predicted " + " / ".join(str(int(pm[s].sum())) for s in SHARES))
    assert all((pm[a] <= pm[b]).all() for a, b in zip(SHARES[:-1], SHARES[1:]))
    matched = np.full(n, -1)
    for i in np.flatnonzero(pm[5.0]):
        for j in Pd.weeks[int(T["wi"].iat[i])].top3[int(T["row"].iat[i])]:
            if F[i, j]:
                matched[i] = j
                break
    assert (matched[pm[5.0]] >= 0).all()
    qe = pd.DataFrame({"pc": T["pc"].to_numpy()[pm[5.0]], "issue": matched[pm[5.0]], "day": sat[pm[5.0]]}).drop_duplicates().reset_index(drop=True)
    log(f"{tag}: {len(qe):,} distinct alert queries (5% list)")
    SE = kgx.score(W, qe, meta, boosters, log)
    mq = pd.DataFrame({"pc": T["pc"].to_numpy(), "issue": matched, "day": sat}).merge(qe.reset_index().rename(columns={"index": "q"}), on=["pc", "issue", "day"], how="left")["q"].to_numpy()
    ix = np.flatnonzero(pm[5.0])
    out = pd.DataFrame({"tk": T["tk"].to_numpy(), "pc": T["pc"].to_numpy(), "s": sat, "wi": T["wi"].to_numpy(), "d": T["d"].to_numpy(), "scor": Pd.sc, "hours": T["hours"].to_numpy(float),
                        "has_hours": Pd.has_hours, "n_issues": T["n_issues"].to_numpy(), "first": T["first"].to_numpy(), "rk": T["rk"].to_numpy(), "h3": T["h3"].to_numpy(), "hB3": T["hB3"].to_numpy(),
                        "fix_all": fix_all, "note_only": note_only, "true_fix": lab["fixtype"]["true"], "known_fix": lab["fixtype"]["known"], "true_team": lab["team"]["true"], "known_team": lab["team"]["known"],
                        "matched": matched})
    for j in range(8):
        out[f"t{j}"] = F[:, j]
    for s in SHARES:
        out[f"on_{s}"], out[f"pred_{s}"] = onl[s], pm[s]
    for m in ("B3", "LTRH"):
        for key, kind, skip in (("okfix_all", "fixtype", False), ("okfix_skip9", "fixtype", True), ("okteam", "team", False)):
            h = np.zeros(n, bool)
            sc_ = SE[kind][m][mq[ix].astype(int)].copy()
            if skip:
                sc_[:, note_idx] = -np.inf
            h[ix] = E2.hit_arrays(sc_, lab[kind]["true"][ix])["h3"]
            out[f"{key}_{m}"] = h
    # random list of the same size, fixed seed 0 (permutation of the scored PCs of each Saturday, then 3 random issues of 8 per PC)
    rng = np.random.RandomState(0)
    rpred = {s: np.zeros(n, bool) for s in SHARES}
    for wi, Wk in enumerate(Pd.weeks):
        perm = rng.permutation(Wk.n)
        pos = np.empty(Wk.n, int)
        pos[perm] = np.arange(Wk.n)
        tri = np.argsort(rng.rand(Wk.n, 8), axis=1)[:, :3]
        m_ = ((T["wi"] == wi) & T["scor"]).to_numpy()
        rr = T.loc[m_, "row"].to_numpy()
        hit3 = np.take_along_axis(F[m_], tri[rr], axis=1).any(1)
        for s in SHARES:
            nl = int(round(s / 100.0 * Wk.n))
            rpred[s][m_] = (pos[rr] < nl) & hit3
    for s in SHARES:
        out[f"randpred_{s}"] = rpred[s]
    out["rand3"] = T["rand3"].to_numpy()
    out.to_parquet(WORK / f"{tag}_tickets.parquet", index=False)
    # the 5% list of every Saturday: scored PCs, rank, top 3 issues (for the readings and the Model A parts)
    L = {}
    for wi, Wk in enumerate(Pd.weeks):
        nl5 = int(round(5.0 / 100.0 * Wk.n))
        on = np.flatnonzero(Wk.rank < nl5)
        o = on[np.argsort(Wk.rank[on])]
        L[f"keys_{wi}"], L[f"rank_{wi}"], L[f"top3_{wi}"] = Wk.keys[o].astype(str), Wk.rank[o], Wk.top3[o]
        L[f"n_{wi}"] = np.array([Wk.n])
        L[f"sat_{wi}"] = np.array([str(Wk.s.date())])
    np.savez_compressed(WORK / f"{tag}_lists5.npz", **L)
    # checks that need no label
    chk = {"base": int(Pd.sc.sum()), "predicted": {str(s): int(pm[s].sum()) for s in SHARES}}
    for m in ("B3", "LTRH"):
        chk[f"fix_known_all41_{m}_1pct"] = int((out["pred_1.0"] & out["known_fix"] & out[f"okfix_all_{m}"]).sum())
        chk[f"team_{m}_1pct"] = int((out["pred_1.0"] & out["known_team"] & out[f"okteam_{m}"]).sum())
    log(f"{tag}: written; checks {chk}")
    return chk


def main():
    log(f"start; free disk {disk():.1f} GB; OMP_NUM_THREADS={os.environ.get('OMP_NUM_THREADS')}")
    meta, boosters = B2.load_models()
    W = kgx.world(now_families=True, log=log)
    log("world built")
    checks = {}
    # ---- validation (stored family scores, as v2_validation)
    Pv = EV.Period("e2e_val", "validation_v2", S.VALIDATION, pd.Timestamp("2026-09-12"), log=log)
    assert int(Pv.sc.sum()) == 1346, int(Pv.sc.sum())
    checks["validation"] = run_period("val", Pv, W, meta, boosters)
    # ---- test: caps lifted exactly as final_v1.lift (without its log line); no family links on the day
    FS.LAST_READ_DAY = max(pd.Timestamp(x) for x in S.TEST) - pd.Timedelta(days=1)
    FS.LAST_READ_WEEK = 43
    B2.reset_now_families(W, False)
    disk()
    Pt = EV.Period("e2e_test", "test_v2", S.TEST, S.TEST[-1] + pd.Timedelta(days=8), log=log)
    prim = Pt.T["wi"].to_numpy() < 3
    log(f"test primary base {int((Pt.sc & prim).sum())} (expect 747)")
    checks["test"] = run_period("test", Pt, W, meta, boosters)
    import json
    (WORK / "e1_checks.json").write_text(json.dumps(checks, indent=1))
    log(f"done; free disk {disk():.1f} GB")


if __name__ == "__main__":
    main()
