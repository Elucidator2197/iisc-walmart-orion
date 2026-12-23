"""24-E part 2: the end-to-end chain (a-i) as counts, from the per-ticket flags written by e1_score_chain.py. Read-only on those files; writes csv tables to reports/e2e_24e/.

  validation          = weeks 11-15 (8 Aug - 5 Sep), base 1,346 tickets
  test_w16_18         = 12, 19, 26 Sep, base 747 (primary test)
  test_w17_18         = 19 + 26 Sep
  check_w19, check_w20 = 3 Oct, 10 Oct (hygiene and battery tables end 27 Sep: stale-data weeks, not part of the test)

Per list (0.1 / 0.25 / 1 / 5 %): alerts, tickets on the list, predicted, label coverage of the predicted, right fix, right team, both (ranker = saved LTRH on the history-only graph; B3 = the PC's own last label),
random list of the same size (seed 0). Hours = resolved minus opened, uncapped; a ticket without a resolved time counts with no hours.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / "reports" / "e2e_24e" / "_work"
OUT = ROOT / "reports" / "e2e_24e"
SHARES = [0.1, 0.25, 1.0, 5.0]


def load(tag):
    X = pd.read_parquet(WORK / f"{tag}_tickets.parquet")
    L = np.load(WORK / f"{tag}_lists5.npz")
    n = np.array([int(L[f"n_{i}"][0]) for i in range(len([k for k in L.files if k.startswith("n_")]))])
    sat = [str(L[f"sat_{i}"][0]) for i in range(len(n))]
    return X, n, sat


def hrs(X, m):
    return float(np.nan_to_num(X["hours"].to_numpy(float))[m].sum())


def chain(X: pd.DataFrame, n_w: np.ndarray, wis, name: str) -> pd.DataFrame:
    X = X[X["wi"].isin(wis)]
    sc = X["scor"].to_numpy()
    rows = []

    def add(share, method, measure, count, denom, hours=np.nan, denom_what=""):
        rows.append(dict(period=name, list_pct=share, method=method, measure=measure, count=count, of=denom, denominator=denom_what, hours=hours))
    nsat = len(wis)
    N, H = int(sc.sum()), hrs(X, sc)
    for s in SHARES:
        nl = np.array([int(round(s / 100.0 * n_w[w])) for w in wis])
        add(s, "-", "a1 PCs alerted a week (mean of the Saturdays)", round(float(nl.mean()), 1), int(round(float(n_w[list(wis)].mean()))), denom_what="mean scored PCs a week")
        add(s, "-", "a2 alerted PC-Saturdays", int(nl.sum()), int(n_w[list(wis)].sum()), denom_what="scored PC-Saturdays")
        on = X[f"on_{s}"].to_numpy() & sc
        pr = X[f"pred_{s}"].to_numpy() & sc
        add(s, "-", "b tickets whose PC was on the list (any issue)", int(on.sum()), N, hrs(X, on), "scorable tickets (hours of base in 'hours_base')")
        add(s, "-", "c predicted tickets (PC on list, ticket issue in top 3)", int(pr.sum()), N, hrs(X, pr), "scorable tickets")
        P = int(pr.sum())
        fa = X["fix_all"].to_numpy() != ""
        real = X["known_fix"].to_numpy() & ~X["note_only"].to_numpy()
        note = X["note_only"].to_numpy()
        gen = fa & ~X["known_fix"].to_numpy()
        add(s, "-", "d1 predicted with any recorded fix type (50 types)", int((pr & fa).sum()), P, hrs(X, pr & fa), "predicted")
        add(s, "-", "d2 predicted with a real fix type (32 types)", int((pr & real).sum()), P, hrs(X, pr & real), "predicted")
        add(s, "-", "d2b predicted with a note-only type (9 types)", int((pr & note).sum()), P, hrs(X, pr & note), "predicted")
        add(s, "-", "d2c predicted with a generic type, dropped from the 41 (9 types)", int((pr & gen).sum()), P, hrs(X, pr & gen), "predicted")
        add(s, "-", "d3 predicted with no fix label", int((pr & ~fa).sum()), P, hrs(X, pr & ~fa), "predicted")
        add(s, "-", "d4 predicted with a known team", int((pr & X['known_team'].to_numpy()).sum()), P, hrs(X, pr & X["known_team"].to_numpy()), "predicted")
        rp = int((pr & real).sum())
        kt = pr & X["known_team"].to_numpy()
        for m, mn in (("LTRH", "ranker"), ("B3", "B3")):
            fx = X[f"okfix_all_{m}"].to_numpy() & pr
            fx9 = X[f"okfix_skip9_{m}"].to_numpy() & pr
            tm = X[f"okteam_{m}"].to_numpy() & pr
            add(s, mn, "e1 right fix in top 3 (41 types in the choices)", int(fx.sum()), P, hrs(X, fx), "predicted")
            add(s, mn, "e2 right fix among predicted with a real fix type (41 in the choices)", int((fx & real).sum()), rp, hrs(X, fx & real), "predicted with a real fix type")
            add(s, mn, "e3 right fix among predicted with a real fix type (9 note-only skipped)", int((fx9 & real).sum()), rp, hrs(X, fx9 & real), "predicted with a real fix type")
            add(s, mn, "f1 right team in top 3", int(tm.sum()), P, hrs(X, tm), "predicted")
            add(s, mn, "f2 right team among predicted with a known team", int(tm.sum()), int(kt.sum()), hrs(X, tm), "predicted with a known team")
            add(s, mn, "g1 right fix AND right team (41 in the choices)", int((fx & tm).sum()), P, hrs(X, fx & tm), "predicted")
            add(s, mn, "g2 right fix AND right team, real fix type (41 in the choices)", int((fx & tm & real).sum()), rp, hrs(X, fx & tm & real), "predicted with a real fix type")
            add(s, mn, "g3 right fix AND right team, real fix type (9 note-only skipped)", int((fx9 & tm & real).sum()), rp, hrs(X, fx9 & tm & real), "predicted with a real fix type")
        rr = X[f"randpred_{s}"].to_numpy() & sc
        add(s, "random", "i random list of the same size, predicted tickets (seed 0 draw)", int(rr.sum()), N, hrs(X, rr), "scorable tickets")
        add(s, "random", "i random list, expected predicted tickets (exact)", round(float((s / 100.0 * X["rand3"].to_numpy()[sc]).sum()), 2), N, round(float((s / 100.0 * X["rand3"].to_numpy()[sc] * np.nan_to_num(X["hours"].to_numpy(float))[sc]).sum()), 1), "scorable tickets")
    add(np.nan, "-", "base: scorable tickets", N, N, H, "scorable tickets")
    add(np.nan, "-", "base: scorable tickets with no resolved time", int((sc & ~X["has_hours"].to_numpy()).sum()), N, np.nan, "scorable tickets")
    return pd.DataFrame(rows)


def main():
    Xv, nv, satv = load("val")
    Xt, nt, satt = load("test")
    print("validation Saturdays", satv, nv.tolist()); print("test Saturdays", satt, nt.tolist())
    sets = [("validation (weeks 11-15)", Xv, nv, [0, 1, 2, 3, 4], "validation"),
            ("test weeks 16-18 (12, 19, 26 Sep)", Xt, nt, [0, 1, 2], "test_w16_18"),
            ("test weeks 17-18 (19, 26 Sep)", Xt, nt, [1, 2], "test_w17_18"),
            ("check week 19 (3 Oct)", Xt, nt, [3], "check_w19"),
            ("check week 20 (10 Oct)", Xt, nt, [4], "check_w20")]
    for nm, X, n_w, wis, fn in sets:
        C = chain(X, n_w, wis, nm)
        C.to_csv(OUT / f"chain_{fn}.csv", index=False)
        print(nm, "base", int(C[C.measure == "base: scorable tickets"]["count"].iloc[0]), "predicted", C[C.measure.str.startswith("c predicted")]["count"].tolist())


if __name__ == "__main__":
    main()
