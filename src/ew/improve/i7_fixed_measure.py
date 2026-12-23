"""I7 problems-fixed measure (switch I7; a report, no model change). For the lists of a run (the automatic tier and the per-issue lists), count the PCs that have a CONFIRMED CURRENT PROBLEM in the 7 days S..S+6 after the
alert Saturday, whether or not a ticket followed. Problems (read from the readings, which are dated up to 6 Sep 2026, so only the complete validation weeks W32-W35 are counted):
  disk full         the daily disk-used percent (telemetry disk_pct) is 95 or more on at least one day (free space under 5% of the disk)
  driver errors     Windows system events 4101 (the display driver stopped responding and recovered), 10110 or 10111 (a driver-host process failed) on at least one day (about 1% of PCs a week)
  (driver-load events 219 and 7026 are on 42% and 29% of PCs a week, too common to count as a confirmed problem; they are shown in their own column and are NOT in "any of the three")
  unclean shutdown  Windows event 41 (Kernel-Power) on at least one day (the step-20 label hf_e41)
Counts are fleet-weighted PC-weeks (frame row weights restore the fleet) per list; the base rate is the same count over all eligible PCs. This is a separate measure from tickets caught and is reported beside it.
Automatic tier A (alert_tiers.yaml): PCs in the top 5% of the fleet list whose named issue is Disk space or Driver reinstall and that are not in tier T (the top 0.25%)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ew.core import paths
from ew.improve import lists as LS
from ew.improve import settings as S
from ew.improve.base import ImprovementBase, State

WEEKS = [32, 33, 34, 35]


def problem_flags(rows: pd.DataFrame) -> pd.DataFrame:
    """Per validation frame row: disk_full, driver_errors, unclean (booleans) and `complete` (the 7 days S..S+6 are all dated up to 6 Sep). Saved."""
    p = S.sub("i7") / "problem_flags.parquet"
    if p.exists():
        return pd.read_parquet(p)
    fs = paths.get_fleet_store()
    sat = pd.to_datetime(rows["ref_day"])
    out = pd.DataFrame({"pc_key": rows["pc_key"].to_numpy(), "ref_day": sat.to_numpy(), "disk_full": False, "driver_errors": False, "driver_load": False, "unclean": False})
    tele, evs = [], []
    for w in range(32, 37):
        f = fs / "telemetry" / f"2026-W{w:02d}.parquet"
        tele.append(pd.read_parquet(f, columns=["pc_key", "date", "disk_pct"]))
        g = fs / "extra" / "d3_system_events__system_events_daily" / f"2026-W{w:02d}.parquet"
        evs.append(pd.read_parquet(g, columns=["pc_key", "date", "evid_219", "evid_7026", "evid_41", "evid_4101", "evid_10110", "evid_10111"]))
    tele, evs = pd.concat(tele), pd.concat(evs)
    for d_ in (tele, evs):
        d_["date"] = pd.to_datetime(d_["date"]).dt.normalize()
    evs["driver"] = evs[["evid_4101", "evid_10110", "evid_10111"]].fillna(0).sum(axis=1) > 0
    evs["load"] = evs[["evid_219", "evid_7026"]].fillna(0).sum(axis=1) > 0
    evs["u41"] = evs["evid_41"].fillna(0) > 0
    for s in sorted(sat.unique()):
        s = pd.Timestamp(s)
        e = s + pd.Timedelta(days=6)
        m = (sat == s).to_numpy()
        pcs = out.loc[m, "pc_key"]
        t = tele[(tele["date"] >= s) & (tele["date"] <= e)].groupby("pc_key")["disk_pct"].max()
        v = evs[(evs["date"] >= s) & (evs["date"] <= e)].groupby("pc_key")[["driver", "load", "u41"]].max()
        out.loc[m, "disk_full"] = (t.reindex(pcs).to_numpy() >= 95.0)
        out.loc[m, "driver_errors"] = v["driver"].reindex(pcs).fillna(False).to_numpy(bool)
        out.loc[m, "driver_load"] = v["load"].reindex(pcs).fillna(False).to_numpy(bool)
        out.loc[m, "unclean"] = v["u41"].reindex(pcs).fillna(False).to_numpy(bool)
    out["complete"] = (sat <= pd.Timestamp("2026-08-30")).to_numpy()            # W32-W35; the 5 Sep Saturday has only 2 of its 7 days (readings stop on 6 Sep)
    out.to_parquet(p, index=False)
    return out


def measure(st: State, shares: dict) -> pd.DataFrame:
    b = st.base
    rows = b.world.rows_v
    fl = problem_flags(rows)
    assert (fl["pc_key"].to_numpy() == rows["pc_key"].to_numpy()).all()
    ok = fl["complete"].to_numpy(bool) & rows["wk"].isin(WEEKS).to_numpy()
    w = rows["weight"].to_numpy(float)
    wd = LS.base_world(b)
    cal = st.cal
    key_all = wd.masked(cal)
    ticket_any = rows[[f"t{i}" for i in range(S.K)]].to_numpy(int)
    n_weeks = len(WEEKS)
    prob = {"disk full": fl["disk_full"].to_numpy(bool), "driver errors": fl["driver_errors"].to_numpy(bool), "unclean shutdown": fl["unclean"].to_numpy(bool)}
    prob["any of the three"] = prob["disk full"] | prob["driver errors"] | prob["unclean shutdown"]
    prob["driver-load events (common, not in any)"] = fl["driver_load"].to_numpy(bool)
    recs = []

    def add(name, f, issue=None):
        f = np.where(ok, f, 0.0)
        wf = w * f
        rec = {"list": name, "weekly_flagged_pcs": float(wf.sum() / n_weeks)}
        for pn, pv in prob.items():
            rec[f"weekly_with_{pn}"] = float((wf * pv).sum() / n_weeks)
        rec["share_with_any_problem"] = float((wf * prob["any of the three"]).sum() / max(wf.sum(), 1e-12))
        anyt = ticket_any.any(1)
        rec["weekly_with_problem_and_ticket_of_the_8"] = float((wf * prob["any of the three"] * anyt).sum() / n_weeks)
        rec["weekly_with_problem_and_no_ticket"] = float((wf * prob["any of the three"] * ~anyt).sum() / n_weeks)
        if issue is not None:
            rec["weekly_with_problem_and_ticket_of_this_issue"] = float((wf * prob["any of the three"] * (ticket_any[:, issue] > 0)).sum() / n_weeks)
        recs.append(rec)

    # base rates: every eligible PC (fleet-weighted)
    add("all eligible PCs (base rate)", np.ones(len(w)))
    # automatic tier A: top 5% of the fleet list, named issue Disk or Driver, not in tier T (top 0.25%)
    M = key_all
    named = np.argmax(M, axis=1)
    key = M[np.arange(len(M)), named]
    f5, f025 = wd.flagged(key, 5.0), wd.flagged(key, 0.25)
    auto = np.isin(named, [4, 5])
    add("tier A (automatic): top 5%, Disk or Driver named, not in the top 0.25%", np.clip(f5 - f025, 0, 1) * auto)
    for total in (1.0, 5.0):
        sh = shares[total]
        for i in range(S.K):
            if sh[i] <= 0:
                continue
            add(f"{total:g}% per-issue lists: {S.SHORT[i]} list ({sh[i]:.3g}% of PCs)", wd.flagged(key_all[:, i], sh[i]), i)
        F = np.zeros(len(w))
        for i in range(S.K):
            if sh[i] > 0:
                F = np.maximum(F, wd.flagged(key_all[:, i], sh[i]))
        add(f"{total:g}% per-issue lists: all lists together (a PC once)", F)
    return pd.DataFrame(recs)


class Improvement(ImprovementBase):
    id = "I7"

    def extra(self, st: State):
        shares = {float(k): np.array(v) for k, v in st.notes["shares"].items()}
        st.tables["i7_problems_fixed"] = measure(st, shares)
