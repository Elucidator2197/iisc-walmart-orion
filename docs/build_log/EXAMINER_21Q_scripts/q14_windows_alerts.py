"""21-Q items 1 and 4 (saved scores only, nothing fitted): the label window against the evaluation window, and alert precision and hours of the direct weekly A4 lists.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q14_windows_alerts.py"""
import sys

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
from q_common import *
from ew.frame_v3b import rows as RW

B = Base()
weeks = make_weeks(B)
infos = [list_info(W, saved_scores(W)) for W in weeks]
TN = ticket_table(B, weeks, "new")
TO = ticket_table(B, weeks, "old")
H = hits(TN, weeks, infos)
HO = hits(TO, weeks, infos)
bt = Boot(TN)
sc = TN["scor"].to_numpy()
hrs = np.nan_to_num(TN["hours"].to_numpy(float))
has_h = TN["hours"].notna().to_numpy()
day = TN["opened"].dt.normalize()

# ------------------------------------------------------------------------------------------------ item 1
rows = []
first_sat = SATS[0]
def cnt(mask, label, note=""):
    m = np.asarray(mask)
    rows.append({"what": label, "tickets_of_the_8_issues": int(m.sum()), "of_them_scorable": int((m & sc).sum()), "of_them_top3_right": int((m & sc & H["h3"]).sum()),
                 "predicted_1pct": int((m & predicted(TN, H, weeks, 1.0)).sum()), "predicted_5pct": int((m & predicted(TN, H, weeks, 5.0)).sum()), "hours_of_scorable": float(hrs[m & sc].sum()), "note": note})
cnt(np.ones(len(TN), bool), "21-R base window, all five lists (Sun 9 Aug .. Fri 11 Sep)", "day 1 to day 7 after each Saturday, cut before 12 Sep")
cnt((day >= "2026-09-07").to_numpy() & (day <= "2026-09-11").to_numpy(), "of them opened Mon 7 .. Fri 11 Sep (ISO week 37 = week 16 by the calendar)", "week-15 list, days 2..6 of its window")
cnt((day == "2026-09-06").to_numpy(), "of them opened Sun 6 Sep (ISO week 36)", "week-15 list, day 1")
cnt((day >= "2026-09-05").to_numpy() & (day <= "2026-09-11").to_numpy() & (TN["wi"] == 4).to_numpy(), "week-15 list, all tickets of its window (Sat 5 Sep itself is day 0 of the training window and in no 21-R window)", "")
T15 = TN[TN["wi"] == 4]
rows.append({"what": "week-15 list, 21-R window as run: Sun 6 Sep .. Fri 11 Sep (6 days; Sat 12 Sep would be day 7 and is the first day of the test block: not read)", "tickets_of_the_8_issues": int(len(T15)),
             "of_them_scorable": int(T15["scor"].sum()), "note": "a full 7-day window would end Sat 12 Sep"})
pd.DataFrame(rows).to_csv(OUT / "q1_week15_window.csv", index=False)
log("q1 week-15 table done")

# training window against evaluation window, by day of the window
def by_day(T):
    return T.groupby("d").agg(tickets=("tk", "size"), scorable=("scor", "sum")).reset_index()
d_new, d_old = by_day(TN), by_day(TO)
d_new["window"], d_old["window"] = "evaluation (21-R): Sunday S+1 .. Saturday S+7", "training label (frame_v3b rows): Saturday S .. Friday S+6"
pd.concat([d_old, d_new]).to_csv(OUT / "q1_tickets_by_day_of_window.csv", index=False)

# training side: the last training Saturday W31 (1 Aug) labels reach 3-7 Aug (ISO week 32 = week 11 = validation by the calendar)
tr = RW.load_rows(1, "train")
w31 = tr[tr["wk"] == 31].copy()
Pt = B.P[B.P["any_target"] & (B.P["opened"] >= "2026-08-01") & (B.P["opened"] < "2026-08-08")]
tcols = [f"t{i}" for i in range(K)]
early = Pt[Pt["opened"] < "2026-08-03"].groupby("pc")[tcols].max()
late = Pt.groupby("pc")[tcols].max()
w31 = w31.set_index("pc_key")
lab_all = w31[tcols].any(axis=1)
e = early.reindex(w31.index).fillna(False).astype(bool)
lab_early = (w31[tcols].to_numpy(bool) & e.to_numpy(bool)).any(axis=1)
only_late = lab_all.to_numpy() & ~lab_early
rows = [{"what": "tickets of the 8 issues opened Sat 1 .. Sun 2 Aug (ISO week 31)", "n": int((Pt["opened"] < "2026-08-03").sum())},
        {"what": "tickets of the 8 issues opened Mon 3 .. Fri 7 Aug (ISO week 32 = first validation week by the calendar), inside the label window of the last training Saturday (W31)", "n": int((Pt["opened"] >= "2026-08-03").sum())},
        {"what": "W31 training rows with label 1 (cases)", "n": int(lab_all.sum())},
        {"what": "of them positive only because of a ticket opened 3-7 Aug", "n": int(only_late.sum())},
        {"what": "W31 training rows in all", "n": int(len(w31))}]
tw = w31["weight"].to_numpy(float)
rows.append({"what": "weighted share of W31 rows whose label comes only from 3-7 Aug tickets", "n": float((tw * only_late).sum() / tw.sum())})
pd.DataFrame(rows).to_csv(OUT / "q1_training_side.csv", index=False)
log("q1 done")

# ------------------------------------------------------------------------------------------------ item 4: precision, hours
Pwin = TN[TN["scor"]].copy()                                        # base tickets
key = {}
res = []
cap = 30 * 24.0
for share in SHARES:
    n_l = nl(weeks, share)
    alerts = []
    for i, W in enumerate(weeks):
        inf = infos[i]
        idx = np.flatnonzero(inf["rank"] < n_l[i])
        alerts.append(pd.DataFrame({"wi": i, "row": idx, "pc": W.keys[idx], "named": inf["named"][idx], "top3": list(inf["top3"][idx]), "key": inf["key"][idx]}))
    A = pd.concat(alerts, ignore_index=True)
    # tickets of the window per (week, pc)
    g_any = Pwin.groupby(["wi", "row"]).size().rename("n_tk")
    A = A.merge(g_any, left_on=["wi", "row"], right_index=True, how="left")
    A["n_tk"] = A["n_tk"].fillna(0).astype(int)
    # a ticket of the named issue
    FLw = flags(Pwin)
    Pwin = Pwin.assign(_f=list(FLw))
    named_hit = np.zeros(len(A), bool)
    top3_hit = np.zeros(len(A), bool)
    look = {}
    for (wi, row), grp in Pwin.groupby(["wi", "row"]):
        look[(wi, row)] = np.stack(grp["_f"].to_numpy()).any(0)
    for j, (wi, row, nmd, t3) in enumerate(zip(A["wi"].to_numpy(), A["row"].to_numpy(), A["named"].to_numpy(), A["top3"].to_numpy())):
        f = look.get((wi, row))
        if f is not None:
            named_hit[j] = bool(f[nmd])
            top3_hit[j] = bool(f[list(t3)].any())
    A["named_issue_ticket"], A["top3_issue_ticket"] = named_hit, top3_hit
    # bootstrap of the alert-level rates over PCs (Poisson weights of the PC)
    pc_idx = pd.Series(np.arange(len(bt.pcs)), index=bt.pcs).reindex(A["pc"]).to_numpy()
    okb = ~np.isnan(pc_idx)
    def ci_alert(v):
        w = np.where(okb[None, :], bt.BW[:, np.nan_to_num(pc_idx, nan=0).astype(int)], 1.0)          # an alert on a PC with no ticket counts with weight 1: its resampling is not tied to tickets
        b = (w * v[None, :]).sum(1) / w.sum(1)
        return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
    m_pred = predicted(TN, H, weeks, share)
    hp = hrs[m_pred & has_h]
    hb = hrs[sc & has_h]
    n_alert = len(A)
    row = {"list": f"{share:g}%", "alerts_pc_saturdays": n_alert,
           "alerts_that_raised_a_ticket_of_the_named_issue": int(A["named_issue_ticket"].sum()), "named_pct": 100 * A["named_issue_ticket"].mean(),
           "alerts_that_raised_a_ticket_of_the_issues_top3": int(A["top3_issue_ticket"].sum()), "top3_pct": 100 * A["top3_issue_ticket"].mean(),
           "alerts_that_raised_a_ticket_of_any_of_the_8_issues": int((A["n_tk"] > 0).sum()), "any_pct": 100 * (A["n_tk"] > 0).mean(),
           "tickets_on_the_list": int((on_list(TN, H, weeks, share)).sum()), "tickets_predicted_top3": int(m_pred.sum()), "base_tickets": int(sc.sum()),
           "hours_all_base": float(hrs[sc].sum()), "hours_predicted": float(hrs[m_pred].sum()), "share_of_all_hours_pct": 100 * hrs[m_pred].sum() / hrs[sc].sum(),
           "predicted_with_hours": int((m_pred & has_h).sum()), "predicted_without_resolved_time": int((m_pred & ~has_h).sum()),
           "median_h_predicted": float(np.median(hp)), "mean_h_predicted": float(hp.mean()), "mean_h_predicted_cap30d": float(np.minimum(hp, cap).mean()), "hours_predicted_cap30d": float(np.minimum(hp, cap).sum()),
           "median_h_all_base": float(np.median(hb)), "mean_h_all_base": float(hb.mean()), "mean_h_all_base_cap30d": float(np.minimum(hb, cap).mean()), "hours_all_base_cap30d": float(np.minimum(hb, cap).sum()),
           "share_of_capped_hours_pct": 100 * np.minimum(hp, cap).sum() / np.minimum(hb, cap).sum()}
    for k in ("named", "top3", "any"):
        v = {"named": A["named_issue_ticket"], "top3": A["top3_issue_ticket"], "any": (A["n_tk"] > 0)}[k].to_numpy(float)
        lo, hi = ci_alert(v)
        row[f"{k}_pct_lo"], row[f"{k}_pct_hi"] = 100 * lo, 100 * hi
    # intervals of tickets/hours
    row["tickets_predicted_lo"], row["tickets_predicted_hi"] = bt.ci(m_pred.astype(float))
    row["hours_share_lo"], row["hours_share_hi"] = [100 * x / hrs[sc].sum() for x in bt.ci(hrs * m_pred)]
    # mean hours predicted - mean hours of the other base tickets: paired bootstrap of the two ratios on one set of resamples
    wmask = (sc & has_h)
    num_p, den_p = bt.dist(hrs * (m_pred & has_h)), bt.dist((m_pred & has_h).astype(float))
    num_o, den_o = bt.dist(hrs * (wmask & ~m_pred)), bt.dist((wmask & ~m_pred).astype(float))
    diff = num_p / den_p - num_o / den_o
    pt = hrs[m_pred & has_h].mean() - hrs[wmask & ~m_pred].mean()
    row["mean_h_predicted_minus_others"], row["diff_lo"], row["diff_hi"] = float(pt), float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))
    capd = np.minimum(hrs, cap)
    num_p, num_o = bt.dist(capd * (m_pred & has_h)), bt.dist(capd * (wmask & ~m_pred))
    diffc = num_p / den_p - num_o / den_o
    row["mean_h_cap30d_predicted_minus_others"] = float(capd[m_pred & has_h].mean() - capd[wmask & ~m_pred].mean())
    row["diffcap_lo"], row["diffcap_hi"] = float(np.percentile(diffc, 2.5)), float(np.percentile(diffc, 97.5))
    res.append(row)
    A.drop(columns=["pc", "top3"]).to_csv(RES / f"alerts_{share:g}pct_direct.csv", index=False)
pd.DataFrame(res).to_csv(OUT / "q4_alert_precision_hours.csv", index=False)
log("q4 alerts done")

# ------------------------------------------------------------------------------------------------ item 4: mean hours by block (censoring); the test block is not read
Pall = B.P[B.P["any_target"]].copy()
d0 = Pall["opened"].dt.normalize()
s_ = sat_of(d0)                                                    # Saturday window [S, S+7): the training-label convention
Pall["sat"] = s_
Pall["blk"] = np.select([(s_ >= "2026-05-30") & (s_ <= "2026-08-01"), (s_ >= "2026-08-08") & (s_ <= "2026-09-05")], ["train W22-W31", "validation W32-W36"], "")
Pall = Pall[Pall["blk"] != ""]
pull = pd.Timestamp("2026-10-28")
rows = []
for blk, g in list(Pall.groupby("blk")) + [("train + validation", Pall)]:
    h = g["res_hours"]
    ok = h.notna()
    follow = (pull - g["opened"]).dt.total_seconds() / 3600
    hh = h[ok].to_numpy()
    r = {"block": blk, "tickets": len(g), "resolved": int(ok.sum()), "no_resolved_time": int((~ok).sum()), "no_resolved_pct": 100 * (~ok).mean(),
         "mean_h_resolved": hh.mean(), "median_h_resolved": float(np.median(hh)), "mean_h_cap30d": np.minimum(hh, cap).mean(),
         "share_resolved_over_30d_pct": 100 * (hh > cap).mean(), "mean_follow_up_days_to_28_Oct": float(follow.mean() / 24), "min_follow_up_days": float(follow.min() / 24)}
    # the same follow-up for everyone: only count a ticket as resolved when resolved within the shortest follow-up of the block pair
    for fu in (47, 60):
        within = ok & (h <= fu * 24)
        elig = follow >= fu * 24
        hw = h[within & elig]
        r[f"mean_h_resolved_within_{fu}d_of_tickets_with_{fu}d_follow_up"] = float(hw.mean())
        r[f"unresolved_within_{fu}d_pct"] = float(100 * (~within[elig]).mean())
    rows.append(r)
pd.DataFrame(rows).to_csv(OUT / "q4_mean_hours_by_block.csv", index=False)
# by week of the window
wk = Pall.groupby("sat").agg(tickets=("tk", "size"), resolved=("res_hours", "count"), mean_h=("res_hours", "mean"), mean_h_cap30d=("res_hours", lambda s: np.minimum(s.dropna(), cap).mean()), median_h=("res_hours", "median")).reset_index()
wk["week_number"] = np.arange(1, len(wk) + 1) if False else (wk["sat"] - pd.Timestamp("2026-05-30")).dt.days // 7 + 1
wk.to_csv(OUT / "q4_mean_hours_by_week.csv", index=False)
log("q4 hours by block done")
print(pd.read_csv(OUT / "q4_alert_precision_hours.csv").T.to_string())
print(pd.read_csv(OUT / "q4_mean_hours_by_block.csv").T.to_string())
print(pd.read_csv(OUT / "q1_week15_window.csv").to_string())
print(pd.read_csv(OUT / "q1_training_side.csv").to_string())
