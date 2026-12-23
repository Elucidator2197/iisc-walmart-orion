"""B8 - Operational outcomes: time to a useful signal, and triage steps saved by duplicate grouping.

Time to useful signal: the frozen 13 Sep model (clean test, it never saw these weeks) scores the whole monitored fleet
every day from 14 Sep to the last telemetry day, as the product does: devices with a ticket in the previous 14 days
are "known problems" and are not ranked; High = top 10 per day, Elevated = top 50 per day. For each new device-health
ticket (no ticket of any kind on that device in the 14 days before), the first alert in the LOOKBACK_DAYS days before
the ticket gives the lead time (days from first alert to ticket). Tickets are kept only if the whole look-back lies
inside the scoring period, so no lead time is cut short. Baselines on the same days and budgets: the frozen-time
hardware-model ticket rate (fair baseline for the frozen model) and a random daily ranking.
Triage steps saved: from B5 (`grouping_duplicates.csv`), tickets that join an existing open duplicate group.
Run: python3 -m orion_ew.evaluation.outcomes
"""

import joblib
import numpy as np
import pandas as pd

from orion_ew.evaluation import baselines as BL
from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.evaluation.frozen_eval import FROZEN
from orion_ew.evaluation.frozen_eval import frozen_x
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.outcomes")["RESULTS"]
START, TICKETS_END = pd.Timestamp("2026-09-14"), pd.Timestamp("2026-10-10")
BUDGETS = _cfg("evaluation", "outcomes")["BUDGETS"]
LOOKBACKS = _cfg("evaluation", "outcomes")["LOOKBACKS"]
N_BOOT = _cfg("evaluation", "outcomes")["N_BOOT"]
DAILY = _paths("evaluation.outcomes")["DAILY"]   # v4: profile as of each day (V2); frozen model on its own window
DAILY_FRESH = _paths("evaluation.outcomes")["DAILY_FRESH"]   # Tier 3: the fresh controls, same scoring


def fleet_scores(store, log, devices=None, cache=DAILY, history=None, seed=C.RANDOM_STATE):
    if cache.exists():
        return pd.read_parquet(cache)
    devices = pd.read_parquet(C.DEVICES) if devices is None else devices
    hosts = sorted(set(store.index) - (F.virtual_hosts() if C.EXCLUDE_VIRTUAL else set()))
    frozen = joblib.load(FROZEN / "model.joblib")["models"]["hw"]
    days = pd.date_range(START, F.from_day(store.last_day), freq="D")
    out = []
    for d in days:
        x, ok = frozen_x(store, hosts, [F.to_day(d)] * len(hosts), devices, history)
        s = frozen.predict_proba(x[ok])[:, 1]
        out.append(pd.DataFrame({"host": np.array(hosts)[ok], "d": d, "frozen": s}))
        log(f"    {d:%d %b}: {int(ok.sum()):,} devices scored")
    df = pd.concat(out, ignore_index=True)
    # fair static baseline: hardware-model ticket rate from the frozen model's own training set
    old = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "training_set.parquet")
    old = old[(old["source"] != "feedback") & ((old["label_hw"] == 1) | (old["label_any"] == 0))]
    om = pd.read_parquet(C.ARTIFACTS / "pre_s0" / "devices.parquet").drop_duplicates("host").set_index("host")["model"]
    y = old["label_hw"].to_numpy()
    g = pd.DataFrame({"m": old["host"].map(om).fillna("unknown").astype(str), "y": y}).groupby("m")["y"] \
        .agg(["sum", "count"])
    rate = (g["sum"] + BL.SMOOTH * y.mean()) / (g["count"] + BL.SMOOTH)
    cur = devices.drop_duplicates("host").set_index("host")["model"]
    df["hw_rate"] = df["host"].map(cur).fillna("unknown").astype(str).map(rate).fillna(y.mean()).to_numpy(float)
    df["random"] = np.random.default_rng(seed).random(len(df))
    df.to_parquet(cache, index=False)
    return df


def tickets(store):
    inc = pd.read_parquet(C.INCIDENTS, columns=["host", "opened_at", "is_hardware"])
    inc = inc[inc["host"].fillna("").isin(store.index)]
    inc["day"] = inc["opened_at"].dt.normalize()
    return inc


def alerts(df, inc, score, k):
    """Daily top-k devices by score, known problems (V6 shared rule: any ticket in the RECENT_TICKET_DAYS up to and
    including the day) excluded."""
    out = []
    for d, g in df.groupby("d"):
        recent = F.recent_ticket_hosts(inc, d)
        g = g[~g["host"].isin(recent)]
        top = g.iloc[EV._desc_order(g[score].to_numpy())[:k]]
        out.append(top[["host", "d"]])
    return pd.concat(out, ignore_index=True)


def new_tickets(inc, lookback, last_day):
    lo = START + pd.Timedelta(days=lookback)
    hw = inc[inc["is_hardware"].astype(bool) & (inc["day"] >= lo) & (inc["day"] <= min(TICKETS_END, last_day +
                                                                                       pd.Timedelta(days=1)))]
    first = hw.sort_values("opened_at").groupby("host").first().reset_index()
    t = inc[["host", "opened_at"]].merge(first[["host", "opened_at"]].rename(columns={"opened_at": "ref"}), on="host")
    recent = set(t.loc[(t["opened_at"] < t["ref"]) &
                       (t["opened_at"] >= t["ref"] - pd.Timedelta(days=C.RECENT_TICKET_DAYS)), "host"])
    return first[~first["host"].isin(recent)][["host", "day"]].reset_index(drop=True)


def lead_times(al, tk, lookback):
    m = tk.merge(al, on="host", how="left")
    m = m[(m["d"] < m["day"]) & (m["d"] >= m["day"] - pd.Timedelta(days=lookback))]
    first = m.groupby(["host", "day"])["d"].min().rename("first_alert").reset_index()
    tk = tk.merge(first, on=["host", "day"], how="left")
    tk["lead"] = (tk["day"] - tk["first_alert"]).dt.days
    return tk


def summarise(tk, n_boot, rng):
    n, hit = len(tk), tk["lead"].notna()
    k = int(hit.sum())
    lo, hi = EV.wilson_ci(k, n)
    lead = tk.loc[hit, "lead"].to_numpy(float)
    k3 = int((lead >= C.GAP).sum())
    lo3, hi3 = EV.wilson_ci(k3, n)
    if k:
        med = [np.median(lead[rng.integers(0, k, k)]) for _ in range(n_boot)]
        q1, q3 = np.percentile(lead, [25, 75])
        mlo, mhi = np.percentile(med, [2.5, 97.5])
        lead_s = f"{np.median(lead):.0f} ({mlo:.0f}-{mhi:.0f})"
        iqr = f"{q1:.0f}-{q3:.0f}"
    else:
        lead_s, iqr = "-", "-"
    return {"tickets": n, "alerted before the ticket": f"{k / n:.3f} ({lo:.3f}-{hi:.3f})" if n else "-",
            f"alerted >= {C.GAP} days before": f"{k3 / n:.3f} ({lo3:.3f}-{hi3:.3f})" if n else "-",
            "median lead, days (95% CI)": lead_s, "lead IQR, days": iqr}


def cusum_lead(inc, n_boot, rng, lookback=14):
    """Change-point lead time (SHOULD item): B1's per-device CUSUM detector on W38-W41 device-days (S0 log devices).
    For each new device-health ticket, the first day in the look-back with a CUSUM alarm (>= k metrics changed);
    the same for devices with no ticket at a random pseudo-ticket day (baseline)."""
    p = C.EVAL / "b1_metric_anomaly_devicedays.parquet"
    if not p.exists():
        return None
    dd = pd.read_parquet(p, columns=["host", "d", "cusum", "period"])
    dd = dd[dd["period"] == "W38-W41"]
    lo, hi = dd["d"].min() + pd.Timedelta(days=lookback), dd["d"].max() + pd.Timedelta(days=1)
    hosts = set(dd["host"])
    tk = new_tickets(inc[inc["host"].isin(hosts)], lookback, hi - pd.Timedelta(days=1))
    tk = tk[(tk["day"] >= lo) & (tk["day"] <= hi)]
    ever = set(inc["host"])
    clean = np.array(sorted(hosts - ever))
    days = pd.date_range(lo, hi, freq="D")
    ctrl = pd.DataFrame({"host": clean, "day": rng.choice(days, len(clean))})
    rows = []
    for k in (1, 3):
        al = dd.loc[dd["cusum"] >= k, ["host", "d"]]
        out = {}
        for name, t in (("new device-health tickets", tk), ("devices with no ticket (random day)", ctrl)):
            r = lead_times(al, t[["host", "day"]].copy(), lookback)
            out[name] = r
            s = summarise(r, n_boot, rng)
            rows.append({"CUSUM alarm": f">= {k} metric(s) changed", "group": name, **s})
        a, b = out["new device-health tickets"]["lead"].notna(), out["devices with no ticket (random day)"]["lead"].notna()
        rr = (a.mean() / b.mean()) if b.mean() else np.nan
        rows[-2]["ratio vs no-ticket devices"] = f"{rr:.2f}"
    return pd.DataFrame(rows)


def triage_saved():
    p = RESULTS / "grouping_duplicates.csv"
    if not p.exists():
        return None
    t = pd.read_csv(p)
    t = t[t["chosen"]]
    return pd.DataFrame({"week": t["week"], "role": t["role"], "tickets": t["tickets"],
                         "in a group of 2+": t["share grouped"].map("{:.1%}".format),
                         "merged triage steps": t["merged triage steps"],
                         "per day": (t["merged triage steps"] / 7).round(0).astype(int),
                         "root-cause purity (95% CI)": [f"{a:.3f} ({b:.3f}-{c:.3f})" for a, b, c in
                                                        zip(t["purity"], t["purity_lo"], t["purity_hi"])]})


NAMES = _cfg("evaluation", "outcomes")["NAMES"]


def outcome_table(df, inc, lookbacks, n_boot, rng, log, only_scored=False):
    last = df["d"].max()
    rows = []
    for lb in lookbacks:
        tk = new_tickets(inc, lb, last)
        if only_scored:   # device-disjoint check: tickets of devices in that population only
            tk = tk[tk["host"].isin(set(df["host"]))]
        for bname, k in BUDGETS.items():
            for sc, nm in NAMES.items():
                al = alerts(df, inc, sc, k)
                r = summarise(lead_times(al, tk, lb), n_boot, rng)
                hw = inc[inc["is_hardware"].astype(bool)][["host", "day"]]
                a2 = al.merge(hw, on="host")
                good = a2[(a2["day"] > a2["d"]) & (a2["day"] <= a2["d"] + pd.Timedelta(days=lb))][["host", "d"]] \
                    .drop_duplicates()
                plo, phi = EV.wilson_ci(len(good), len(al))
                rows.append({"look-back": f"{lb} days", "tickets from": f"{START + pd.Timedelta(days=lb):%d %b}",
                             "budget": bname, "score": nm, **r,
                             "distinct devices alerted": int(al["host"].nunique()),
                             f"alerts followed by a device-health ticket within {lb} days":
                                 f"{len(good) / len(al):.3f} ({plo:.3f}-{phi:.3f})"})
                log(f"    lb {lb} {bname} {nm}: {r['alerted before the ticket']}, median lead "
                    f"{r['median lead, days (95% CI)']}")
    return pd.DataFrame(rows)


def disjoint_scores(df, log):
    """Tier 3 (D2): ticket devices neither model trained on + the fresh controls (replacing the pulled controls)."""
    from orion_ew.evaluation.frozen_eval import fresh_store
    from orion_ew.evaluation.frozen_eval import trained_hosts
    st, fdev, _ = fresh_store()
    if st is None:
        return None
    fr = fleet_scores(st, log, fdev, DAILY_FRESH, C.FRESH_PROFILE_HISTORY, C.RANDOM_STATE + 1)
    tick = set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna())
    keep = df["host"].isin(tick) & ~df["host"].isin(trained_hosts())
    return pd.concat([df[keep], fr], ignore_index=True)


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[B8] operational outcomes")
    store = F.TelemetryStore()
    df = fleet_scores(store, log)
    inc = tickets(store)
    last = df["d"].max()
    rng = np.random.default_rng(C.RANDOM_STATE)
    names = NAMES
    tab = outcome_table(df, inc, LOOKBACKS, n_boot, rng, log)
    dis = disjoint_scores(df, log)
    tab_dis = None if dis is None else outcome_table(dis, inc, LOOKBACKS[:1], n_boot, rng, log, only_scored=True)
    if tab_dis is not None:
        tab_dis.to_csv(RESULTS / "outcomes_lead_time_disjoint.csv", index=False)
    tab.to_csv(RESULTS / "outcomes_lead_time.csv", index=False)
    sv = triage_saved()
    cl = cusum_lead(inc, n_boot, rng)
    if cl is not None:
        cl.to_csv(RESULTS / "outcomes_cusum_lead.csv", index=False)
    L = ["# B8 - Operational outcomes", "",
         f"*Frozen 13 Sep model (it never saw these weeks) scoring the whole monitored fleet every day "
         f"{START:%d %b} - {last:%d %b} ({df['d'].nunique()} days, about {df.groupby('d').size().mean():,.0f} devices "
         f"a day, VMs excluded). Known problems (any ticket in the previous {C.RECENT_TICKET_DAYS} days) are not "
         "ranked. Tickets: the first device-health ticket of a device with no ticket in the 14 days before; kept only "
         "if the whole look-back lies in the scoring period. Lead time = days from the first alert in the look-back to "
         "the ticket. CIs: Wilson (shares), bootstrap (median).*", "",
         "## Time to a useful signal", "", EV._md(tab, index=False), "",
         *([] if tab_dis is None else [
             "## Device-disjoint check (v4 Tier 3, D2)", "",
             f"Same scoring and budgets on a population no model trained on: ticket devices outside both training "
             f"sets plus the fresh controls (never pulled before, no SNOW ticket) instead of the pulled controls; "
             f"about {dis.groupby('d').size().mean():,.0f} devices a day ({dis['host'].nunique():,} distinct).", "",
             EV._md(tab_dis, index=False), ""]),
         f"'Alerted >= {C.GAP} days before' counts only alerts that leave time to act (the model is trained to see "
         f"{C.GAP}+ days ahead). Backtests (`backtest_summary.csv`) give ranking quality on 30 Aug and 6 Sep, not "
         "lead times.", ""]
    if sv is not None:
        L += ["## Triage steps saved by duplicate grouping (B5)", "",
              "A ticket that joins an existing group of open near-duplicates (same text, team and CI class, "
              "within 3 days) does not need its own first triage. These counts are an **upper bound** until the "
              "hand check of group precision (`outputs/labelling/group_check_50.csv`).", "", EV._md(sv, index=False), ""]
    if cl is not None:
        L += ["## Change-point lead time (B1 CUSUM detector, W38-W41, S0 log devices)", "",
              "Per device and day, B1's CUSUM detector counts the metrics whose daily values drifted away from the "
              f"device's own first 7 days in the {C.WINDOW_DAYS}-day window. Lead time = days from the first alarm in the 14 days "
              "before a new device-health ticket to the ticket. Baseline: devices with no ticket at all, at a random "
              "day in the same period. Unsupervised and not tuned.", "", EV._md(cl.fillna(""), index=False), "",
              "If ticket devices alarm about as often as devices with no ticket (ratio near 1), a change point is "
              "not an early warning by itself.", ""]
    f = tab[(tab["look-back"] == f"{LOOKBACKS[0]} days")].set_index(["budget", "score"])
    L += ["## Reading", "",
          *[f"- {b}: frozen model alerts {f.at[(b, names['frozen']), 'alerted before the ticket']} of new "
            f"device-health tickets beforehand (median lead {f.at[(b, names['frozen']), 'median lead, days (95% CI)']}"
            f" days) vs {f.at[(b, names['hw_rate']), 'alerted before the ticket']} for the hardware-model baseline "
            f"and {f.at[(b, names['random']), 'alerted before the ticket']} for random." for b in BUDGETS],
          "- The model's ranking is sticky: the same high-risk devices stay on top day after day (see 'distinct "
          "devices alerted'), so a daily top-k reaches few different devices, while a random ranking spreads its "
          "alerts over many. Per alert the model is more precise (last column); per ticket the coverage is small for "
          "every method. With about 20,000 devices and 10-50 alerts a day, early warning covers a small share of "
          "device-health tickets; its value is the precision of the few alerts, not coverage.", ""]
    (RESULTS / "outcomes.md").write_text("\n".join(L), encoding="utf-8")
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/outcomes.md (+ outcomes_lead_time.csv)")


if __name__ == "__main__":
    run()
