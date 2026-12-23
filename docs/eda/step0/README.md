# Step 0 data dictionary (read-only)

Start here:
- `SOURCES.csv` - every data file group found (1,475 sources; 162 are company-data sources with a dictionary entry; the rest are derived outputs, listed but not profiled). `FILES.csv` lists every file.
- `dict/INDEX.md`, `dict/<source>.md` + `.columns.csv` + `.weeks.csv` - one dictionary entry per data source.
- `JOIN_MAP.csv`, `IDENTIFIERS.csv`, `WITHIN_SOURCE_IDS.csv` - identifier map (match rates on hashed values only).
- `WEEKLY_OVERVIEW.csv`, `WEEKLY_ALL_SOURCES_LONG.csv`, `WEEKLY_COVERAGE.png` - weekly coverage.
- `SURPRISES.md`, `DUPLICATES.md`, `DUPLICATE_FILES.csv`, `DUPLICATES_TICKETS.csv`, `DUPLICATES_TICKET_PAIRS.csv`.
- `PRIVACY_SCAN.md` - privacy check of this folder.
- `run.log` - every run; `scripts/` - every script that produced a number; `_work/` - intermediate files (no identifier values).

How it was profiled: Orion tables on a 1-in-20 PC sample (all rows of every PC whose hashed name falls in 1 of 20 buckets; row counts, date ranges and weekly counts are full-data);
ServiceNow tickets on the full data. Nothing outside this folder was changed or deleted.
