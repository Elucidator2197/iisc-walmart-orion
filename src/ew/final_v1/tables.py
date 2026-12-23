"""Block 1 tables (items 1, 3, 5, 6) for one Period: CSVs in reports/final_v1/<name>/ and figure data in reports/figures_data/final_v1/<name>/."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from ew.dashboard import settings as DSET
from ew.final_v1 import evaluate as EV
from ew.final_v1 import settings as S

K, SHARES, GRID, SHORT = EV.K, EV.SHARES, EV.GRID, EV.SHORT


def out_dirs(name):
    a = S.report_dir() / name
    b = DSET.REP / "figures_data" / "final_v1" / name
    a.mkdir(parents=True, exist_ok=True)
    b.mkdir(parents=True, exist_ok=True)
    return a, b


def naming(Pd: EV.Period, A):
    T, sc, hrs = Pd.T, Pd.sc, Pd.hrs
    base = sc
    rows = []
    for method, h3, h1 in (("direct", T["h3"].to_numpy(), T["h1"].to_numpy()), ("best simple rule: the PC's last 3 issues", T["hB3"].to_numpy(), T["hB1"].to_numpy())):
        for scope, m in (("all", base), ("outside Slow", base & (T["first"].to_numpy() != 0))):
            t3, t1 = m & h3, m & h1
            r = {"method": method, "scope": scope, "tickets": int(m.sum()), "hours": float(hrs[m].sum()), "tickets_without_resolved_time": int((m & ~Pd.has_hours).sum())}
            for tag, v in (("top3", t3), ("first", t1)):
                x, lo, hi = Pd.fmt(v)
                hx, hlo, hhi = Pd.fmt(v, True)
                r.update({f"{tag}_tickets": x, f"{tag}_lo": lo, f"{tag}_hi": hi, f"{tag}_pct": 100 * x / max(m.sum(), 1), f"{tag}_hours": hx, f"{tag}_hours_lo": hlo, f"{tag}_hours_hi": hhi})
            rows.append(r)
    pd.DataFrame(rows).to_csv(A / "naming.csv", index=False)
    d = Pd.fmt((T["h3"].to_numpy() & base).astype(float))
    per = []
    first = T["first"].to_numpy()
    for i in range(K):
        m = base & (first == i)
        r = {"issue": ISS(i), "tickets": int(m.sum()), "hours": float(hrs[m].sum())}
        for method, h3, h1 in (("direct", T["h3"].to_numpy(), T["h1"].to_numpy()), ("rule", T["hB3"].to_numpy(), T["hB1"].to_numpy())):
            r.update({f"{method}_top3": int((m & h3).sum()), f"{method}_top3_hours": float(hrs[m & h3].sum()), f"{method}_first": int((m & h1).sum()), f"{method}_first_hours": float(hrs[m & h1].sum())})
        per.append(r)
    pd.DataFrame(per).to_csv(A / "naming_per_issue.csv", index=False)


def ISS(i):
    return DSET.ISSUES[i]


def lists(Pd: EV.Period, A):
    T, sc, hrs = Pd.T, Pd.sc, Pd.hrs
    nbase = int(sc.sum())
    hb = float(hrs[sc].sum())
    mean_n = float(Pd.NSC.mean())
    wi = T["wi"].to_numpy()
    rows = []
    for share in SHARES:
        alerts_total = int(Pd.nl(share).sum())
        for method, which, rk in (("frozen list (direct model)", "direct", "rk"), ("rule list: most tickets of the 8 issues in the last 90 days, own naming", "rule_a", "rk_a"),
                                  ("rule list: lowest free disk share, own naming", "rule_b", "rk_b")):
            on = Pd.on_list(share, T[rk].to_numpy())
            pr = Pd.predicted(share, which)
            x, lo, hi = Pd.fmt(pr)
            hx, hlo, hhi = Pd.fmt(pr, True)
            days = T["d"].to_numpy()[pr]
            # alerts followed by a predicted ticket / by any ticket of the 8 issues (PC-Saturday rows)
            def n_alert_rows(mask):
                return len({(w, r) for w, r in zip(wi[mask], T["row"].to_numpy()[mask])})
            r = {"list_pct": share, "method": method, "alerts_per_week": share / 100 * mean_n, "alerts_total": alerts_total, "tickets_on_list": int(on.sum()), "tickets_predicted": x, "lo": lo, "hi": hi,
                 "pct_of_base_tickets": 100 * x / nbase, "hours_predicted": hx, "hours_lo": hlo, "hours_hi": hhi, "pct_of_base_hours": 100 * hx / hb,
                 "median_days_of_warning": float(np.median(days)) if len(days) else np.nan, "tickets_predicted_without_resolved_time": int((pr & ~Pd.has_hours).sum()),
                 "precision_alerts_with_predicted_ticket": n_alert_rows(pr) / alerts_total, "precision_alerts_with_any_ticket": n_alert_rows(on) / alerts_total}
            if which != "direct":
                d = pd_diff(Pd, Pd.predicted(share, "direct"), pr)
                r.update(d)
            rows.append(r)
        # random list: random PCs naming 3 random issues (expected value)
        ex = share / 100 * float((T["rand3"].to_numpy() * sc).sum())
        rows.append({"list_pct": share, "method": "random list (expected value)", "alerts_per_week": share / 100 * mean_n, "alerts_total": alerts_total, "tickets_on_list": share / 100 * nbase, "tickets_predicted": ex,
                     "pct_of_base_tickets": 100 * ex / nbase, "hours_predicted": share / 100 * float((T["rand3"].to_numpy() * sc * hrs).sum()), "precision_alerts_with_predicted_ticket": ex / alerts_total})
    L = pd.DataFrame(rows)
    L.to_csv(A / "lists.csv", index=False)
    # per issue (each ticket once, under its first issue) for the frozen list
    first = T["first"].to_numpy()
    per = []
    for share in SHARES:
        pr = Pd.predicted(share, "direct")
        for i in range(K):
            m = sc & (first == i)
            per.append({"list_pct": share, "issue": ISS(i), "base_tickets": int(m.sum()), "base_hours": float(hrs[m].sum()), "predicted": int((m & pr).sum()), "predicted_hours": float(hrs[m & pr].sum()),
                        "pct_predicted": 100 * (m & pr).sum() / max(m.sum(), 1)})
    pd.DataFrame(per).to_csv(A / "lists_per_issue.csv", index=False)
    # without the tower model's PCs, without repeat tickets (tickets removed from the base and from the predicted; the list is not refilled)
    ex_rows = []
    for share in (1.0, 5.0):
        pr = Pd.predicted(share, "direct")
        for scope, keep in (("all scorable tickets", np.ones(len(T), bool)), ("without the tower model's PCs", ~Pd.tower), ("without repeat tickets (same-issue ticket opened in the 14 days before the Saturday)", ~Pd.rep),
                            ("without both", ~Pd.tower & ~Pd.rep)):
            b, p = sc & keep, pr & keep
            lo, hi = Pd.bt.ci(p.astype(float))
            ex_rows.append({"list_pct": share, "scope": scope, "base_tickets": int(b.sum()), "tickets_predicted": int(p.sum()), "lo": lo, "hi": hi, "pct_of_base": 100 * p.sum() / b.sum(), "hours_predicted": float(hrs[p].sum()),
                            "removed_from_base": int((sc & ~keep).sum())})
    pd.DataFrame(ex_rows).to_csv(A / "lists_without_tower_repeats.csv", index=False)
    return L


def pd_diff(Pd, a, b):
    d = a.astype(float) - b.astype(float)
    lo, hi = Pd.bt.ci(d)
    return {"direct_minus_this": float(d.sum()), "diff_lo": lo, "diff_hi": hi}


def roc_ap(Pd: EV.Period, A):
    T = Pd.T
    wi, row, F = T["wi"].to_numpy(), T["row"].to_numpy(), Pd.F
    res = []
    Y = [np.zeros((W.n, K), bool) for W in Pd.weeks]
    for j in np.flatnonzero(Pd.sc):
        Y[wi[j]][row[j], F[j]] = True
    for i in range(K):
        c = np.concatenate([W.C[~W.O[:, i], i] for W in Pd.weeks])
        y = np.concatenate([Y[w][~W.O[:, i], i] for w, W in enumerate(Pd.weeks)])
        res.append({"issue": ISS(i), "rows": len(y), "with_ticket": int(y.sum()), "roc_auc": roc_auc_score(y, c) if 0 < y.sum() < len(y) else np.nan, "average_precision": average_precision_score(y, c) if y.sum() else np.nan,
                    "base_rate": float(y.mean())})
    pd.DataFrame(res).to_csv(A / "roc_ap.csv", index=False)
    return Y


def figures(Pd: EV.Period, Y, B):
    T, sc, hrs = Pd.T, Pd.sc, Pd.hrs
    n_mean = float(Pd.NSC.mean())
    # gain curve: direct, the two simple-rule lists with their own naming, random
    hb, nb = float(hrs[sc].sum()), int(sc.sum())
    rows = []
    for method, which, rk, h in (("direct", "direct", "rk", "h3"), ("rule: most tickets in the last 90 days", "rule_a", "rk_a", "hB3"), ("rule: lowest free disk share", "rule_b", "rk_b", "hD3")):
        okm = sc & T[h].to_numpy() & (T[rk].to_numpy() >= 0)
        for g in GRID:
            thr = Pd.nl(g)[T["wi"].to_numpy()]
            p = okm & (T[rk].to_numpy() < thr)
            rows.append({"method": method, "pct_pcs_alerted": g, "pcs_alerted": int(Pd.nl(g).sum()), "tickets_predicted": int(p.sum()), "pct_tickets_predicted": 100 * p.sum() / nb, "hours_predicted": float(hrs[p].sum()),
                         "pct_hours_predicted": 100 * hrs[p].sum() / hb})
    for g in GRID:
        ex = g / 100 * float((T["rand3"].to_numpy() * sc).sum())
        rows.append({"method": "random", "pct_pcs_alerted": g, "pcs_alerted": int(Pd.nl(g).sum()), "tickets_predicted": ex, "pct_tickets_predicted": 100 * ex / nb, "hours_predicted": g / 100 * float((T["rand3"].to_numpy() * sc * hrs).sum()),
                     "pct_hours_predicted": g})
    pd.DataFrame(rows).to_csv(B / "gain_curve.csv", index=False)
    rows = []
    for share in (1.0, 5.0):
        pr = Pd.predicted(share, "direct")
        for d in range(1, 8):
            m = pr & (T["d"].to_numpy() == d)
            rows.append({"method": "direct", "pct_pcs_alerted": share, "days_of_warning": d, "tickets_predicted": int(m.sum()), "hours_predicted": float(hrs[m].sum())})
    pd.DataFrame(rows).to_csv(B / "warning_days.csv", index=False)
    # calibration: 10 equal-count bins by calibrated chance, per issue and pooled (rows where the issue is not open)
    rows, pool_c, pool_y, pool_i = [], [], [], []
    for i in range(K):
        c = np.concatenate([W.C[~W.O[:, i], i] for W in Pd.weeks])
        y = np.concatenate([Y[w][~W.O[:, i], i] for w, W in enumerate(Pd.weeks)])
        pool_c.append(c); pool_y.append(y); pool_i.append(np.full(len(c), i))
        rows += _bins(ISS(i), c, y)
    rows += _bins("all issues pooled", np.concatenate(pool_c), np.concatenate(pool_y))
    pd.DataFrame(rows).to_csv(B / "calibration.csv", index=False)
    # missed tickets: all -> scorable -> on the list -> right issue in top 3 -> first choice
    rows = []
    allm = np.ones(len(T), bool)
    for share in (1.0, 5.0):
        on = Pd.on_list(share, T["rk"].to_numpy())
        for stage, m in (("1 all tickets of the 8 issues (day 1-7 after the Saturday)", allm), ("2 scorable: the PC was scored that Saturday (the base)", sc), ("3 the PC is on the list", on),
                         ("4 predicted: on the list and the issue is in the PC's top 3", on & T["h3"].to_numpy()), ("5 of those, the issue is the first choice", on & T["h1"].to_numpy())):
            rows.append({"method": "direct", "pct_pcs_alerted": share, "stage": stage, "tickets": int(m.sum()), "pct_of_all_tickets": 100 * m.sum() / len(T), "hours": float(hrs[m].sum()), "pct_of_all_hours": 100 * hrs[m].sum() / hrs.sum(),
                         "tickets_without_resolved_time": int((m & ~Pd.has_hours).sum())})
    pd.DataFrame(rows).to_csv(B / "missed_tickets.csv", index=False)


def _bins(label, c, y):
    o = np.lexsort((np.arange(len(c)), c))                      # ascending chance; equal-count bins
    parts = np.array_split(o, 10)
    out = []
    for b, ix in enumerate(parts, 1):
        out.append({"scope": label, "bin": b, "rows": len(ix), "mean_chance": float(c[ix].mean()), "min_chance": float(c[ix].min()), "max_chance": float(c[ix].max()), "rows_with_ticket": int(y[ix].sum()), "observed_rate": float(y[ix].mean())})
    return out


def run(Pd: EV.Period, log=S.log):
    A, B = out_dirs(Pd.name)
    naming(Pd, A)
    L = lists(Pd, A)
    Y = roc_ap(Pd, A)
    figures(Pd, Y, B)
    log(f"{Pd.name}: tables written to {A} and {B}")
    return L
