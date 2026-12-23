"""Job B: small source checks (counts only; no row data is kept).

  B1  the performance-category table: PCs with a row per day, Windows and Mac, 2026-04-01 .. 2026-10-25 (is the May-Sep Windows gap at the source?)
  B2  Orion data delay: a load or ingestion time column of the daily readings tables and, for the 14 last full days, the hours between the end of the reading day and that time
  B3  every table of the dataset with a computer name and a load date: first day, rows and distinct PCs per ISO week, and the share of the fleet the PCs make
  B4  PC-to-user columns: how many PCs and users and how often the user changes (aggregates only; the mapping itself is never pulled)
  B5  the ServiceNow computer configuration table (cmdb_ci_computer): the total count, the count with assigned_to filled, and with install_status operational; three counts through the
      same API and headers as job A (limit 1; nothing but the counts is read or kept)

Each check is its own try block (one failing check does not stop the others) and writes its CSV to data/raw/orion/_checks_vpn1/. The queries are built by the sql_* functions below
(printed by the dry run). B also decides, from B3, whether C and D may run (decide_backfill).
"""

from __future__ import annotations

import csv
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from ew.vpn import bq
from ew.vpn import core as K

DAY = "SAFE.PARSE_DATE('%Y-%m-%d', SUBSTR(CAST(load_date AS STRING), 1, 10))"
MANIFEST_FIELDS = ["check", "name", "dry_run_gb", "rows", "status", "file", "finished"]
TS_TYPES = {"TIMESTAMP", "DATETIME", "DATE", "STRING"}


def out_dir() -> Path:
    return K.ROOT / "data" / "raw" / "orion" / "_checks_vpn1"


def sql_columns(ds: str) -> str:
    return f"SELECT table_name, column_name, data_type FROM `{ds}.INFORMATION_SCHEMA.COLUMNS`"


def sql_tables(ds: str) -> str:
    return f"SELECT table_name, table_type FROM `{ds}.INFORMATION_SCHEMA.TABLES`"


def os_class(col: str = "operating_system") -> str:
    return (f"CASE WHEN LOWER({col}) LIKE 'windows%' THEN 'windows' WHEN LOWER({col}) LIKE '%mac%' OR LOWER({col}) LIKE 'darwin%' THEN 'mac' ELSE 'other' END")


def sql_b1(ds: str, table: str, fleet_table: str, host: str) -> str:
    """PCs with a row in the performance-category table per day and operating system (from the fleet table of the same day), and the fleet table's own PCs per day."""
    return f"""
WITH cat AS (SELECT {host} AS host, {DAY} AS d FROM `{ds}.{table}`
             WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day GROUP BY host, d),
fleet AS (SELECT {host} AS host, {DAY} AS d, ANY_VALUE({os_class()}) AS os FROM `{ds}.{fleet_table}`
          WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day GROUP BY host, d),
fleet_n AS (SELECT d, os, COUNT(*) AS fleet_pcs FROM fleet GROUP BY d, os),
cat_n AS (SELECT cat.d, COALESCE(fleet.os, 'not in the fleet table') AS os, COUNT(*) AS category_pcs FROM cat LEFT JOIN fleet USING (host, d) GROUP BY cat.d, os)
SELECT COALESCE(cat_n.d, fleet_n.d) AS day, COALESCE(cat_n.os, fleet_n.os) AS os, IFNULL(category_pcs, 0) AS category_pcs, IFNULL(fleet_pcs, 0) AS fleet_pcs
FROM cat_n FULL JOIN fleet_n ON cat_n.d = fleet_n.d AND cat_n.os = fleet_n.os ORDER BY day, os"""


def sql_b2(ds: str, table: str, col: str, dtype: str) -> str:
    """Per reading day: rows, median and 95th percentile of the hours between the end of the day (UTC midnight after it) and the value of a TIMESTAMP or DATETIME column, and the share of
    rows whose value falls on the reading day itself. The column is never cast: TIMESTAMP_DIFF for a TIMESTAMP, DATETIME_DIFF for a DATETIME."""
    if dtype == "DATETIME":
        h = f"DATETIME_DIFF({col}, DATETIME(DATE_ADD({DAY}, INTERVAL 1 DAY)), SECOND) / 3600.0"
    elif dtype == "TIMESTAMP":
        h = f"TIMESTAMP_DIFF({col}, TIMESTAMP(DATE_ADD({DAY}, INTERVAL 1 DAY)), SECOND) / 3600.0"
    else:
        raise ValueError(f"B2 uses TIMESTAMP and DATETIME columns only, not {dtype}")
    return f"""
SELECT d AS day, COUNT(*) AS n_rows, APPROX_QUANTILES(h, 100)[OFFSET(50)] AS median_hours, APPROX_QUANTILES(h, 100)[OFFSET(95)] AS p95_hours,
       MIN(h) AS min_hours, MAX(h) AS max_hours, AVG(IF(DATE(t) = d, 1, 0)) AS share_loaded_same_day
FROM (SELECT {DAY} AS d, {col} AS t, {h} AS h
      FROM `{ds}.{table}` WHERE load_date BETWEEN @from_day AND @to_day AND {col} IS NOT NULL) WHERE d IS NOT NULL AND t IS NOT NULL GROUP BY d ORDER BY d"""


def sql_b3(ds: str, table: str, host: str) -> str:
    """Rows and distinct PCs per ISO week over the whole history of the table (the views are unpartitioned: the scan is the same whatever the dates)."""
    return f"""
SELECT FORMAT_DATE('%G-W%V', d) AS wk, COUNT(*) AS n_rows, COUNT(DISTINCT host) AS n_pcs, MIN(d) AS first_day, MAX(d) AS last_day
FROM (SELECT {DAY} AS d, {host} AS host FROM `{ds}.{table}` WHERE computer_name IS NOT NULL) WHERE d IS NOT NULL GROUP BY wk ORDER BY wk"""


def sql_b4(ds: str, table: str, col: str, host: str) -> str:
    """For the user-like column: PCs, distinct values, PCs with 2+ values in the window, and the changes of the value between consecutive days. Counts only."""
    return f"""
WITH t AS (SELECT {host} AS host, {DAY} AS d, CAST({col} AS STRING) AS u FROM `{ds}.{table}`
           WHERE computer_name IS NOT NULL AND load_date BETWEEN @from_day AND @to_day AND {col} IS NOT NULL AND TRIM(CAST({col} AS STRING)) != ''),
daily AS (SELECT host, d, ANY_VALUE(u) AS u FROM t WHERE d IS NOT NULL GROUP BY host, d),
per AS (SELECT host, COUNT(DISTINCT u) AS n_values, COUNT(*) AS n_days, SUM(IF(prev_u IS NOT NULL AND u != prev_u, 1, 0)) AS changes
        FROM (SELECT host, d, u, LAG(u) OVER (PARTITION BY host ORDER BY d) AS prev_u FROM daily) GROUP BY host)
SELECT COUNT(*) AS pcs, (SELECT COUNT(DISTINCT u) FROM daily) AS distinct_values, COUNTIF(n_values >= 2) AS pcs_with_2plus_values, AVG(n_values) AS mean_values_per_pc,
       SUM(changes) AS changes, SUM(n_days) AS pc_days, SAFE_DIVIDE(SUM(changes), SUM(n_days)) * 30 AS changes_per_pc_per_30_days FROM per"""


def pick_time_columns(columns: List[Dict[str, str]], table: str, pattern: str, known: Optional[List[str]] = None) -> List[Dict[str, str]]:
    """Columns of `table` whose type in INFORMATION_SCHEMA is TIMESTAMP or DATETIME and whose name looks like a load or ingestion time (the pattern) or is one of the `known` names."""
    rx = re.compile(pattern, re.I)
    ok = {"TIMESTAMP", "DATETIME"}
    return [c for c in columns if c["table_name"] == table and c["data_type"] in ok and c["column_name"].lower() != "load_date" and (rx.search(c["column_name"]) or c["column_name"] in (known or []))]


def pick_user_columns(columns: List[Dict[str, str]], pattern: str, skip_tables: Optional[List[str]] = None) -> List[Dict[str, str]]:
    rx = re.compile(pattern, re.I)
    keys = {(c["table_name"]) for c in columns if c["column_name"].lower() == "computer_name"}
    return [c for c in columns if c["table_name"] in keys and rx.search(c["column_name"]) and c["data_type"] in ("STRING",) and c["table_name"] not in (skip_tables or [])]


def host_tables(columns: List[Dict[str, str]]) -> List[str]:
    """Tables that have both computer_name and load_date."""
    by: Dict[str, set] = {}
    for c in columns:
        by.setdefault(c["table_name"], set()).add(c["column_name"].lower())
    return sorted(t for t, cols in by.items() if {"computer_name", "load_date"} <= cols)


def monday_weeks(a: str, b: str) -> List[str]:
    """ISO weeks whose Monday is in a..b."""
    d, end, out = date.fromisoformat(a), date.fromisoformat(b), []
    while d <= end:
        if d.weekday() == 0:
            out.append(K.iso_week(d))
        d += timedelta(days=1)
    return out


def decide_backfill(weekly: List[Dict[str, Any]], fleet_table: str, tables: List[str], from_day: str, to_day: str, min_weeks: float, min_pcs_share: float) -> Dict[str, Dict[str, Any]]:
    """From the B3 weekly rows [{table, wk, n_rows, n_pcs}]: for every table, the share of the weeks between from_day and to_day in which the table has rows and PCs of at least
    `min_pcs_share` of the fleet table's PCs of the week. The table may be pulled when that share is at least `min_weeks`."""
    weeks = monday_weeks(from_day, to_day)
    fleet = {r["wk"]: float(r["n_pcs"]) for r in weekly if r["table"] == fleet_table}
    out: Dict[str, Dict[str, Any]] = {}
    for t in tables:
        mine = {r["wk"]: r for r in weekly if r["table"] == t}
        with_rows = [w for w in weeks if w in mine and float(mine[w]["n_rows"]) > 0]
        whole = [w for w in with_rows if fleet.get(w) and float(mine[w]["n_pcs"]) >= min_pcs_share * fleet[w]]
        share_rows, share_whole = (len(with_rows) / len(weeks) if weeks else 0.0), (len(whole) / len(weeks) if weeks else 0.0)
        out[t] = {"weeks_checked": len(weeks), "weeks_with_rows": len(with_rows), "weeks_whole_fleet": len(whole), "share_weeks_with_rows": round(share_rows, 3),
                  "share_weeks_whole_fleet": round(share_whole, 3), "ok": bool(weeks) and share_whole >= min_weeks,
                  "first_week_with_rows": min(mine) if mine else None}
    return out


def b5_queries(c5: Dict[str, Any]) -> List[Dict[str, str]]:
    """The three counts of B5 as ServiceNow encoded queries."""
    a, st = c5["field_assigned"], c5["field_status"]
    return [{"count": "total", "query": ""}, {"count": f"{a} filled", "query": f"{a}ISNOTEMPTY"},
            {"count": f"{a} filled and {st} operational", "query": f"{a}ISNOTEMPTY^{st}={c5['operational_value']}"}]


def b5_request(ep: Dict[str, Any], table: str, query: str, list_url: str) -> Dict[str, Any]:
    """(url, params) of one count request, limit 1: table API (X-Total-Count header), stats API (result.stats.count) or the list API of job A (totalRowCount)."""
    style = ep["style"]
    if style == "list_api":
        base = list_url.rsplit("/api/", 1)[0]
        url = f"{base}/api/" + list_url.rsplit("/api/", 1)[1].replace("/incident/", f"/{table}/")
        return {"url": url, "params": {"filter": query, "date_filter": "", "offset": "0", "limit": "1"}}
    base = list_url.split("/api/")[0]
    url = base + ep["path"].format(table=table)
    if style == "stats_api":
        return {"url": url, "params": {"sysparm_count": "true", "sysparm_query": query}}
    return {"url": url, "params": {"sysparm_limit": "1", "sysparm_fields": "sys_id", "sysparm_query": query}}


def b5_count(style: str, status: int, headers: Dict[str, str], body: Any) -> Optional[int]:
    """The total from an answer, or None when the answer has none."""
    if status != 200:
        return None
    try:
        if style == "table_api":
            return int(headers["x-total-count"])
        if style == "stats_api":
            return int(body["result"]["stats"]["count"])
        return int(body["result"]["next"][0]["totalRowCount"])
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def b5_note(status: int, body: Any) -> str:
    if status == 0:
        return f"unreachable ({(body or {}).get('network_error', 'network error')})"
    if status in (401, 403):
        return f"not allowed (HTTP {status})"
    if status == 404:
        return "table or endpoint not found (HTTP 404)"
    if status == 400:
        return "field or query not accepted (HTTP 400)"
    if status == 200:
        return "answered without a count"
    return f"HTTP {status}"


def b5_counts(get: Callable[[str, Dict[str, str]], Any], c5: Dict[str, Any], list_url: str) -> List[Dict[str, Any]]:
    """The three counts. The endpoints are tried in order on the total; the first that gives a count is used for the other two; a count that is refused is written with the reason and the
    check carries on. Returns the CSV rows (count, query, endpoint, http_status, value, note)."""
    qs = b5_queries(c5)
    table = c5["table"]
    rows: List[Dict[str, Any]] = []
    chosen = None
    tried: List[str] = []
    for ep in c5["endpoints"]:
        req = b5_request(ep, table, qs[0]["query"], list_url)
        status, headers, body = get(req["url"], req["params"])
        n = b5_count(ep["style"], status, headers, body)
        tried.append(f"{ep['style']}: {'count ' + str(n) if n is not None else b5_note(status, body)}")
        if n is not None:
            chosen = ep
            rows.append({"count": qs[0]["count"], "query": "(none)", "endpoint": ep["style"], "http_status": status, "value": n, "note": ""})
            break
    if chosen is None:
        return [{"count": q["count"], "query": q["query"] or "(none)", "endpoint": "none answered", "http_status": "", "value": "", "note": "; ".join(tried)} for q in qs]
    for q in qs[1:]:
        req = b5_request(chosen, table, q["query"], list_url)
        status, headers, body = get(req["url"], req["params"])
        n = b5_count(chosen["style"], status, headers, body)
        rows.append({"count": q["count"], "query": q["query"], "endpoint": chosen["style"], "http_status": status, "value": n if n is not None else "", "note": "" if n is not None else b5_note(status, body)})
    return rows


def _append_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    """Add rows to a CSV (header written once, with the columns of the first rows); later rows with other columns keep the header's columns."""
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    if new:
        cols: List[str] = []
        for r in rows:
            for k in r:
                if k not in cols:
                    cols.append(k)
    else:
        with open(path, encoding="utf-8") as f:
            cols = next(csv.reader(f))
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerows([{k: (str(v) if v is not None else "") for k, v in r.items()} for r in rows])


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols: List[str] = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows([{k: (str(v) if v is not None else "") for k, v in r.items()} for r in rows])


def run(sess: Optional[bq.Session] = None, only: Optional[List[str]] = None, today: Optional[date] = None, snow_get: Optional[Callable] = None) -> Dict[str, Any]:
    """Run B1-B5. Every check is skipped when its CSV exists (resume). Returns {'done', 'failed', 'decisions'}."""
    cfg = K.settings()
    c = cfg["checks"]
    out = out_dir()
    job = K.Job("checks", out, MANIFEST_FIELDS)
    sess = sess or bq.Session(job)
    ds, host = bq.dataset(), bq.host_expr()
    cap = float(c["b_cap_gb"])
    today = today or date.today()
    done: List[str] = []
    failed: Dict[str, str] = {}
    out.mkdir(parents=True, exist_ok=True)
    job.check_disk()

    def spent() -> float:
        return float(job.load_state().get("scanned_bytes", 0))

    def small(name: str, sql: str, params: List[Any]) -> Optional[List[Dict[str, Any]]]:
        left = cap * 1e9 - spent()
        rows = sess.small(sql, params, name, cap_gb=max(0.0, left / 1e9))
        return rows

    def note(check: str, name: str, rows: Optional[List[Dict[str, Any]]], file: str, status: str = "ok") -> None:
        job.manifest_add({"check": check, "name": name, "rows": len(rows) if rows is not None else "", "status": status if rows is not None else "skipped (over cap)", "file": file, "finished": K.now()})

    def wanted(x: str) -> bool:
        return not only or x in only

    cols = None
    cp = out / "columns.csv"
    try:
        if not any(wanted(x) for x in ("B2", "B3", "B4")):
            pass                              # B1 and B5 do not need the column list
        elif cp.exists():
            cols = list(csv.DictReader(open(cp, encoding="utf-8")))
        else:
            cols = small("columns", sql_columns(ds), [])
            if cols is None:
                raise RuntimeError("the column list was refused")
            _write_csv(cp, cols)
            note("setup", "columns", cols, cp.name)
    except Exception as e:      # noqa: BLE001
        failed["columns"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:200]}")
        job.log(f"columns FAILED: {failed['columns']}")
        cols = None
    params_c = bq.scalars(from_day=c["from_day"], to_day=c["to_day"])

    # ---- B1
    if wanted("B1"):
        p = out / "b1_perf_category_by_day_os.csv"
        try:
            if not p.exists():
                rows = small("B1", sql_b1(ds, c["perf_category_table"], c["fleet_table"], host), params_c)
                if rows is not None:
                    _write_csv(p, rows)
                note("B1", "perf category by day and OS", rows, p.name)
            done.append("B1") if p.exists() else None
        except Exception as e:      # noqa: BLE001
            failed["B1"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:200]}")
            job.log(f"B1 FAILED: {failed['B1']}")

    # ---- B2 (each candidate column in its own try block; its rows are written to the CSV as soon as they are back)
    if wanted("B2") and cols:
        p = out / "b2_delay_by_day.csv"
        last = today - timedelta(days=1)
        first = last - timedelta(days=int(c["delay_days"]) - 1)
        pr = bq.scalars(from_day=str(first), to_day=str(last))
        inventory = []
        n_ok = 0
        for t in c["delay_tables"]:
            cand = pick_time_columns(cols, t, c["delay_column_pattern"], c.get("delay_known_columns"))
            inventory.append({"table": t, "candidate_columns": ";".join(f"{x['column_name']}:{x['data_type']}" for x in cand) or "none"})
            for x in cand:
                key = f"{t}.{x['column_name']}"
                if job.load_state().get("b2", {}).get(key) == "done":
                    n_ok += 1
                    continue
                try:
                    rows = small(f"B2:{key}", sql_b2(ds, t, x["column_name"], x["data_type"]), pr)
                    if rows is None:
                        raise RuntimeError("over the cap")
                    _append_csv(p, [{"table": t, "column": x["column_name"], "type": x["data_type"], **r} for r in rows])
                    job.update_state(f"b2/{key}", "done")
                    n_ok += 1
                except Exception as e:      # noqa: BLE001  one column failing must not stop the others
                    failed[f"B2:{key}"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:200]}")
                    job.update_state(f"b2/{key}", "failed")
                    job.log(f"B2 {key} FAILED: {failed[f'B2:{key}']}")
        _write_csv(out / "b2_candidate_columns.csv", inventory)
        if not any(r["candidate_columns"] != "none" for r in inventory):
            _write_csv(p, [{"table": "", "column": "none found", "note": "no TIMESTAMP or DATETIME load-time column in " + ", ".join(c["delay_tables"])}])
        note("B2", "delay by day", [{}] * n_ok, p.name, "ok" if n_ok else "no column answered")
        if n_ok:
            done.append("B2")

    # ---- B3
    weekly: List[Dict[str, Any]] = []
    if wanted("B3") and cols:
        p = out / "b3_weekly_by_table.csv"
        try:
            if p.exists():
                weekly = list(csv.DictReader(open(p, encoding="utf-8")))
            else:
                tabs = host_tables(cols)
                pre = [c["fleet_table"]] + [t for t in tabs if t != c["fleet_table"]]
                inv = []
                for t in pre:
                    rows = small(f"B3:{t}", sql_b3(ds, t, host), [])
                    if rows is None:
                        inv.append({"table": t, "status": "skipped: over the cap"})
                        continue
                    inv.append({"table": t, "status": "ok", "first_day": min((str(r["first_day"]) for r in rows), default=""), "last_day": max((str(r["last_day"]) for r in rows), default="")})
                    weekly += [{"table": t, "wk": r["wk"], "n_rows": r["n_rows"], "n_pcs": r["n_pcs"]} for r in rows]
                fleet = {r["wk"]: float(r["n_pcs"]) for r in weekly if r["table"] == c["fleet_table"]}
                for r in weekly:
                    r["fleet_pcs"] = fleet.get(r["wk"], "")
                    r["share_of_fleet_pcs"] = round(float(r["n_pcs"]) / fleet[r["wk"]], 3) if fleet.get(r["wk"]) else ""
                _write_csv(out / "b3_tables.csv", inv)
                _write_csv(p, weekly)
                note("B3", "weekly rows and PCs per table", weekly, p.name)
            done.append("B3")
        except Exception as e:      # noqa: BLE001
            failed["B3"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:200]}")
            job.log(f"B3 FAILED: {failed['B3']}")

    # ---- B4
    if wanted("B4") and cols:
        p = out / "b4_user_columns.csv"
        try:
            if not p.exists():
                cand = pick_user_columns(cols, c["user_column_pattern"])
                _write_csv(out / "b4_candidate_columns.csv", cand)
                a = date.fromisoformat(c["to_day"]) - timedelta(days=int(c["user_window_days"]))
                pr = bq.scalars(from_day=str(a), to_day=c["to_day"])
                res = []
                for x in cand[: int(c["max_user_tables"])]:
                    rows = small(f"B4:{x['table_name']}.{x['column_name']}", sql_b4(ds, x["table_name"], x["column_name"], host), pr)
                    for r in rows or []:
                        res.append({"table": x["table_name"], "column": x["column_name"], **r})
                _write_csv(p, res or [{"table": "", "column": "none found"}])
                note("B4", "user columns", res, p.name)
            done.append("B4") if p.exists() else None
        except Exception as e:      # noqa: BLE001
            failed["B4"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:200]}")
            job.log(f"B4 FAILED: {failed['B4']}")

    # ---- B5 (the ServiceNow computer configuration table; no BigQuery)
    if wanted("B5"):
        p = out / "B5.csv"
        try:
            if not p.exists():
                get = snow_get
                if get is None:
                    from ew.vpn import snow as SN
                    get = SN.make_get(int(c["b5"]["retries"]))
                rows = b5_counts(get, c["b5"], str(K.servicenow_cfg()["LIST_URL"]) if snow_get is None else "https://servicenow.invalid/api/wms/incident/list")
                _write_csv(p, rows)
                note("B5", "cmdb_ci_computer counts", rows, p.name, "ok" if any(r["value"] != "" for r in rows) else "no count answered")
            done.append("B5") if p.exists() else None
        except Exception as e:      # noqa: BLE001
            failed["B5"] = K.scrub_error(f"{type(e).__name__}: {str(e)[:200]}")
            job.log(f"B5 FAILED: {failed['B5']}")

    decisions = decide(weekly) if weekly else {}
    (out / "B_decisions.json").write_text(json.dumps(decisions, indent=1, default=str))
    K.set_status("checks", {"state": "failed" if failed else "done", "done": done, "failed": failed})
    job.log(f"finished: done {done}; failed {sorted(failed)}; C may run for {[t for t, v in decisions.get('C', {}).items() if v['ok']]}; D may run for {[t for t, v in decisions.get('D', {}).items() if v['ok']]}")
    return {"done": done, "failed": failed, "decisions": decisions}


def decide(weekly: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The decisions of C and D from the B3 weekly rows (see decide_backfill)."""
    cfg = K.settings()
    c, b = cfg["checks"], cfg["backfill"]
    args = (weekly, c["fleet_table"])
    return {"C": decide_backfill(*args, b["c_tables"], b["from_day"], "2026-07-20", float(b["c_min_weeks_with_rows"]), float(c["b3_min_pcs_share_whole_fleet"])),
            "D": decide_backfill(*args, list(b["d_tables"]), b["from_day"], "2026-07-20", float(b["d_weeks_with_rows"]), float(c["b3_min_pcs_share_whole_fleet"]))}
