#!/usr/bin/env python3
"""Prompt 11f step 4: account for every one of the 385,652 fleet PCs (the fleet_uniform PC list: every host with core
telemetry 27 Jul - 21 Oct), plus the PCs outside it that the registry holds (retired).

Each fleet-list host (short host name, as the list stores it) is placed in exactly one group:
  * registry PCs (data/fleet/pcs.parquet, built from device_daily_detail W31-W39): the registry's exclusion group
    (in = Windows desktop / laptop of a store chassis type; Mac; virtual machine; other chassis; OS unknown;
    ambiguous), with the 'in' group split by chassis type and role;
  * fleet-list hosts with no registry row: performance rows only (no device_daily_detail days in the list), or
    device rows only after 27 Sep (no row in the raw device_daily_detail W31-W39 files), or other.
Device-health tickets per group: v5 labels, tickets opened 1 Jun - 27 Sep (W23-W39 week files), linked by the fleet
rule (full name, short name, serial, text name) for registry PCs; for hosts without a registry row, tickets whose CI
short name equals the host. W40-W43 files are never read (the W31-W39 raw names decide 'only after 27 Sep').
Writes runs/2026-10-24_11f/step4_population.csv / .json and results rows.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11f_common as P  # noqa: E402

RUN = P.RUN


def main():
    tm = P.Timer("11f step 4 population")
    fl = pd.read_csv(ROOT / "data/raw/orion/_pulls/2026-10-23/pc_lists/fleet_uniform/fleet_pcs.csv.gz")
    fl["host"] = fl["host"].astype(str).str.lower().str.strip()
    reg = P.registry()
    t = P.tickets()
    lk = t[t["link"].isin(P.V6_LINKS) & t["pc_key"].notna()]
    dh_pc = lk[lk["dh_v5"]].groupby("pc_key").size()
    tk_pc = lk.groupby("pc_key").size()
    # registry rows on the fleet list (short host); several full names can share one short host
    rr = reg[reg["exclusion"] != "retired"].copy()
    rr["dh"] = rr["pc_key"].map(dh_pc).fillna(0).astype(int)
    rr["tickets"] = rr["pc_key"].map(tk_pc).fillna(0).astype(int)
    order = {"in": 0, "Mac": 1, "virtual machine": 2, "chassis type not among store PCs": 3, "not Windows": 4,
             "ambiguous name (case variants with disjoint serials)": 5}
    rr["o"] = rr["exclusion"].map(order)
    per_host = rr.sort_values("o").groupby("host").agg(exclusion=("exclusion", "first"), names=("pc_key", "size"),
                                                       chassis_reg=("chassis_type", "first"), os=("operating_system", "first"),
                                                       role_reg=("device_role_type", "first") if "device_role_type" in rr else ("host", "first"),
                                                       dh=("dh", "sum"), tickets=("tickets", "sum"))
    m = fl.merge(per_host, left_on="host", right_index=True, how="left")
    # hosts without a registry row: why
    con = P.duck()
    names = []
    for w in range(31, 40):
        f = ROOT / f"data/raw/orion/device_daily_detail/2026-W{w:02d}/fleet_uniform.jsonl.gz"
        names.append(con.execute(f"SELECT DISTINCT lower(split_part(trim(computer_name), '.', 1)) AS host FROM read_json('{f}', "
                                 "format='newline_delimited', columns={'computer_name': 'VARCHAR'}, ignore_errors=true) "
                                 "WHERE computer_name IS NOT NULL AND trim(computer_name) != ''").df())
    con.close()
    seen = set(pd.concat(names)["host"])
    no = m["exclusion"].isna()
    dd0 = m["dd_days"].fillna(0) == 0
    m.loc[no & dd0, "exclusion"] = "not in registry: performance rows only (no device-detail day)"
    m.loc[no & ~dd0 & ~m["host"].isin(seen), "exclusion"] = "not in registry: device rows only after 27 Sep (new PC)"
    m.loc[no & ~dd0 & m["host"].isin(seen), "exclusion"] = "not in registry: other"
    # tickets of hosts without a registry row: CI short name = host
    ci = t["cmdb_ci"].str.lower().str.strip().str.split(".").str[0]
    nr = set(m.loc[no, "host"])
    sel = t[ci.isin(nr)]
    ci_s = ci[ci.isin(nr)]
    dh_h = sel[sel["dh_v5"]].groupby(ci_s[sel["dh_v5"]]).size()
    tk_h = sel.groupby(ci_s).size()
    m.loc[no, "dh"] = m.loc[no, "host"].map(dh_h).fillna(0).astype(int)
    m.loc[no, "tickets"] = m.loc[no, "host"].map(tk_h).fillna(0).astype(int)
    m["chassis"] = m["chassis_type"].astype(str)
    # chassis family on the fleet list
    def fam(c):
        c = str(c)
        if c.startswith("Mac") or c.startswith("iMac"):
            return "Mac model"
        if c in ("Desktop", "Notebook", "Convertible", "Mini PC", "All-in-One", "Mini Tower", "Space Saving", "Laptop", "Lunch Box"):
            return c
        if c == "Virtual":
            return "Virtual"
        if c.startswith("TSE-Error") or c in ("[no results]", "", "nan"):
            return "sensor error / empty"
        return "other chassis: " + c
    m["chassis_family"] = m["chassis"].map(fam)
    groups = m.groupby("exclusion").agg(pcs=("host", "size"), linked_tickets=("tickets", "sum"), device_health_tickets=("dh", "sum"),
                                        pcs_with_device_health=("dh", lambda s: int((s > 0).sum())),
                                        top_chassis=("chassis", lambda s: s.value_counts().head(4).to_dict()),
                                        top_role=("role", lambda s: s.astype(str).value_counts().head(3).to_dict()))
    groups = groups.sort_values("pcs", ascending=False)
    ins = m[m["exclusion"] == "in"]
    by_ch = ins.groupby("chassis_family").agg(pcs=("host", "size"), device_health_tickets=("dh", "sum")).sort_values("pcs", ascending=False)
    by_role = ins.groupby(ins["role"].astype(str)).agg(pcs=("host", "size"), device_health_tickets=("dh", "sum")).sort_values("pcs", ascending=False)
    fam_all = m.groupby("chassis_family").agg(pcs=("host", "size"), device_health_tickets=("dh", "sum")).sort_values("pcs", ascending=False)
    cross = pd.crosstab(m["chassis_family"], m["exclusion"])
    ret = reg[reg["exclusion"] == "retired"]
    ret_dh = int(ret["pc_key"].map(dh_pc).fillna(0).sum())
    allr = pd.read_csv(ROOT / "data/incoming/retired_pcs/all_retired_hosts.csv.gz")
    allr["host"] = allr["host"].astype(str).str.lower().str.strip()
    rnot = allr[~allr["host"].isin(set(reg["host"]))]
    r_vm = rnot[rnot["is_virtual"].astype(str) == "Yes"]
    r_mac = rnot[rnot["operating_system"].astype(str).str.lower().str.contains("mac")]
    ci_all = ci.isin(set(rnot["host"]))
    rnot_dh = int((ci_all & t["dh_v5"]).sum())
    res = {"prompt": "Prompt 11f", "fleet_list_hosts": int(len(fl)), "hosts_in_registry": int((~no).sum()),
           "hosts_with_several_registry_names": int((m["names"] > 1).sum()),
           "groups": groups.reset_index().to_dict("records"),
           "in_by_chassis": by_ch.reset_index().to_dict("records"), "in_by_role": by_role.reset_index().to_dict("records"),
           "fleet_list_by_chassis_family": fam_all.reset_index().to_dict("records"),
           "chassis_family_x_group": cross.to_dict(),
           "outside_the_fleet_list": {
               "retired Windows desktops / laptops (in the population)": {"pcs": int(len(ret)), "device_health_tickets": ret_dh},
               "retired, not in the registry (Prompt D pulled the Mac / other readings, not built into the store)":
                   {"pcs": int(len(rnot)), "virtual": int(len(r_vm)), "mac": int(len(r_mac)),
                    "device_health_tickets_naming_them": rnot_dh}},
           "check_sum": int(groups["pcs"].sum())}
    m.drop(columns=["o"], errors="ignore").to_csv(RUN / "step4_population_hosts.csv.gz", index=False)
    groups.reset_index().to_csv(RUN / "step4_population.csv", index=False)
    P.save("step4_population", res)
    rows = []
    for _, r in groups.reset_index().iterrows():
        for k in ("pcs", "linked_tickets", "device_health_tickets", "pcs_with_device_health"):
            rows.append(P.row("11f step 4 population", "fleet-list PCs per group (385,652)", r["exclusion"], "1 Jun - 27 Sep", k,
                              int(r[k]), "measured", "runs/2026-10-24_11f/step4_population.json", pop="fleet list 385,652"))
    for _, r in by_ch.reset_index().iterrows():
        rows.append(P.row("11f step 4 population", "population (in) PCs per chassis", r["chassis_family"], "1 Jun - 27 Sep", "pcs",
                          int(r["pcs"]), "measured", "runs/2026-10-24_11f/step4_population.json", pop="fleet list 385,652"))
        rows.append(P.row("11f step 4 population", "population (in) PCs per chassis", r["chassis_family"], "1 Jun - 27 Sep",
                          "device_health_tickets", int(r["device_health_tickets"]), "measured",
                          "runs/2026-10-24_11f/step4_population.json", pop="fleet list 385,652"))
    for k, v in res["outside_the_fleet_list"].items():
        for kk, vv in v.items():
            rows.append(P.row("11f step 4 population", "PCs outside the fleet list", k, "1 Feb - 26 Jul", kk, vv, "measured",
                              "runs/2026-10-24_11f/step4_population.json", pop="retired hosts"))
    P.add_rows(rows)
    print(groups.to_string())
    print(by_ch.to_string())
    print(by_role.to_string())
    print(fam_all.to_string())
    print(json.dumps(res["outside_the_fleet_list"], indent=1), res["check_sum"], res["hosts_with_several_registry_names"])
    tm.done({"groups": len(groups)})


if __name__ == "__main__":
    main()
