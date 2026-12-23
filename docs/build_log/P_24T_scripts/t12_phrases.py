"""24-T item 12 and parts of 4/16: counts behind phrases. Saved tables and saved scores only; nothing fitted.
 (b) repeats among the 1% predicted tickets   (c) Slow alerts of the 1% list: shares of the 3 reasons by signal group (results/explain_v1/why_direct.parquet)
 (d) Driver reinstall tickets per week, test against validation   (4) weights of the sampled rows"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd
from ew.frame_v3b import settings as FS, tickets as TK, rows as RW
OUT = ROOT / "reports/p_24t"; K = 8
# (b) repeats
r = pd.read_csv(ROOT / "reports/final_v1/v2_validation/lists_without_tower_repeats.csv"); print(r[["list_pct", "scope", "base_tickets", "tickets_predicted", "removed_from_base"]].to_string())
all1 = r[(r.list_pct == 1.0) & (r.scope == "all scorable tickets")].iloc[0]; rep1 = r[(r.list_pct == 1.0) & r.scope.str.startswith("without repeat")].iloc[0]
b = pd.DataFrame([dict(list_pct=1.0, predicted=int(all1.tickets_predicted), predicted_without_repeats=int(rep1.tickets_predicted), repeats_among_predicted=int(all1.tickets_predicted - rep1.tickets_predicted), share=float((all1.tickets_predicted - rep1.tickets_predicted) / all1.tickets_predicted), scorable_tickets=int(all1.base_tickets), repeat_tickets_in_base=int(all1.base_tickets - rep1.base_tickets)),
                  *[dict(list_pct=5.0, predicted=int(x.tickets_predicted), predicted_without_repeats=int(y.tickets_predicted), repeats_among_predicted=int(x.tickets_predicted - y.tickets_predicted), share=float((x.tickets_predicted - y.tickets_predicted) / x.tickets_predicted), scorable_tickets=int(x.base_tickets), repeat_tickets_in_base=int(x.base_tickets - y.base_tickets))
                    for x, y in [(r[(r.list_pct == 5.0) & (r.scope == "all scorable tickets")].iloc[0], r[(r.list_pct == 5.0) & r.scope.str.startswith("without repeat")].iloc[0])]]])
b.to_csv(OUT / "item12b_repeats_among_predicted.csv", index=False); print(b.to_string())
# (c) reasons of Slow alerts on the 1% list
d = pd.read_parquet(ROOT / "results/explain_v1/why_direct.parquet", columns=["source", "in_1pct", "issue"] + [f"reason{k}_group" for k in (1, 2, 3)] + ["top_group_by_push"])
s = d[(d.source == "alert") & d.in_1pct & d.issue.astype(str).str.startswith("Slow")] if d.issue.dtype == object else None
if s is None or not len(s):
    print(d.issue.unique()[:10]); s = d[(d.source == "alert") & d.in_1pct & (d.issue == 0)]
def sig(g): return "installed software and drivers (PRESENCE)" if g == "PRESENCE" else "ticket history (HISTORY)" if g == "HISTORY" else "PC profile (PROFILE)" if g == "PROFILE" else "readings (12 reading families)"
R = pd.concat([s[f"reason{k}_group"] for k in (1, 2, 3)]).map(sig); n_al = len(s)
tab = R.value_counts().rename("reasons").to_frame(); tab["share_of_all_reasons"] = tab.reasons / (3 * n_al); tab["of_reasons"] = 3 * n_al; tab["alerts"] = n_al
first = s["reason1_group"].map(sig).value_counts(); tab["as_reason_1"] = first.reindex(tab.index).fillna(0).astype(int)
has = pd.concat([s[f"reason{k}_group"].map(sig) for k in (1, 2, 3)], axis=1); tab["alerts_with_at_least_one"] = [int((has == g).any(axis=1).sum()) for g in tab.index]
tab.to_csv(OUT / "item12c_slow_alert_reasons_by_signal_group.csv"); print(tab.to_string())
# (d) Driver reinstall tickets per week
P = FS.load_population(); order = TK.train_order(P); rows = []
tv = TK.block_tickets(P, "validation", order); tt = TK.block_tickets(P, "test", order)
for blk, t in (("validation", tv), ("test", tt)):
    for wk, g in t.groupby("wk"):
        rows.append(dict(block=blk, week=int(wk) - 21, tickets_of_8_issues=len(g), driver_any_issue=int(g.t5.sum()), driver_first_issue=int((g.prim == 5).sum()), slow_any_issue=int(g.t0.sum())))
W = pd.DataFrame(rows)
for blk, f in (("validation", "val_tickets.parquet"), ("test", "test_tickets.parquet")):
    X = pd.read_parquet(ROOT / "reports/e2e_24e/_work" / f); X = X[X["scor"]]
    if blk == "test": X = X[X["wi"] < 3]
    for wi_, g in X.groupby("wi"):
        W.loc[(W.block == blk) & (W.week == (wi_ + 11 if blk == "validation" else wi_ + 16)), ["scorable", "scorable_driver_any"]] = [len(g), int(g.t5.sum())]
W.to_csv(OUT / "item12d_driver_tickets_per_week.csv", index=False); print(W.to_string())
v = W[(W.block == "validation")]; t = W[(W.block == "test") & (W.week <= 18)]
print("driver any, all tickets: validation mean/wk", v.driver_any_issue.mean(), "test wk16-18 mean/wk", t.driver_any_issue.mean(), "ratio", t.driver_any_issue.mean() / v.driver_any_issue.mean())
print("driver any, scorable: validation", v.scorable_driver_any.sum(), "/5 =", v.scorable_driver_any.mean(), "test", t.scorable_driver_any.sum(), "/3 =", t.scorable_driver_any.mean(), "ratio", t.scorable_driver_any.mean() / v.scorable_driver_any.mean())
# (4) weights of the sampled rows
for blk in ("train", "validation"):
    x = RW.load_rows(1, blk); h = x[x["part"] == "healthy"] if "part" in x else x[x["label"] == 0]; c = x[x["part"] == "case"] if "part" in x else x[x["label"] == 1]
    print(blk, "rows", len(x), "cases", len(c), "healthy", len(h), "case weight", c.weight.unique()[:3], "healthy weight min/median/mean/max", h.weight.min(), h.weight.median(), h.weight.mean(), h.weight.max(), "sum healthy weights", h.weight.sum())
    print(x.groupby("ref_day").apply(lambda g: pd.Series(dict(rows=len(g), weight_sum=g.weight.sum()))).head(3))
