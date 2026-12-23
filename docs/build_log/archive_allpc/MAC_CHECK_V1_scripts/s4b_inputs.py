"""MAC_CHECK_V1, step 4b: which of the frame_v3b inputs could be filled for Macs, family by family (item 4). Read only, nothing is built or fitted.

For every one of the 1,114 candidate inputs of frame_v3b (results/frame_v3b/frame/gap1/inputs_table.csv; 924 kept for Windows) the source column is looked up in the fill and window tables of step 2
(reports/mac_check_v1/tables_frame_*.csv) and the frame's own input rules are applied to the Mac figures as far as counts allow:
  - not more than 90% empty (share of eligible Mac PCs with a value in the 43-day window, mean of the Saturdays W22, W27, W32, W36 must be 10% or more);
  - the source has a value in every week W16-W36 (21 weeks);
  - the source has some value at all (constant and exact-copy rules cannot be tested without building the frame: the count is an upper bound).
PROFILE one-hot columns list Windows models, manufacturers, chassis and Windows versions: they must be re-coded for Macs ('recode'); the device-role one-hots cannot (the role is empty for every Mac: 'not available'). PRESENCE application flags are the 100 most common
application names: the Mac prevalence of each rank is measured here (a flag that is almost never 1 on a Mac carries nothing). Counts and shares only; no name, key or ticket is written.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s4b_inputs.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd

import common as C

WK = ["window_value_share_W22", "window_value_share_W27", "window_value_share_W32", "window_value_share_W36"]
MIN_SHARE = 0.10
PRESENCE_WEEKS = ["2026-W21", "2026-W26", "2026-W31", "2026-W35"]        # the week before the Saturdays W22, W27, W32, W36 (last full ISO week before the window end)
RECODE_PREFIX = ("pf_model__", "pf_mfr__", "pf_chassis__", "pf_role__", "pf_os__")


def presence_prevalence(con) -> tuple:
    """Application presence flags (top-100 names) of Macs against Windows PCs: PC-weeks, mean number of the 100 names present, share of PC-weeks with none, prevalence of each rank."""
    f = C.FEAT / "backfill_vpn2_tables" / "apps_presence.parquet"
    wk = ", ".join(f"'{w}'" for w in PRESENCE_WEEKS)
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE ap AS
    SELECT c.cls AS klass, list_filter(list_transform(string_split(p.ranks, ','), x -> try_cast(trim(x) AS INTEGER)), x -> x IS NOT NULL AND x BETWEEN 1 AND 100) AS rk
    FROM read_parquet('{f}') p JOIN cls c ON c.pc_key = p.pc_key WHERE p.week IN ({wk}) AND c.cls IN ('Mac', 'Windows')""")
    s = con.execute("SELECT klass, count(*) AS pc_weeks_with_a_row, avg(len(rk)) AS mean_names_present_of_100, count(*) FILTER (WHERE len(rk) = 0) AS pc_weeks_with_none, "
                    "count(*) FILTER (WHERE len(rk) < 10) AS pc_weeks_under_10_names, median(len(rk)) AS median_names_present FROM ap GROUP BY 1 ORDER BY 1").df()
    r = con.execute("SELECT klass, r AS rank, count(*) AS n FROM (SELECT klass, unnest(rk) AS r FROM ap) GROUP BY ALL").df()
    tot = s.set_index("klass")["pc_weeks_with_a_row"]
    r["share"] = r["n"] / r["klass"].map(tot)
    piv = r.pivot(index="rank", columns="klass", values="share").reindex(range(1, 101)).fillna(0.0)
    piv = piv.rename(columns={"Mac": "mac_share_of_pc_weeks", "Windows": "windows_share_of_pc_weeks"}).reset_index()
    rows = []
    for k, col in (("Mac", "mac_share_of_pc_weeks"), ("Windows", "windows_share_of_pc_weeks")):
        v = piv[col]
        d = s[s["klass"] == k].iloc[0].to_dict()
        d.update({"names_with_some_presence": int((v > 0).sum()), "names_present_in_1pct_or_more": int((v >= 0.01).sum()), "names_present_in_5pct_or_more": int((v >= 0.05).sum()),
                  "names_present_in_50pct_or_more": int((v >= 0.5).sum()), "names_present_in_over_99pct": int((v > 0.99).sum()), "names_never_present": int((v == 0).sum())})
        rows.append(d)
    summ = pd.DataFrame(rows).rename(columns={"klass": "class"})
    return summ, piv


def registry_fill(con) -> pd.DataFrame:
    """Share of registry PCs with a usable value in the fields PROFILE one-hots are made from, active Macs against active Windows PCs."""
    rows = []
    for field in ("model", "manufacturer", "chassis_type", "operating_system", "device_role_type", "country", "first_day"):
        for group in ("Mac active", "Mac retired", "Windows active", "Windows retired"):
            if field == "first_day":
                ok = f"{field} IS NOT NULL"
            else:
                ok = C.usable_text(field)
            r = con.execute(f"SELECT count(*), count(*) FILTER (WHERE {ok}), count(DISTINCT {field}) FILTER (WHERE {ok}) FROM cls WHERE cls4 = '{group}'").fetchone()
            rows.append({"field": field, "group": group, "pcs": int(r[0]), "usable": int(r[1]), "share": round(r[1] / r[0], 4), "distinct_values": int(r[2])})
    return pd.DataFrame(rows)


def main() -> None:
    C.guard("start s4b")
    t0 = time.time()
    it = pd.read_csv(C.FRAME_DIR / "gap1" / "inputs_table.csv")
    fill = pd.read_csv(C.OUT / "tables_frame_fill.csv")
    win = pd.read_csv(C.OUT / "tables_frame_windows.csv")
    ix = pd.read_csv(C.OUT / "tables_frame_index.csv")
    lab2tid = dict(zip(ix["label"], ix["table_id"]))
    lab2tid["D3 system events"] = "system_events"

    con = C.connect(memory="8GB", threads=6)
    C.make_classes(con)
    pres_sum, pres_ranks = presence_prevalence(con)
    reg = registry_fill(con)
    con.close()
    C.write_csv(pres_sum, "readiness_presence_apps.csv")
    C.write_csv(pres_ranks, "readiness_presence_apps_ranks.csv")
    C.write_csv(reg, "readiness_registry_fields.csv")
    C.log(f"presence: {pres_sum.to_dict('records')}")

    win["share"] = win[WK].mean(axis=1)
    stat = {}
    for k in ("Mac", "Windows"):
        f = fill[fill["klass"] == k].set_index(["table_id", "column"])
        w = win[win["klass"] == k].set_index(["table_id", "column"])["share"]
        stat[k] = f.join(w, how="left")

    # ---------------------------------------------------------------- map every input to its source table
    tid, fam = [], []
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

    def lookup(k: str, t: str, col: str, field: str):
        try:
            return stat[k].loc[(t, col), field]
        except KeyError:
            return np.nan

    rows = []
    n_missing = 0
    ranks = pres_ranks.set_index("rank")
    for r in it.itertuples(index=False):
        d = {"input": r.input, "group": r.group, "family": r.family, "source_column": r.source_column, "summary": r.summary, "windows_decision": r.decision}
        status, why = None, ""
        if r.family in ("telemetry", "events", "system_events", "battery", "hygiene", "perf_summary", "wifi", "netadapter", "dhcp", "crash", "topproc", "appperf", "drverr", "gpu", "perfevent"):
            col = r.source_column
            share = lookup("Mac", r.family, col, "share")
            weeks = lookup("Mac", r.family, col, "weeks_with_values_W16_W36")
            f_ = lookup("Mac", r.family, col, "fill")
            rows_ = lookup("Mac", r.family, col, "rows_W22_W36")
            d.update({"mac_window_share": share, "mac_fill": f_, "mac_weeks_with_values": weeks, "mac_rows": rows_,
                      "windows_window_share": lookup("Windows", r.family, col, "share"), "windows_fill": lookup("Windows", r.family, col, "fill")})
            if np.isnan(share):
                n_missing += 1
                status, why = "not available", "column not found in the step 2 tables"
            elif not (f_ > 0):
                status, why = "not available", "no value in any Mac row"
            elif share < MIN_SHARE:
                status, why = "not available", f"over 90% empty ({100 * share:.1f}% of eligible Mac PCs have a value in the window)"
            elif weeks < 21:
                status, why = "not available", f"the source has a value in only {int(weeks)} of the 21 weeks W16-W36"
            else:
                status = "available"
        elif r.family == "apps_changes":
            status, why = "available", "change days exist for Mac PCs (86% of eligible Macs have 7 or more days of coverage)"
        elif r.family == "drivers_changes":
            status, why = "not available", "no driver tables for Macs"
        elif r.family == "drivers_presence":
            status, why = "not available", "no driver tables for Macs"
        elif r.family == "apps_presence":
            k = int(r.source_column.split("__r")[1])
            share = float(ranks.loc[k, "mac_share_of_pc_weeks"])
            d.update({"mac_window_share": share, "windows_window_share": float(ranks.loc[k, "windows_share_of_pc_weeks"])})
            if share == 0:
                status, why = "not available", "name never present on a Mac"
            elif share < 0.01:
                status, why = "near-constant", f"present on {100 * share:.2f}% of Mac PC-weeks (almost constant)"
            else:
                status = "available"
                why = f"present on {100 * share:.1f}% of Mac PC-weeks"
        elif r.family.startswith("profile"):
            if r.input.startswith("pf_role__"):
                status, why = "not available", "device role is empty for every Mac (registry and device table): the role columns would be constant"
            elif r.input.startswith(RECODE_PREFIX):
                status, why = "recode", "one-hot of Windows values: new columns from the Mac values of the registry"
            elif r.input in ("pf_first_seen_days", "pf_ram_gb"):
                status, why = "available", "D3 device table: first_seen_days_ago and os_available_ram_gb are filled for Macs"
            elif r.input == "pf_store_pc":
                status, why = "not available", "provisioning_role is empty for Macs"
            elif r.input == "pf_has_battery_reading":
                status, why = "available", "battery table has Mac rows"
            else:
                status, why = "recode", "profile column"
        elif r.family.startswith("history"):
            status, why = "available", "P tickets exist for Mac PCs (the same linking)"
        d["mac_status"], d["mac_reason"] = status, why
        rows.append(d)
    det = pd.DataFrame(rows)
    C.log(f"inputs not found in the step 2 tables: {n_missing}")
    C.write_csv(det, "readiness_inputs_detail.csv")

    # ---------------------------------------------------------------- by family
    order = ["telemetry", "events", "system_events", "battery", "hygiene", "perf_summary", "wifi", "netadapter", "dhcp", "crash", "topproc", "appperf", "drverr", "gpu", "perfevent", "apps_changes", "drivers_changes",
             "apps_presence", "drivers_presence", "profile (registry + device table)", "history (P tickets)"]
    out = []
    for fm in order:
        d = det[det["family"] == fm]
        k = d[d["windows_decision"] == "kept"]
        rec = {"group": d["group"].iloc[0], "family": fm, "candidate_inputs": int(len(d)), "windows_kept": int(len(k)), "windows_dropped": int((d["windows_decision"] == "dropped").sum()),
               "mac_available_of_candidates": int((d["mac_status"] == "available").sum()), "mac_available_of_windows_kept": int((k["mac_status"] == "available").sum()),
               "mac_recode": int((d["mac_status"] == "recode").sum()), "mac_near_constant": int((d["mac_status"] == "near-constant").sum()), "mac_not_available": int((d["mac_status"] == "not available").sum()),
               "share_of_windows_kept_available_for_macs": round(float((k["mac_status"] == "available").mean()), 3) if len(k) else np.nan}
        reasons = d[d["mac_status"] == "not available"]["mac_reason"].str.replace(r"\(.*\)", "", regex=True).str.replace(r"only \d+ of", "only some of", regex=True).value_counts()
        rec["main_reason_not_available"] = reasons.index[0] if len(reasons) else ""
        out.append(rec)
    fam_df = pd.DataFrame(out)
    tot = {"group": "ALL", "family": "all inputs", **{c: int(fam_df[c].sum()) for c in ["candidate_inputs", "windows_kept", "windows_dropped", "mac_available_of_candidates", "mac_available_of_windows_kept", "mac_recode", "mac_near_constant", "mac_not_available"]},
           "share_of_windows_kept_available_for_macs": round(float(fam_df["mac_available_of_windows_kept"].sum() / fam_df["windows_kept"].sum()), 3), "main_reason_not_available": ""}
    fam_df = pd.concat([fam_df, pd.DataFrame([tot])], ignore_index=True)
    C.write_csv(fam_df, "readiness_inputs_by_family.csv")
    grows = []
    for gname, d in det.groupby("group", sort=False):
        kept = d["windows_decision"] == "kept"
        grows.append({"group": gname, "candidate_inputs": int(len(d)), "windows_kept": int(kept.sum()), "mac_available_of_windows_kept": int((kept & (d["mac_status"] == "available")).sum()),
                      "mac_recode_of_windows_kept": int((kept & (d["mac_status"] == "recode")).sum()), "mac_near_constant_of_windows_kept": int((kept & (d["mac_status"] == "near-constant")).sum()),
                      "mac_not_available_of_windows_kept": int((kept & (d["mac_status"] == "not available")).sum())})
    C.write_csv(pd.DataFrame(grows), "readiness_inputs_by_group.csv")

    # how well does the rule proxy reproduce the Windows decision? (same lookup on the Windows figures)
    chk = []
    w_ok = []
    for r in it.itertuples(index=False):
        if r.family in order[:15]:
            share = lookup("Windows", r.family, r.source_column, "share")
            weeks = lookup("Windows", r.family, r.source_column, "weeks_with_values_W16_W36")
            f_ = lookup("Windows", r.family, r.source_column, "fill")
            w_ok.append((r.decision, bool((not np.isnan(share)) and f_ > 0 and share >= MIN_SHARE and weeks >= 21)))
    wk = pd.DataFrame(w_ok, columns=["decision", "proxy_pass"])
    ct = wk.groupby(["decision", "proxy_pass"]).size().unstack(fill_value=0)
    chk.append({"check": "Windows kept inputs (reading families) that the same proxy passes on Windows figures", "this_run": int(ct.loc["kept", True]) if True in ct.columns else 0, "of": int(ct.loc["kept"].sum())})
    chk.append({"check": "Windows dropped inputs (reading families) that the proxy would also drop", "this_run": int(ct.loc["dropped", False]) if False in ct.columns else 0, "of": int(ct.loc["dropped"].sum())})
    C.write_csv(pd.DataFrame(chk), "readiness_inputs_proxy_check.csv")
    for c in chk:
        C.log(f"proxy check: {c}")
    C.log(f"done in {time.time() - t0:.0f} s; free disk {C.free_text()}")


if __name__ == "__main__":
    main()
