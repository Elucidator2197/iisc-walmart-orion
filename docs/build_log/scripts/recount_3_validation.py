"""Recount stage 3 (item 9): round 1 validation results on the refreshed tickets from the SAVED round 1 predictions (no retraining), with and without the bulk-closed Freezing tickets of one
assignment group, and whether those tickets changed in the refresh. Validation block only (W32-W36); nothing from W37 on is read (measure_v2.Data keeps tickets opened before the end of W36).
The same code path as ew.issue_b.report_tables (Table 2): M3.Setup, RC.primary_issue, RC.rank_tables, RT_.stats. OLD = the old population results/issue_b/population/P.parquet, NEW = results/issue_b_refresh.
Output: <scratch>/item9.csv (version, variant, rule, issue, metric, value) and <scratch>/item9_bulk15.json (counts only). No ticket numbers or text are written.
Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/recount_3_validation.py <scratch_dir>"""
import glob, gzip, json, os, re, sys
import numpy as np, pandas as pd

sys.path.insert(0, "src")
from ew.core import paths
from ew.core.privacy import key as pc_key
from ew.issue_b import measure_v3 as M3
from ew.issue_b import raw_counts as RC
from ew.issue_b import report_tables as RT_
from ew.vpn import refresh_compare as RC_

SCR = sys.argv[1]
STORE = paths.get_ticket_store()
Pn = pd.read_parquet("results/issue_b_refresh/population/P.parquet")
Po = pd.read_parquet("results/issue_b/population/P.parquet")
GROUP = "OPS - PS - Learning"
bulk = {}

# ---- the bulk-closed tickets: assignment group, opened 14-26 Aug, resolved 6-8 Oct (the NEW store), then the Freezing ones inside the population
nums = []
new_rec = {}
for wk in ("2026-W33", "2026-W34", "2026-W35"):
    t = pd.read_parquet(STORE / f"{wk}.parquet", columns=["number", "assignment_group", "opened_at", "resolved_at", "closed_at", "state", "close_code", "close_notes", "sys_updated_on"])
    o = pd.to_datetime(t["opened_at"].astype("object"), errors="coerce", format="mixed")
    r = pd.to_datetime(t["resolved_at"].astype("object"), errors="coerce", format="mixed")
    m = (t["assignment_group"] == GROUP) & (o >= "2026-08-14") & (o < "2026-08-27") & (r >= "2026-10-06") & (r < "2026-10-09")
    for row in t[m].itertuples(index=False):
        nums.append(row.number)
        new_rec[row.number] = dict(state=row.state, resolved_at=str(row.resolved_at), closed_at=str(row.closed_at), close_code=row.close_code, close_notes=row.close_notes, upd=str(row.sys_updated_on))
bulk["tickets_group_opened_14_26_aug_resolved_6_8_oct_new_store"] = len(nums)
tk_of = {n: pc_key(n, "tk") for n in nums}
print("bulk candidates", len(nums), flush=True)

# ---- old copy of the same tickets: the raw pulls of W33-W35 that built the old store (newest sys_updated_on wins, as the store's merge rule)
rx = re.compile('"number": "(' + "|".join(re.escape(n) for n in nums) + ')"')
old_rec = {}
for f in sorted(glob.glob("data/raw/snow/incidents/2026-W3[345]/*.jsonl.gz")):
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        for line in fh:
            if "OPS - PS - Learning" not in line:
                continue
            mm = rx.search(line)
            if not mm:
                continue
            j = json.loads(line)
            n = j["number"]
            if n not in old_rec or str(j.get("sys_updated_on", "")) >= str(old_rec[n].get("upd", "")):
                old_rec[n] = dict(state=j.get("state"), resolved_at=str(j.get("resolved_at")), closed_at=str(j.get("closed_at")), close_code=j.get("close_code"), close_notes=j.get("close_notes"), upd=str(j.get("sys_updated_on")))
bulk["found_in_old_raw_pulls"] = len(old_rec)
for fld in ("state", "resolved_at", "closed_at", "close_code", "close_notes", "upd"):
    same = sum(1 for n in nums if n in old_rec and old_rec[n][fld] == new_rec[n][fld])
    bulk[f"unchanged_{fld}"] = same
    bulk[f"changed_{fld}"] = sum(1 for n in nums if n in old_rec and old_rec[n][fld] != new_rec[n][fld])
bulk["states_new"] = pd.Series([new_rec[n]["state"] for n in nums]).value_counts().to_dict()
bulk["states_old"] = pd.Series([old_rec[n]["state"] for n in nums if n in old_rec]).value_counts().to_dict()
bulk["close_code_new"] = pd.Series([new_rec[n]["close_code"] for n in nums]).value_counts().to_dict()
# in the old and the new population, and as Freezing / hanging (t1)
for tag, P in (("new", Pn), ("old", Po)):
    sub = P[P["tk"].isin(set(tk_of.values()))]
    bulk[f"in_population_{tag}"] = len(sub)
    bulk[f"in_population_{tag}_freezing"] = int(sub["t1"].sum())
    bulk[f"in_population_{tag}_any_target"] = int(sub["any_target"].sum())
po, pn = Po.set_index("tk"), Pn.set_index("tk")
both = [k for k in tk_of.values() if k in po.index and k in pn.index]
bulk["population_resolved_time_same_old_vs_new"] = int(sum(pd.Timestamp(po.at[k, "resolved"]) == pd.Timestamp(pn.at[k, "resolved"]) for k in both))
bulk["population_in_both"] = len(both)
freezing_tk = {k for k in tk_of.values() if k in pn.index and bool(pn.at[k, "t1"])}
drop = freezing_tk
bulk["dropped_in_the_without_variant"] = len(drop)
print(json.dumps(bulk, default=str), flush=True)

# ---- table 2 of report_tables, per version and variant
rows = []


def run_version(tag, P, drop_set):
    with RC_.pointed_at(STORE, P):
        su = M3.Setup()
    d = su.d
    t = d.t
    has_row = (t["row"] >= 0).to_numpy()
    Ht = t["res_hours"].to_numpy(float)
    prim_t = RC.primary_issue(d)
    ranks = RC.rank_tables(su, t)
    excl = t["tk"].isin(drop_set).to_numpy()
    bulk[f"{tag}_validation_tickets"] = int(len(t))
    bulk[f"{tag}_dropped_with_a_saved_row"] = int((excl & has_row).sum())
    for variant, ex in (("all scorable tickets", np.zeros(len(t), bool)), ("without the bulk-closed Freezing tickets", excl)):
        for rule, R in ranks.items():
            hit1 = (d.tflag & (R == 0)).any(1)
            hit3 = (d.tflag & (R < 3)).any(1)
            for i in [-1] + list(range(d.k)):
                im = (prim_t == i) if i >= 0 else np.ones(len(t), bool)
                sc = im & has_row & ~ex
                s = RT_.stats(Ht, sc)
                r = {"scorable": s["tickets"], "scorable no time": s["no_time"], "scorable hours": s["hours"]}
                for lab, hit in (("top3", hit3), ("top1", hit1)):
                    h = RT_.stats(Ht, sc & hit)
                    r[f"{lab} named"], r[f"{lab} hours"], r[f"{lab} no time"] = h["tickets"], h["hours"], h["no_time"]
                for met, v in r.items():
                    rows.append(dict(version=tag, variant=variant, rule=rule, issue=d.targets[i] if i >= 0 else "TOTAL", metric=met, value=v))
    return d.targets


targets = run_version("NEW", Pn, drop)
RC.check_disk()
run_version("OLD", Po, drop)
pd.DataFrame(rows).to_csv(os.path.join(SCR, "item9.csv"), index=False)
json.dump(bulk, open(os.path.join(SCR, "item9_bulk15.json"), "w"), indent=1, default=str)
print("done", len(rows), json.dumps({k: v for k, v in bulk.items() if k.endswith("validation_tickets") or "dropped" in k}))
