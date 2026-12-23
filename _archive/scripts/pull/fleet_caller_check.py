#!/usr/bin/env python3
"""Prompt 11b item 0b - coverage and formats of the logged-in user (Orion, data/incoming/fleet_users) and of the ServiceNow caller
(data/raw/snow/incidents), and how many callers match a PC user. Shapes and counts only: no names, ids or emails are printed.
Writes runs/2026-10-23_pull/caller_check.json and caller_check_by_week.csv (read only on data/)."""

import glob
import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-23_pull"
USERS = str(ROOT / "data/incoming/fleet_users/orion_week_*/device_user_weekly.jsonl.gz")
TICKETS = str(ROOT / "data/raw/snow/incidents/2026-W*/*.jsonl.gz")
FLEET = ROOT / "data/raw/orion/_pulls/2026-10-23/pc_lists/fleet_uniform/fleet_pcs.csv.gz"
con = duckdb.connect()
con.execute("SET threads TO 4")

con.execute(f"""CREATE TABLE u AS SELECT split_part(computer_name, '.', 1) AS host, wk, lower(top_user) AS user_full,
    lower(CASE WHEN contains(top_user, '\\') THEN split_part(top_user, '\\', 2) ELSE top_user END) AS uid, top_user_days, distinct_users
    FROM read_json('{USERS}', format='newline_delimited', columns={{computer_name:'VARCHAR', wk:'VARCHAR', top_user:'VARCHAR',
    top_user_days:'BIGINT', distinct_users:'BIGINT'}})""")
con.execute(f"""CREATE TABLE t AS SELECT number, trim(caller_id) AS caller, substr(opened_at, 1, 10) AS day, cmdb_ci
    FROM read_json('{TICKETS}', format='newline_delimited', union_by_name=true, ignore_errors=true,
    columns={{number:'VARCHAR', caller_id:'VARCHAR', opened_at:'VARCHAR', cmdb_ci:'VARCHAR'}})""")
con.execute("CREATE TABLE t1 AS SELECT DISTINCT ON (number) * FROM t")
con.execute(r"""CREATE TABLE tc AS SELECT number, day, caller, lower(caller) AS lc,
    CASE WHEN caller IS NULL OR caller = '' THEN 'empty'
         WHEN contains(caller, '@') THEN 'email'
         WHEN regexp_matches(lower(caller), '^[a-z0-9]{4,9}\.[a-z0-9]{3,9}$') THEN 'id.suffix'
         WHEN regexp_matches(lower(caller), '^[a-z0-9]{5,9}$') THEN 'bare id'
         WHEN contains(caller, ' ') THEN 'name (first last)'
         ELSE 'other' END AS form,
    CASE WHEN contains(caller, '@') THEN split_part(lower(caller), '@', 1)
         WHEN regexp_matches(lower(caller), '^[a-z0-9]{4,9}\.[a-z0-9]{3,9}$') THEN split_part(lower(caller), '.', 1)
         WHEN regexp_matches(lower(caller), '^[a-z0-9]{5,9}$') THEN lower(caller) END AS cid FROM t1""")
con.execute(f"CREATE TABLE fl AS SELECT host FROM read_csv('{FLEET}', header=true)")
con.execute("CREATE TABLE tl AS SELECT l.number, p.host FROM 'data/fleet/ticket_links.parquet' l JOIN 'data/fleet/pcs.parquet' p ON p.pc_key = l.pc_key_fleet")

out = {}
# ---- Orion side
out["orion"] = {
    "pc_weeks": con.execute("SELECT count(*) FROM u").fetchone()[0], "weeks": con.execute("SELECT count(DISTINCT wk) FROM u").fetchone()[0],
    "pcs_with_any_user_in_27jul_21oct": con.execute("SELECT count(DISTINCT host) FROM u WHERE wk >= '2026-W31'").fetchone()[0],
    "fleet_pcs": con.execute("SELECT count(DISTINCT host) FROM fl").fetchone()[0],
    "pcs_with_any_user_1may_21oct": con.execute("SELECT count(DISTINCT host) FROM u").fetchone()[0],
    "shape_share": dict(con.execute(r"""SELECT CASE WHEN contains(user_full, '\') THEN 'DOMAIN\id' ELSE 'id only' END s, round(count(*) * 1.0 / (SELECT count(*) FROM u), 4)
        FROM u GROUP BY 1""").fetchall()),
    "users_per_pc_week_gt1_share": con.execute("SELECT round(avg((distinct_users > 1)::INT), 4) FROM u").fetchone()[0],
    "distinct_user_ids": con.execute("SELECT count(DISTINCT uid) FROM u").fetchone()[0],
    "shared_ids_over_20_pcs": con.execute("SELECT count(*) FROM (SELECT uid FROM u GROUP BY uid HAVING count(DISTINCT host) > 20)").fetchone()[0]}
wk = con.execute("""SELECT wk, count(DISTINCT host) pcs_with_user, sum(top_user_days) user_days FROM u GROUP BY wk ORDER BY wk""").df()
tel = {}
for f in sorted(glob.glob(str(ROOT / "data/fleet/telemetry/2026-W*.parquet"))):
    tel[Path(f).stem] = int(con.execute(f"SELECT count(DISTINCT host) FROM '{f}'").fetchone()[0])
wk["pcs_in_fleet_store_that_week"] = wk["wk"].map(tel)
wk["share"] = (wk["pcs_with_user"] / wk["pcs_in_fleet_store_that_week"]).round(4)
wk.to_csv(RUN / "caller_check_by_week.csv", index=False)
out["orion"]["share_of_fleet_store_pcs_with_a_user_by_week"] = {r.wk: r.share for r in wk.itertuples() if r.share == r.share}
# ---- tickets side
out["tickets"] = {"unique_tickets": con.execute("SELECT count(*) FROM tc").fetchone()[0],
                  "form_share": {k: round(v / con.execute("SELECT count(*) FROM tc").fetchone()[0], 4) for k, v in con.execute("SELECT form, count(*) FROM tc GROUP BY 1").fetchall()},
                  "distinct_callers": con.execute("SELECT count(DISTINCT lc) FROM tc WHERE form != 'empty'").fetchone()[0],
                  "distinct_callers_by_form": dict(con.execute("SELECT form, count(DISTINCT lc) FROM tc GROUP BY 1").fetchall()),
                  "tickets_linked_to_fleet_pc": con.execute("SELECT count(*) FROM tc JOIN tl USING (number)").fetchone()[0]}
# ---- matching
m = {}
m["callers_with_an_id_form"] = con.execute("SELECT count(DISTINCT cid) FROM tc WHERE cid IS NOT NULL").fetchone()[0]
m["of_which_equal_to_some_orion_user_id"] = con.execute("SELECT count(DISTINCT cid) FROM tc WHERE cid IN (SELECT uid FROM u)").fetchone()[0]
m["tickets_with_an_id_form"] = con.execute("SELECT count(*) FROM tc WHERE cid IS NOT NULL").fetchone()[0]
m["tickets_whose_caller_id_is_some_orion_user"] = con.execute("SELECT count(*) FROM tc WHERE cid IN (SELECT uid FROM u)").fetchone()[0]
m["match_by_form"] = {r[0]: {"tickets": r[1], "caller_is_some_orion_user": r[2]} for r in con.execute(
    "SELECT form, count(*), sum((cid IN (SELECT uid FROM u))::INT) FROM tc WHERE form IN ('id.suffix','bare id','email') GROUP BY 1").fetchall()}
# the ticket's own PC: caller id = the PC's logged-in user in the ticket's ISO week or the week before / after
con.execute("""CREATE TABLE tw AS SELECT tc.number, tc.cid, tc.form, tl.host,
    strftime(CAST(tc.day AS DATE), '%G-W%V') AS wk0,
    strftime(CAST(tc.day AS DATE) - INTERVAL 7 DAY, '%G-W%V') AS wkm, strftime(CAST(tc.day AS DATE) + INTERVAL 7 DAY, '%G-W%V') AS wkp
    FROM tc JOIN tl USING (number) WHERE tc.cid IS NOT NULL""")
r = con.execute("""SELECT count(*) AS tickets_with_id_and_linked_pc,
    sum((EXISTS (SELECT 1 FROM u WHERE u.host = tw.host AND u.wk = tw.wk0)) :: INT) AS pc_has_a_user_that_week,
    sum((EXISTS (SELECT 1 FROM u WHERE u.host = tw.host AND u.wk = tw.wk0 AND u.uid = tw.cid)) :: INT) AS caller_is_pcs_user_same_week,
    sum((EXISTS (SELECT 1 FROM u WHERE u.host = tw.host AND u.wk IN (tw.wk0, tw.wkm, tw.wkp) AND u.uid = tw.cid)) :: INT) AS caller_is_pcs_user_within_1_week
    FROM tw""").fetchdf().iloc[0].to_dict()
m["own_pc"] = {k: int(v) for k, v in r.items()}
m["tickets_in_window_27jul_21oct_only"] = None
out["match"] = m
(RUN / "caller_check.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps(out, indent=1, default=str))
