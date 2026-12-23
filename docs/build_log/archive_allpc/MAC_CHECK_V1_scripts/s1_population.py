"""MAC_CHECK_V1, step 1: the population (item 1). One process, read only.

Registry Macs (active, retired) next to Windows PCs: how they are identified (operating system, manufacturer, model, chassis), how many send readings, how many are linked to tickets by
each linking rule (full name, text name, short name, serial). Writes aggregate CSV files to reports/mac_check_v1/. No identifier is printed or written.

Run: .venv/bin/python -I docs/build_log/MAC_CHECK_V1_scripts/s1_population.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

import common as C


def main() -> None:
    C.guard("start s1")
    con = C.connect(memory="12GB", threads=8)
    C.make_classes(con)
    C.log("registry classes ready")
    C.telemetry_counts(con)
    C.log("telemetry day counts ready")
    eligible_any = " OR ".join(f"t.c{w} >= {C.MIN_DAYS}" for w in range(C.FIRST_WEEK, C.LAST_WEEK + 1))

    # ---------------------------------------------------------------- 1. registry groups
    g = con.execute(f"""
    SELECT c.cls AS klass, c.cls4 AS group_, c.exclusion, count(*) AS pcs,
           count(*) FILTER (WHERE c.n_serials > 0) AS with_serial, count(*) FILTER (WHERE c.model IS NOT NULL) AS with_model,
           count(*) FILTER (WHERE c.manufacturer IS NOT NULL) AS with_manufacturer, count(*) FILTER (WHERE c.operating_system IS NOT NULL) AS with_os,
           count(*) FILTER (WHERE c.chassis_type IS NOT NULL) AS with_chassis,
           count(*) FILTER (WHERE t.n_win > 0) AS reading_days_in_windows, count(*) FILTER (WHERE t.n_period > 0) AS reading_days_in_W22_W36,
           count(*) FILTER (WHERE {eligible_any}) AS eligible_at_some_saturday
    FROM cls c LEFT JOIN tel_cnt t USING (pc_key) GROUP BY ALL ORDER BY pcs DESC""").df()
    g = g.rename(columns={"group_": "group", "klass": "class"})
    g["never_7_days"] = g["pcs"] - g["eligible_at_some_saturday"]
    g["no_reading_at_all"] = g["pcs"] - g["reading_days_in_windows"]
    g["share_never_7_days"] = (g["never_7_days"] / g["pcs"]).round(4)
    C.write_csv(g, "pop_registry_groups.csv")
    C.log("registry groups written")

    # ---------------------------------------------------------------- 2. how Macs are identified
    rows = []

    def add(signal, group, value, n):
        rows.append({"signal": signal, "group": group, "value": value, "pcs": int(n)})

    for grp in ("Mac active", "Mac retired"):
        for col, name in (("operating_system", "operating system"), ("manufacturer", "manufacturer"), ("chassis_type", "chassis type")):
            d = con.execute(f"SELECT coalesce({col}, '(none)') AS v, count(*) AS n FROM cls WHERE cls4 = '{grp}' GROUP BY 1 ORDER BY n DESC").df()
            small = int(d.loc[d["n"] < 5, "n"].sum())
            for v, n in zip(d["v"], d["n"]):
                if n >= 5:
                    add(name, grp, v, n)
            if small:
                add(name, grp, "(values with fewer than 5 PCs)", small)
    d = con.execute("SELECT coalesce(model, '(none)') AS v, count(*) AS n FROM cls WHERE cls4 = 'Mac active' GROUP BY 1 ORDER BY n DESC").df()
    for v, n in zip(d["v"], d["n"]):
        if n >= 5:
            add("model", "Mac active", v, n)
    add("model", "Mac active", "(distinct model identifiers)", con.execute("SELECT count(DISTINCT model) FROM cls WHERE cls4 = 'Mac active'").fetchone()[0])
    add("model", "Mac retired", "(not held: the registry keeps no model and no manufacturer for retired PCs)", int((g["group"] == "Mac retired").sum() and g.loc[g["group"] == "Mac retired", "pcs"].iloc[0]))
    sig = con.execute("""
    SELECT cls4 AS grp,
           (lower(coalesce(operating_system, '')) LIKE '%mac%') AS os_mac, (lower(coalesce(manufacturer, '')) LIKE '%apple%') AS mfr_apple,
           (coalesce(chassis_type, '') LIKE 'Mac%' OR coalesce(chassis_type, '') LIKE 'iMac%') AS chassis_mac,
           (coalesce(model, '') LIKE 'Mac%' OR coalesce(model, '') LIKE 'iMac%') AS model_mac, count(*) AS n
    FROM cls WHERE cls = 'Mac' GROUP BY ALL ORDER BY n DESC""").df()
    for r in sig.itertuples():
        add("signals agree (os mac / manufacturer Apple / chassis Mac / model Mac)", r.grp, f"{int(r.os_mac)}/{int(r.mfr_apple)}/{int(r.chassis_mac)}/{int(r.model_mac)}", r.n)
    # Mac signals outside the Mac class, and Windows signals inside it
    out = con.execute("""
    SELECT cls4 AS grp, count(*) FILTER (WHERE lower(coalesce(operating_system, '')) LIKE '%mac%') AS os_mac,
           count(*) FILTER (WHERE lower(coalesce(manufacturer, '')) LIKE '%apple%') AS mfr_apple,
           count(*) FILTER (WHERE coalesce(chassis_type, '') LIKE 'Mac%' OR coalesce(chassis_type, '') LIKE 'iMac%') AS chassis_mac,
           count(*) FILTER (WHERE lower(coalesce(operating_system, '')) LIKE '%windows%') AS os_windows
    FROM cls GROUP BY 1 ORDER BY 1""").df()
    for r in out.itertuples():
        add("PCs with an operating system containing 'mac'", r.grp, "count", r.os_mac)
        add("PCs with manufacturer Apple", r.grp, "count", r.mfr_apple)
        add("PCs with chassis type Mac*/iMac*", r.grp, "count", r.chassis_mac)
        add("PCs with an operating system containing 'windows'", r.grp, "count", r.os_windows)
    C.write_csv(pd.DataFrame(rows), "pop_mac_signals.csv")
    C.log("identification written")

    # Windows comparison: operating system, manufacturer and the most common models of active Windows PCs
    wrows = []
    for col, name in (("operating_system", "operating system"), ("manufacturer", "manufacturer")):
        d = con.execute(f"SELECT coalesce({col}, '(none)') AS v, count(*) AS n FROM cls WHERE cls4 = 'Windows active' GROUP BY 1 ORDER BY n DESC LIMIT 8").df()
        for v, n in zip(d["v"], d["n"]):
            wrows.append({"signal": name, "group": "Windows active", "value": v, "pcs": int(n)})
    d = con.execute("SELECT count(DISTINCT model) FROM cls WHERE cls4 = 'Windows active'").fetchone()[0]
    wrows.append({"signal": "model", "group": "Windows active", "value": "(distinct model names)", "pcs": int(d)})
    C.write_csv(pd.DataFrame(wrows), "pop_windows_signals.csv")

    # ---------------------------------------------------------------- 3. ticket links by class and rule
    files = C.files_for(["data/store/tickets_refresh_vpn1/2026-W*.parquet"], 5, 37)
    con.execute(f"CREATE OR REPLACE TEMP TABLE tk AS SELECT number, opened_at, "
                f"epoch(try_cast(resolved_at AS TIMESTAMP) - try_cast(opened_at AS TIMESTAMP)) / 3600.0 AS hours, try_cast(resolved_at AS TIMESTAMP) IS NULL AS no_res "
                f"FROM read_parquet({files}, union_by_name=true) WHERE opened_at < '{C.TICKET_CUTOFF}'")
    n_tk = con.execute("SELECT count(*), count(DISTINCT number) FROM tk").fetchone()
    C.log(f"tickets opened before {C.TICKET_CUTOFF}: {n_tk[0]:,} ({n_tk[1]:,} distinct numbers)")
    con.execute(f"CREATE OR REPLACE TEMP TABLE lk AS SELECT number, pc_key_fleet, link_fleet FROM read_parquet('{C.LINKS}')")
    # P keeps a hashed ticket key (tk), not the ticket number: the linking rule of a P ticket is found through (PC key, opened time), which is unique for almost every ticket.
    con.execute("CREATE OR REPLACE TEMP TABLE tkl AS SELECT lk.pc_key_fleet AS pc, try_cast(tk.opened_at AS TIMESTAMP) AS opened, min(lk.link_fleet) AS rule, count(*) AS n_same "
                "FROM tk JOIN lk USING (number) WHERE lk.pc_key_fleet IS NOT NULL GROUP BY 1, 2")
    con.execute(f"CREATE OR REPLACE TEMP TABLE pp AS SELECT p.pc, p.opened, p.resolved, p.res_hours, p.any_target, p.any_excluded, "
                f"{', '.join('p.t' + str(i) for i in range(8))}, {', '.join('p.x' + str(i) for i in range(7))}, tkl.rule, tkl.n_same "
                f"FROM read_parquet('{C.POP_P}') p LEFT JOIN tkl ON tkl.pc = p.pc AND tkl.opened = p.opened WHERE p.opened < TIMESTAMP '{C.TICKET_CUTOFF}'")
    m = con.execute("SELECT count(*), count(*) FILTER (WHERE rule IS NULL), count(*) FILTER (WHERE n_same > 1) FROM pp").fetchone()
    C.log(f"P rows before the cutoff: {m[0]:,}; no rule found: {m[1]:,}; PC and opened time shared with another ticket: {m[2]:,}")
    if m[1] > 0.001 * m[0]:
        raise SystemExit("rule match for P is not reliable")
    C.write_csv(pd.DataFrame([{"p_rows_before_cutoff": m[0], "no_rule_found": m[1], "pc_and_opened_shared": m[2]}]), "pop_p_rule_match.csv")
    links = con.execute("""
    SELECT coalesce(c.cls, CASE WHEN lk.pc_key_fleet IS NULL THEN '(not tied)' ELSE '(key not in registry)' END) AS klass, lk.link_fleet AS rule,
           count(*) AS tickets, count(DISTINCT lk.pc_key_fleet) AS pcs, count(*) FILTER (WHERE tk.no_res) AS no_resolved_time, round(sum(tk.hours), 1) AS hours
    FROM tk JOIN lk USING (number) LEFT JOIN cls c ON c.pc_key = lk.pc_key_fleet GROUP BY ALL ORDER BY klass, tickets DESC""").df()
    # tickets of P by class and rule (P: the PC has Orion readings before the ticket and the links do not conflict)
    inp = con.execute("""
    SELECT coalesce(c.cls, '(key not in registry)') AS klass, pp.rule AS rule, count(*) AS tickets_in_P, count(DISTINCT pp.pc) AS pcs_in_P,
           round(sum(pp.res_hours), 1) AS hours_in_P, count(*) FILTER (WHERE pp.any_target) AS tickets_in_P_8_issues, count(*) FILTER (WHERE pp.any_target OR pp.any_excluded) AS tickets_in_P_device
    FROM pp LEFT JOIN cls c ON c.pc_key = pp.pc GROUP BY ALL""").df()
    links = links.merge(inp, on=["klass", "rule"], how="left").rename(columns={"klass": "class"})
    C.write_csv(links, "pop_ticket_links_by_rule.csv")
    # How concentrated is each rule on a few PCs? (tickets per PC, aggregates only)
    per_pc = con.execute("""
    SELECT c.cls AS klass, lk.pc_key_fleet AS k, lk.link_fleet AS rule, count(*) AS n
    FROM tk JOIN lk USING (number) JOIN cls c ON c.pc_key = lk.pc_key_fleet GROUP BY ALL""").df()
    crow = []
    for (kl, rule), d in per_pc.groupby(["klass", "rule"]):
        v = d["n"].sort_values(ascending=False)
        crow.append({"class": kl, "rule": rule, "pcs": int(len(v)), "tickets": int(v.sum()), "max_tickets_on_one_pc": int(v.iloc[0]), "median_tickets_per_pc": float(v.median()),
                     "tickets_on_the_10_busiest_pcs": int(v.iloc[:10].sum()), "share_on_the_10_busiest_pcs": round(float(v.iloc[:10].sum() / v.sum()), 4)})
    C.write_csv(pd.DataFrame(crow), "pop_link_concentration.csv")
    del per_pc

    # totals per class: tied, in P, PCs with a ticket, tickets per PC, per 1,000 PCs that send readings
    tot = con.execute(f"""
    WITH tied AS (SELECT c.cls AS klass, count(*) AS tied_tickets, count(DISTINCT lk.pc_key_fleet) AS pcs_tied, sum(tk.hours) AS tied_hours, count(*) FILTER (WHERE tk.no_res) AS tied_no_resolved
                  FROM tk JOIN lk USING (number) JOIN cls c ON c.pc_key = lk.pc_key_fleet GROUP BY 1),
         inp AS (SELECT c.cls AS klass, count(*) AS p_tickets, count(DISTINCT p.pc) AS pcs_in_P, sum(p.res_hours) AS p_hours, count(*) FILTER (WHERE p.resolved IS NULL) AS p_no_resolved
                 FROM read_parquet('{C.POP_P}') p JOIN cls c ON c.pc_key = p.pc WHERE p.opened < TIMESTAMP '{C.TICKET_CUTOFF}' GROUP BY 1),
         pcs AS (SELECT c.cls AS klass, count(*) AS registry_pcs, count(*) FILTER (WHERE t.n_win > 0) AS pcs_with_readings FROM cls c LEFT JOIN tel_cnt t USING (pc_key) GROUP BY 1)
    SELECT pcs.klass, pcs.registry_pcs, pcs.pcs_with_readings, tied.tied_tickets, tied.pcs_tied, round(tied.tied_hours, 1) AS tied_hours, tied.tied_no_resolved,
           inp.p_tickets, inp.pcs_in_P, round(inp.p_hours, 1) AS p_hours, inp.p_no_resolved
    FROM pcs LEFT JOIN tied USING (klass) LEFT JOIN inp USING (klass) ORDER BY pcs.klass""").df()
    tot = tot.rename(columns={"klass": "class"})
    tot["share_of_tied_tickets"] = (tot["tied_tickets"] / tot["tied_tickets"].sum()).round(4)
    tot["share_of_P_tickets"] = (tot["p_tickets"] / tot["p_tickets"].sum()).round(4)
    tot["share_of_registry_pcs"] = (tot["registry_pcs"] / tot["registry_pcs"].sum()).round(4)
    tot["share_of_pcs_with_readings"] = (tot["pcs_with_readings"] / tot["pcs_with_readings"].sum()).round(4)
    tot["pcs_in_P_per_1000_pcs_with_readings"] = (1000 * tot["pcs_in_P"] / tot["pcs_with_readings"]).round(1)
    tot["P_tickets_per_1000_pcs_with_readings"] = (1000 * tot["p_tickets"] / tot["pcs_with_readings"]).round(1)
    C.write_csv(tot, "pop_ticket_links_totals.csv")
    all_tk = con.execute("SELECT count(*), count(*) FILTER (WHERE no_res), round(sum(hours), 1) FROM tk").fetchone()
    C.write_csv(pd.DataFrame([{"tickets_opened_before_cutoff": all_tk[0], "no_resolved_time": all_tk[1], "hours": all_tk[2]}]), "pop_all_tickets.csv")

    # ---------------------------------------------------------------- 4. checks against earlier documents
    chk = []

    def check(name, got, want, source):
        chk.append({"check": name, "this_run": got, "earlier_document": want, "source": source, "equal": str(got) == str(want)})

    gi = g.set_index("group")
    check("registry rows", int(g["pcs"].sum()), 439223, "pcs.parquet (BigQuery check: 439,223)")
    check("Mac active", int(gi.loc["Mac active", "pcs"]), 41062, "IMPROVE_V2 section 6")
    check("Mac retired", int(gi.loc["Mac retired", "pcs"]), 6530, "IMPROVE_V2 section 6")
    check("Windows active", int(gi.loc["Windows active", "pcs"]), 313613, "IMPROVE_V2 section 6 (active population)")
    check("Windows retired", int(gi.loc["Windows retired", "pcs"]), 45120, "IMPROVE_V2 section 6 (retired)")
    check("Mac active never 7 days in any window W22-W36", int(gi.loc["Mac active", "never_7_days"]), 2140, "IMPROVE_V2 section 6")
    check("Mac active no reading at all", int(gi.loc["Mac active", "no_reading_at_all"]), 1372, "IMPROVE_V2 section 6")
    check("Mac retired never 7 days", int(gi.loc["Mac retired", "never_7_days"]), 2942, "IMPROVE_V2 section 6")
    check("Mac retired no reading at all", int(gi.loc["Mac retired", "no_reading_at_all"]), 2496, "IMPROVE_V2 section 6")
    check("Windows active never 7 days", int(gi.loc["Windows active", "never_7_days"]), 21366, "IMPROVE_V2 section 6")
    check("Windows active no reading at all", int(gi.loc["Windows active", "no_reading_at_all"]), 17526, "IMPROVE_V2 section 6")
    check("Windows retired never 7 days", int(gi.loc["Windows retired", "never_7_days"]), 20594, "IMPROVE_V2 section 6")
    check("Windows retired no reading at all", int(gi.loc["Windows retired", "no_reading_at_all"]), 17039, "IMPROVE_V2 section 6")
    allt = con.execute(f"SELECT count(*) FROM lk WHERE pc_key_fleet IS NOT NULL").fetchone()[0]
    check("tickets tied to a PC, whole store", int(allt), 141739, "FUNNEL_AND_HOURS step b")
    pall = con.execute(f"SELECT count(*) FROM read_parquet('{C.POP_P}')").fetchone()[0]
    check("population P, whole store", int(pall), 131689, "FUNNEL_AND_HOURS step d")
    pcut = con.execute(f"SELECT count(*) FROM read_parquet('{C.POP_P}') WHERE opened < TIMESTAMP '{C.TICKET_CUTOFF}'").fetchone()[0]
    check("population P, opened before 2026-09-12", int(pcut), 108316, "LINK_V2 (W05-W36)")
    osm = con.execute("SELECT count(*) FROM cls WHERE lower(coalesce(operating_system, '')) LIKE 'macos%'").fetchone()[0]
    check("registry rows with an operating system starting 'macOS'", int(osm), 47591, "mac_bigquery_check.md (local registry check)")
    C.write_csv(pd.DataFrame(chk), "pop_checks.csv")
    for r in chk:
        C.log(f"check {'OK ' if r['equal'] else 'DIFF'} {r['check']}: {r['this_run']} vs {r['earlier_document']}")
    C.log(f"free disk {C.free_text()}")


if __name__ == "__main__":
    main()
