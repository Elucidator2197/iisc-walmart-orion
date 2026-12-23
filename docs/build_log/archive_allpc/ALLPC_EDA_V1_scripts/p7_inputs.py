"""ALLPC_EDA_V1, part 7: the inputs available for each PC type (as step 13 of the first analysis, now for Windows physical, Mac, VM and ALL PCs).

For every one of the 1,114 candidate inputs of frame_v3b (results/frame_v3b/frame/gap1/inputs_table.csv; 924 kept, 190 dropped for the Windows frame) the source column is looked up in the fill and
window tables of part 1 (reports/allpc_eda_v1/p1_tables_*.csv) and the frame's own availability rules are applied to the figures of each PC type as far as counts allow:
  - not more than 90% empty (share of eligible PCs with a value in the 43-day window, mean of the Saturdays W22, W27, W32, W36, must be 10% or more);
  - the source has a value in every week W16-W36 (21 weeks) -- a source that starts later than W16 is marked 'starts late';
  - the source has some value at all.
PROFILE one-hots list Windows models, manufacturers, chassis, roles and Windows versions: for another type they must be re-coded ('recode') or are empty ('not available'). PRESENCE flags
are the 100 most common application / driver names: the prevalence of each rank per PC type is measured (a flag that is almost never 1 carries nothing). HISTORY (the PC's earlier tickets) exists for every type.
Status per input and type: available / recode / near-constant / not available. Counts and shares only; no name, key or ticket is written.
Writes reports/allpc_eda_v1/p7_*.csv.

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p7_inputs.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

WK = ["window_value_share_W22", "window_value_share_W27", "window_value_share_W32", "window_value_share_W36"]
MIN_SHARE = 0.10
PRESENCE_WEEKS = ["2026-W21", "2026-W26", "2026-W31", "2026-W35"]
RECODE_PREFIX = ("pf_model__", "pf_mfr__", "pf_chassis__", "pf_role__", "pf_os__")
TYPES = ["ALL PCs", "Windows", "Mac", "VM"]
DAY_FAMILIES = ["telemetry", "events", "system_events", "battery", "hygiene", "perf_summary", "wifi", "netadapter", "dhcp", "crash", "topproc", "appperf", "drverr", "gpu", "perfevent"]


def presence(con, table: str, prefix_rank_col: str) -> tuple:
    """Prevalence of each rank (top-100 name flags) per PC type, PC-weeks of the four weeks before the Saturdays W22, W27, W32, W36."""
    wk = ", ".join(f"'{w}'" for w in PRESENCE_WEEKS)
    f = C.ROOT / "data" / "features" / "backfill_vpn2_tables" / "apps_presence.parquet"
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE ap AS
    SELECT c.cls AS klass, list_filter(list_transform(string_split(p.ranks, ','), x -> try_cast(trim(x) AS INTEGER)), x -> x IS NOT NULL AND x BETWEEN 1 AND 100) AS rk
    FROM read_parquet('{f}') p JOIN cls c ON c.pc_key = p.pc_key WHERE p.week IN ({wk}) AND c.cls IN ('ALL PCs', 'Windows', 'Mac', 'VM')""")
    s = con.execute("SELECT klass AS ptype, count(*) AS pc_weeks_with_a_row, avg(len(rk)) AS mean_names_present_of_100, median(len(rk)) AS median_names_present, "
                    "count(*) FILTER (WHERE len(rk) < 10) AS pc_weeks_under_10_names FROM ap GROUP BY 1 ORDER BY 1").df()
    r = con.execute("SELECT klass, r AS rank, count(*) AS n FROM (SELECT klass, unnest(rk) AS r FROM ap) GROUP BY ALL").df()
    tot = s.set_index("ptype")["pc_weeks_with_a_row"]
    r["share"] = r["n"] / r["klass"].map(tot)
    piv = r.pivot(index="rank", columns="klass", values="share").reindex(range(1, 101)).fillna(0.0).reset_index()
    return s, piv


def registry_fill(con) -> pd.DataFrame:
    rows = []
    for field in ("model", "manufacturer", "chassis_type", "operating_system", "device_role_type", "country", "first_day"):
        ok = f"{field} IS NOT NULL" if field == "first_day" else C.usable_text(field)
        for g in TYPES:
            r = con.execute(f"SELECT count(*), count(*) FILTER (WHERE {ok}), count(DISTINCT {field}) FILTER (WHERE {ok}) FROM cls WHERE cls = '{g}'").fetchone()
            rows.append({"field": field, "ptype": g, "pcs": int(r[0]), "usable": int(r[1]), "share": round(r[1] / r[0], 4), "distinct_values": int(r[2])})
    return pd.DataFrame(rows)


def main() -> None:
    C.guard("start p7")
    it = pd.read_csv(C.FRAME_DIR / "gap1" / "inputs_table.csv")
    fill = pd.read_csv(C.OUT / "p1_tables_fill.csv")
    win = pd.read_csv(C.OUT / "p1_tables_windows.csv")
    ix = pd.read_csv(C.OUT / "p1_tables_index.csv")
    lab2tid = dict(zip(ix["label"], ix["table_id"]))
    lab2tid["D3 system events"] = "system_events"
    con = C.connect(memory="8GB", threads=6)
    C.make_classes(con)
    pres_sum, pres_ranks = presence(con, "apps_presence", "ranks")
    reg = registry_fill(con)
    con.close()
    C.write_csv(pres_sum, "p7_presence_apps_summary.csv")
    C.write_csv(pres_ranks, "p7_presence_apps_ranks.csv")
    C.write_csv(reg, "p7_registry_fields.csv")

    cov = pd.read_csv(C.OUT / "p1_tables_coverage.csv")
    covshare = {(a, b): c for a, b, c in zip(cov["klass"], cov["table_id"], cov["share_1plus_days_mean"])}
    win["share"] = win[WK].mean(axis=1)
    stat = {}
    for k in TYPES:
        f = fill[fill["klass"] == k].set_index(["table_id", "column"])
        w = win[win["klass"] == k].set_index(["table_id", "column"])["share"]
        stat[k] = f.join(w, how="left")

    tid = []
    for g, st, inp in zip(it["group"], it["source_table"], it["input"]):
        if g == "CORE":
            t = "telemetry"
        elif st in lab2tid:
            t = lab2tid[st]
        elif st == "driver and application change counts":
            t = "apps_changes" if inp.startswith("hc_apps") else "drivers_changes"
        elif st == "driver and application presence flags":
            t = "apps_presence" if inp.startswith("pr_apps") else "drivers_presence"
        elif g == "PROFILE":
            t = "profile (registry + device table)"
        elif g == "HISTORY":
            t = "history (P tickets)"
        else:
            t = "?"
        tid.append(t)
    it["family"] = tid
    assert "?" not in set(tid), "unmapped input"
    ranks = pres_ranks.set_index("rank")

    def lookup(k, t, col, field):
        try:
            return stat[k].loc[(t, col), field]
        except KeyError:
            return np.nan

    rows = []
    for r in it.itertuples(index=False):
        d = {"input": r.input, "group": r.group, "family": r.family, "source_column": r.source_column, "summary": r.summary, "frame_decision": r.decision, "frame_reason": r.reason}
        for k in TYPES:
            status, share = None, np.nan
            if r.family in DAY_FAMILIES:
                col = r.source_column
                share = lookup(k, r.family, col, "share")
                weeks = lookup(k, r.family, col, "weeks_with_values_W16_W36")
                f_ = lookup(k, r.family, col, "fill")
                if np.isnan(share):
                    status = "not available"
                elif not (f_ > 0):
                    status = "not available"
                elif share < MIN_SHARE:
                    status = "not available"
                elif weeks < 21:
                    status = "starts late"
                else:
                    status = "available"
            elif r.family in ("apps_changes", "drivers_changes", "drivers_presence"):
                tb = {"apps_changes": "apps_changes", "drivers_changes": "drivers_changes_s1", "drivers_presence": "drivers_presence_s1"}[r.family]
                share = covshare.get((k, tb), np.nan)
                status = "available" if share >= MIN_SHARE else "not available"
            elif r.family == "apps_presence":
                rk = int(r.source_column.split("__r")[1])
                share = float(ranks.loc[rk, k]) if k in ranks.columns else np.nan
                status = "not available" if share == 0 else "near-constant" if share < 0.01 else "available"
            elif r.family.startswith("profile"):
                if r.input.startswith("pf_role__") and k in ("Mac",):
                    status = "not available"
                elif r.input == "pf_store_pc" and k in ("Mac",):
                    status = "not available"
                elif r.input.startswith(RECODE_PREFIX) and k != "Windows":
                    status = "recode" if k != "ALL PCs" else "available"
                else:
                    status = "available"
            elif r.family.startswith("history"):
                status = "available"
            d[f"status {k}"] = status
            d[f"share {k}"] = share
        rows.append(d)
    det = pd.DataFrame(rows)
    C.write_csv(det, "p7_inputs_detail.csv")

    # a dropped input can come back for another type only if the Windows frame dropped it for emptiness (over 90% empty, source starting late); constant and exact-copy inputs stay dropped
    det["dropped_for_emptiness"] = (det["frame_decision"] == "dropped") & ~det["frame_reason"].fillna("").str.contains("exact copy|constant")
    order = DAY_FAMILIES + ["apps_changes", "drivers_changes", "apps_presence", "drivers_presence", "profile (registry + device table)", "history (P tickets)"]
    out, outg = [], []
    for fm in order:
        d = det[det["family"] == fm]
        kept, dropped = d[d["frame_decision"] == "kept"], d[d["frame_decision"] == "dropped"]
        for k in TYPES:
            st = d[f"status {k}"]
            out.append({"group": d["group"].iloc[0], "family": fm, "ptype": k, "candidate_inputs": len(d), "frame_kept": len(kept), "frame_dropped": len(dropped),
                        "kept_available": int((kept[f"status {k}"] == "available").sum()), "kept_recode": int((kept[f"status {k}"] == "recode").sum()), "kept_starts_late": int((kept[f"status {k}"] == "starts late").sum()),
                        "kept_near_constant": int((kept[f"status {k}"] == "near-constant").sum()), "kept_not_available": int((kept[f"status {k}"] == "not available").sum()),
                        "dropped_for_emptiness": int(dropped["dropped_for_emptiness"].sum()), "dropped_for_emptiness_but_available_here": int((dropped[dropped["dropped_for_emptiness"]][f"status {k}"] == "available").sum())})
    F = pd.DataFrame(out)
    C.write_csv(F, "p7_inputs_by_family_and_type.csv")
    for g, d in det.groupby("group"):
        kept, dropped = d[d["frame_decision"] == "kept"], d[d["frame_decision"] == "dropped"]
        for k in TYPES:
            outg.append({"group": g, "ptype": k, "candidate_inputs": len(d), "frame_kept": len(kept), "frame_dropped": len(dropped), "kept_available": int((kept[f"status {k}"] == "available").sum()),
                         "kept_recode": int((kept[f"status {k}"] == "recode").sum()), "kept_starts_late": int((kept[f"status {k}"] == "starts late").sum()), "kept_near_constant": int((kept[f"status {k}"] == "near-constant").sum()),
                         "kept_not_available": int((kept[f"status {k}"] == "not available").sum()), "dropped_for_emptiness": int(dropped["dropped_for_emptiness"].sum()),
                         "dropped_for_emptiness_but_available_here": int((dropped[dropped["dropped_for_emptiness"]][f"status {k}"] == "available").sum())})
    G = pd.DataFrame(outg)
    tot = G.groupby("ptype")[["candidate_inputs", "frame_kept", "frame_dropped", "kept_available", "kept_recode", "kept_starts_late", "kept_near_constant", "kept_not_available", "dropped_for_emptiness", "dropped_for_emptiness_but_available_here"]].sum().reset_index()
    tot.insert(0, "group", "ALL GROUPS")
    C.write_csv(pd.concat([G, tot], ignore_index=True), "p7_inputs_by_group_and_type.csv")
    # dropped inputs by frame reason (first words) and whether another type could use them
    dr = det[det["frame_decision"] == "dropped"].copy()
    dr["frame_reason_short"] = dr["frame_reason"].fillna("").str.replace(r"\d+(\.\d+)?%?", "#", regex=True).str[:70]
    rr = dr.groupby(["group", "frame_reason_short"]).agg(dropped=("input", "size"), **{f"available_{k.replace(' ', '_')}": (f"status {k}", lambda s: int((s == "available").sum())) for k in TYPES}).reset_index()
    C.write_csv(rr, "p7_dropped_inputs_by_reason.csv")
    # across the three work types: how many of Windows / Mac / VM can fill each kept input (the pooled 'ALL PCs' column mostly follows Windows, the largest type)
    kept = det[det["frame_decision"] == "kept"].copy()
    kept["n_types_available"] = sum((kept[f"status {k}"] == "available").astype(int) for k in ["Windows", "Mac", "VM"])
    kept["n_types_usable_after_recode"] = sum(kept[f"status {k}"].isin(["available", "recode"]).astype(int) for k in ["Windows", "Mac", "VM"])
    x = kept.groupby(["group", "family"]).agg(kept_inputs=("input", "size"), available_in_all_3_types=("n_types_available", lambda v: int((v == 3).sum())), available_in_2_types=("n_types_available", lambda v: int((v == 2).sum())),
                                              available_in_1_type=("n_types_available", lambda v: int((v == 1).sum())), available_in_no_type=("n_types_available", lambda v: int((v == 0).sum())),
                                              usable_in_all_3_after_recode=("n_types_usable_after_recode", lambda v: int((v == 3).sum()))).reset_index()
    tot = x[["kept_inputs", "available_in_all_3_types", "available_in_2_types", "available_in_1_type", "available_in_no_type", "usable_in_all_3_after_recode"]].sum()
    x = pd.concat([x, pd.DataFrame([{"group": "ALL GROUPS", "family": "(all)", **tot.to_dict()}])], ignore_index=True)
    C.write_csv(x, "p7_inputs_across_types.csv")
    C.log(f"inputs {len(det)}; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
