"""J3: from the scratch metadata of j2 to the report tables of reports/mac_jamf_schema/: tables.csv, columns.csv, flags.csv, signal_columns.csv, device_keys.csv, window_coverage.csv.
Only roles, table names, column names, types, counts and metadata times are written. Nothing is read from BigQuery here.
Run from the project root: .venv/bin/python -I -B docs/build_log/MAC_JAMF_SCHEMA_scripts/j3_tables.py"""

import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jcommon as C  # noqa: E402
import jflags as F  # noqa: E402

C.guard("start")
UTC_LO = pd.Timestamp(C.WIN_LO, tz="UTC")
UTC_HI = pd.Timestamp(C.WIN_HI, tz="UTC")
DATE_PRIORITY = ["load_date", "report_date", "report_run_date", "process_date", "device_load_date", "event_datetime", "start_time_utc", "enrollment_month", "timestamp", "extract_ts", "creation_ts"]
DATE_NAME = re.compile(r"(_date|_ts|_datetime|_time_utc|_utc|_month)$|^(timestamp|date|creationtime)$|^load_date", re.I)
CPU_EVENTS_TABLE = "cpu_events"          # the table named for CPU events: its event columns are the CPU events themselves

tables_rows, columns_rows, flag_rows, key_rows, window_rows = [], [], [], [], []
for role in C.ROLE_ORDER:
    label = C.ROLE_LABEL[role]
    tabs = C.read_bq(role, "tables")
    cols = C.read_bq(role, "columns")
    parts = {r["table_name"]: r for r in C.read_bq(role, "partitions")}
    by_table = defaultdict(list)
    for r in cols:
        by_table[r["table_name"]].append(r)
    nested = C.read_bq(role, "fields")
    options = C.read_bq(role, "options")
    assert not nested, "nested fields exist: the flag step reads top-level columns only"
    for t in tabs:
        name, ttype = t["table_name"], t["table_type"]
        tc = by_table.get(name, [])
        names = [r["column_name"] for r in tc]
        p = parts.get(name)
        rows = int(p["sum_rows"]) if p and p["sum_rows"] != "" else None
        size = int(p["sum_bytes"]) if p and p["sum_bytes"] != "" else None
        last_mod = p["last_modified"] if p else ""
        partitioned = any(r["is_partitioning_column"] == "YES" for r in tc) or bool(p and p["first_partition"])
        part_col = ";".join(r["column_name"] for r in tc if r["is_partitioning_column"] == "YES")
        datecols = [(r["column_name"], r["data_type"]) for r in tc if r["data_type"] in F.TIME_TYPES or DATE_NAME.search(r["column_name"])]
        primary = next((c for c in DATE_PRIORITY if c in names), datecols[0][0] if datecols else "")
        primary_type = next((r["data_type"] for r in tc if r["column_name"] == primary), "")
        # coverage of the Orion window, from what the metadata can prove
        if ttype == "VIEW":
            cls, why = "view", "a view: rows, partitions and write time are not in the metadata"
        elif not tc:
            cls, why = "empty", "no columns and no partition entry: nothing stored"
        else:
            lm = pd.Timestamp(last_mod)
            if lm < UTC_LO:
                cls, why = "before", "last written before 2026-04-01: cannot hold a row of the window"
            elif lm < UTC_HI:
                cls, why = "inside", "last written inside the window, before 2026-10-28: cannot reach the last day"
            else:
                cls, why = "could", "last written on or after 2026-10-28: could cover the window; the first day is not in the metadata"
        tables_rows.append(dict(group=label, table=name, table_type=ttype, columns=len(tc), rows=rows, size_bytes=size, partitioned="yes" if partitioned else "no",
                                partition_entries=int(p["partition_rows"]) if p else 0, entries_without_partition_id=int(p["special_partitions"]) if p else 0,
                                partition_column=part_col, date_column=primary, date_column_type=primary_type, date_like_columns=len(datecols),
                                date_range=("partitions " + p["first_partition"] + " to " + p["last_partition"]) if partitioned and p else ("view: not in the metadata" if ttype == "VIEW" else "not partitioned: not in the metadata"),
                                created_utc=t["creation_time"][:19], last_modified_utc=last_mod[:19], window_class=cls, window_note=why))
        window_rows.append(dict(group=label, table=name, window_class=cls, created_utc=t["creation_time"][:19], last_modified_utc=last_mod[:19], note=why))
        for r in tc:
            col, dtype = r["column_name"], r["data_type"]
            columns_rows.append(dict(group=label, table=name, column=col, position=int(r["ordinal_position"]), data_type=dtype,
                                     date_like="yes" if (dtype in F.TIME_TYPES or DATE_NAME.search(col)) else "", is_partition_column=r["is_partitioning_column"],
                                     clustering_position=r["clustering_ordinal_position"]))
            for key, strength, fit in F.flags_of(col, dtype, name):
                flag_rows.append(dict(group=label, table=name, column=col, data_type=dtype, signal=key, strength=strength, fit=fit, note=""))
            if F.GENERIC.match(col):
                flag_rows.append(dict(group=label, table=name, column=col, data_type=dtype, signal="generic", strength="generic", fit="ok",
                                      note="event or key/value column: the signal is in the row values"))
            if name == CPU_EVENTS_TABLE and col in ("event_category", "event_evidence"):
                flag_rows.append(dict(group=label, table=name, column=col, data_type=dtype, signal="cpu", strength="strong", fit="ok", note="the CPU events table"))
            k = F.key_of(col, names)
            if k:
                key_rows.append(dict(group=label, table=name, column=col, data_type=dtype, key_kind=k[0], joins_orion=k[1]))

tables = pd.DataFrame(tables_rows)
tables["rows"] = tables["rows"].astype("Int64")
tables["size_bytes"] = tables["size_bytes"].astype("Int64")
columns = pd.DataFrame(columns_rows)
flags = pd.DataFrame(flag_rows)
keys = pd.DataFrame(key_rows)
window = pd.DataFrame(window_rows)

# per (signal, column): how many tables and groups carry it
fl_ok = flags[flags["fit"] == "ok"]
sig_cols = (fl_ok.groupby(["signal", "strength", "column", "data_type"])
            .agg(tables=("table", "nunique"), groups=("group", lambda s: "; ".join(sorted(set(s))))).reset_index())
order = {k: i for i, k in enumerate(F.ORDER + ["generic"])}
sig_cols["o"] = sig_cols["signal"].map(order)
sig_cols = sig_cols.sort_values(["o", "strength", "column"]).drop(columns="o")

C.write_csv(tables, "tables.csv")
C.write_csv(columns, "columns.csv")
C.write_csv(flags, "flags.csv")
C.write_csv(sig_cols, "signal_columns.csv")
C.write_csv(keys, "device_keys.csv")
C.write_csv(window, "window_coverage.csv")

print(f"tables {len(tables)}, columns {len(columns)}, flag rows {len(flags)} ({(flags['fit'] == 'poor').sum()} poor-fit), key rows {len(keys)}")
print(tables.groupby("group")["table"].count().to_dict())
print("window classes:", tables["window_class"].value_counts().to_dict())
print(tables.groupby(["group", "window_class"]).size().to_dict())
cnt = (fl_ok[fl_ok["signal"].isin(F.ORDER + ["generic"])].groupby(["signal", "strength"])["column"].nunique().unstack(fill_value=0))
print(cnt.reindex(F.ORDER + ["generic"]).fillna(0).astype(int).to_string())
