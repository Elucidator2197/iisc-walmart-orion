"""Opened/resolved/closed times for G0 (all), G1 (ticket_links), G2 (G1 + prior Orion reading), G3 (ticket table 'linked' flag).
Read-only on data/; writes CSVs + PNGs to docs/eda/linked_times/. No ticket text, names or ids are written."""
import glob, os, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "docs/eda/linked_times/"
LO, HI = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-10-26")   # valid: 2026-01-01 .. end of 2026-10-25
OPEN_C, RES_C, CLOSE_C, REOPEN_C = "opened_at", "resolved_at", "closed_at", "reopened_time"

# ---- load all tickets (only the columns needed)
cols = ["number", OPEN_C, RES_C, CLOSE_C, REOPEN_C, "linked", "state"]
parts = [pd.read_parquet(f, columns=cols) for f in sorted(glob.glob("data/store/tickets/2026-W*.parquet"))]
t = pd.concat(parts, ignore_index=True); del parts
n_raw = len(t)
t = t.drop_duplicates("number", keep="last").reset_index(drop=True)
n_dup = n_raw - len(t)
for c in (OPEN_C, RES_C, CLOSE_C, REOPEN_C):
    raw = t[c]
    t[c + "_raw_present"] = raw.notna() & (raw.astype(str).str.strip() != "")
    t[c] = pd.to_datetime(raw, errors="coerce", format="mixed")
    t[c + "_unparsable"] = t[c + "_raw_present"] & t[c].isna()
t["linked"] = t["linked"].fillna(False).astype(bool)

# ---- links + telemetry first-reading date
lk = pd.read_parquet("data/store/tickets/ticket_links.parquet").dropna(subset=["pc_key_fleet"])
t = t.merge(lk[["number", "pc_key_fleet"]], on="number", how="left")
first = None
for f in sorted(glob.glob("data/store/fleet/telemetry/*.parquet")):
    x = pd.read_parquet(f, columns=["pc_key", "date"]).groupby("pc_key")["date"].min()
    first = x if first is None else pd.concat([first, x]).groupby(level=0).min()
t["pc_first_reading"] = t["pc_key_fleet"].map(first)
t["is_G0"] = True
t["is_G1"] = t["pc_key_fleet"].notna()
t["is_G2"] = t["is_G1"] & (t["pc_first_reading"] < t[OPEN_C].dt.normalize())
t["is_G3"] = t["linked"]
G = {"G0": "all tickets", "G1": "linked by ticket_links", "G2": "G1 + PC has Orion reading on a day before opened", "G3": "ticket table 'linked' flag"}
pd.DataFrame({"group": list(G), "definition": list(G.values()), "tickets": [int(t["is_" + g].sum()) for g in G]}).to_csv(OUT + "T1_group_definitions.csv", index=False)

# ---- durations
def in_range(s): return (s >= LO) & (s < HI)
for end, name in ((RES_C, "res"), (CLOSE_C, "close")):
    d = (t[end] - t[OPEN_C]).dt.total_seconds() / 3600
    bad_open = t[OPEN_C].notna() & ~in_range(t[OPEN_C])
    bad_end = t[end].notna() & ~in_range(t[end])
    neg = d < 0
    t[f"{name}_h_raw"] = d
    t[f"{name}_has"] = t[end].notna() & t[OPEN_C].notna()
    t[f"{name}_bad_open"] = t[f"{name}_has"] & bad_open
    t[f"{name}_bad_end"] = t[f"{name}_has"] & bad_end
    t[f"{name}_neg"] = t[f"{name}_has"] & neg & ~bad_open & ~bad_end   # negative among otherwise in-range pairs
    t[f"{name}_removed"] = t[f"{name}_bad_open"] | t[f"{name}_bad_end"] | t[f"{name}_neg"] | (t[f"{name}_has"] & neg)
    t[f"{name}_h"] = d.where(t[f"{name}_has"] & ~t[f"{name}_removed"])
t["wk"] = t[OPEN_C].dt.isocalendar().week.astype("Int64")
t["wk_year"] = t[OPEN_C].dt.isocalendar().year.astype("Int64")
t["wk_ok"] = in_range(t[OPEN_C]) & (t["wk_year"] == 2026) & t["wk"].between(5, 43)
CLOSED_STATES = {"Closed", "Resolved", "Canceled"}
t["still_open"] = ~t["state"].isin(CLOSED_STATES)

QS = [("mean", None), ("median", .5), ("p25", .25), ("p75", .75), ("p90", .9), ("p95", .95), ("p99", .99)]
THR = [("1h", 1), ("4h", 4), ("1d", 24), ("3d", 72), ("7d", 168), ("14d", 336), ("30d", 720)]
def stats(h):
    h = h.dropna()
    r = {"count": len(h), "mean": h.mean() if len(h) else np.nan}
    for n, q in QS[1:]: r[n] = h.quantile(q) if len(h) else np.nan
    r["max"] = h.max() if len(h) else np.nan
    return r

T2, T3, T4, T5, T6, T7, T8 = [], [], [], [], [], [], []
for g in G:
    s = t[t["is_" + g]]
    wk = s[s["wk_ok"]].groupby("wk").size()
    T2.append(dict(group=g, tickets=len(s), distinct_pcs=(s["pc_key_fleet"].nunique() if g != "G0" else np.nan),  # G0: only linked tickets carry a PC
                   tickets_per_week_mean=wk.mean(), tickets_per_week_min=wk.min(), tickets_per_week_max=wk.max(), weeks_covered=len(wk),
                   opened_outside_W05_W43_or_out_of_range=int((~s["wk_ok"]).sum()),
                   no_resolved_time=int(s[RES_C].isna().sum()), no_closed_time=int(s[CLOSE_C].isna().sum()),
                   still_open=int(s["still_open"].sum()), canceled=int((s["state"] == "Canceled").sum()),
                   unparsable_opened=int(s[OPEN_C + "_unparsable"].sum()), unparsable_resolved=int(s[RES_C + "_unparsable"].sum()), unparsable_closed=int(s[CLOSE_C + "_unparsable"].sum())))
    for name, lab in (("res", "resolved-opened"), ("close", "closed-opened")):
        T3.append(dict(group=g, duration=lab, pairs_with_both_times=int(s[f"{name}_has"].sum()),
                       removed_total=int(s[f"{name}_removed"].sum()),
                       removed_opened_out_of_range=int(s[f"{name}_bad_open"].sum()),
                       removed_end_out_of_range=int(s[f"{name}_bad_end"].sum()),
                       removed_negative=int((s[f"{name}_has"] & (s[f"{name}_h_raw"] < 0)).sum()),
                       kept=int(s[f"{name}_h"].notna().sum())))
        st = stats(s[f"{name}_h"])
        T4.append(dict(group=g, duration=lab, unit="hours", **st))
        T4.append(dict(group=g, duration=lab, unit="days", **{k: v / 24 if k != "count" else v for k, v in st.items()}))
        h = s[f"{name}_h"].dropna()
        T5.append(dict(group=g, duration=lab, kept=len(h), **{f"within_{n}": (h <= v).mean() if len(h) else np.nan for n, v in THR}))
    w = s[s["wk_ok"]].groupby("wk")
    r = w.apply(lambda x: pd.Series(dict(tickets=len(x), resolved_valid=x["res_h"].notna().sum(),
                                         share_with_no_resolved=x[RES_C].isna().mean(), share_still_open=x["still_open"].mean(),
                                         median_res_days=x["res_h"].median() / 24, p90_res_days=x["res_h"].quantile(.9) / 24,
                                         median_close_days=x["close_h"].median() / 24, p90_close_days=x["close_h"].quantile(.9) / 24,
                                         last_opened=x[OPEN_C].max().date())), include_groups=False).reset_index()
    r.insert(0, "group", g); T6.append(r)
    rp = s[s[REOPEN_C + "_raw_present"]]
    row = dict(group=g, reopened=len(rp), share_of_group=len(rp) / len(s) if len(s) else np.nan)
    for name in ("res", "close"):
        st = stats(rp[f"{name}_h"] / 24)
        row.update({f"{name}_days_{k}": v for k, v in st.items() if k in ("count", "mean", "median", "p75", "p90", "max")})
    rt = (rp[REOPEN_C] - rp[OPEN_C]).dt.total_seconds() / 86400
    row.update(reopen_after_open_days_median=rt.median(), reopen_before_resolved_share=(rp[REOPEN_C] < rp[RES_C]).mean() if len(rp) else np.nan)
    T7.append(row)
    T8.append(dict(group=g, first_opened=s[OPEN_C][in_range(s[OPEN_C])].min(), last_opened=s[OPEN_C][in_range(s[OPEN_C])].max(),
                   last_resolved=s[RES_C][in_range(s[RES_C])].max(), last_closed=s[CLOSE_C][in_range(s[CLOSE_C])].max()))
for n, T in zip(("T2_counts", "T3_impossible_values", "T4_duration_stats", "T5_share_within", "T6_by_week_opened", "T7_reopened", "T8_last_dates"), (T2, T3, T4, T5, T6, T7, T8)):
    (pd.concat(T) if n == "T6_by_week_opened" else pd.DataFrame(T)).to_csv(OUT + n + ".csv", index=False)
# state mix and the flag overlap (G1 vs G3)
t.groupby(["state"]).size().rename("tickets").reset_index().to_csv(OUT + "T9_state_counts.csv", index=False)
ov = pd.crosstab(t["is_G1"], t["is_G3"]).rename_axis(index="in_G1_ticket_links", columns="in_G3_linked_flag").stack().rename("tickets").reset_index()
ov.to_csv(OUT + "T10_G1_vs_G3_overlap.csv", index=False)
pd.DataFrame([dict(raw_rows=n_raw, duplicate_ticket_rows_dropped=n_dup, unique_tickets=len(t))]).to_csv(OUT + "T11_load_counts.csv", index=False)

# ---- charts
COL = {"G0": "#4c78a8", "G1": "#e8832a", "G2": "#2a9d8f", "G3": "#8e6bb0"}
fig, ax = plt.subplots(figsize=(8, 4.8)); bins = np.logspace(-2, 4.5, 70)
for g in ("G0", "G1", "G2"):
    h = t.loc[t["is_" + g], "res_h"].dropna(); h = h[h > 0]
    ax.hist(h, bins=bins, density=True, histtype="step", lw=2, color=COL[g], label=f"{g} (n={len(h):,})")
ax.set_xscale("log"); ax.set_xlabel("resolution time, hours (log scale)"); ax.set_ylabel("density")
for v, l in ((1, "1h"), (24, "1d"), (168, "7d"), (720, "30d")): ax.axvline(v, color="#999", lw=.7, ls=":"); ax.text(v, ax.get_ylim()[1], l, ha="center", va="bottom", fontsize=8, color="#555")
ax.set_title("Resolution time (resolved - opened)", pad=16); ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT + "C1_resolution_time_distribution_log.png", dpi=160); plt.close(fig)
w6 = pd.concat(T6)
fig, ax = plt.subplots(figsize=(9, 4.8))
for g in ("G0", "G1", "G2"):
    x = w6[w6["group"] == g]; ax.plot(x["wk"], x["median_res_days"], marker="o", ms=3, color=COL[g], label=g)
ax.set_xlabel("ISO week opened (2026)"); ax.set_ylabel("median resolution time, days"); ax.set_title("Median resolution time by week opened (resolved tickets only)")
ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(OUT + "C2_median_resolution_by_week.png", dpi=160); plt.close(fig)
print("done")
