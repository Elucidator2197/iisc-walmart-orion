# Data: not included, and where it is described

This repository holds code, configs, tests and documentation only. **No data is published**: no device telemetry, tickets, scores, models or reports. The rows carry device identifiers and ticket text, so they stay on the machine that built them.

## Where the schema and the definitions are

| question | file |
|---|---|
| Which tables exist, how many files, weeks and rows, which columns, their types and the share of rows filled (no values shown) | [DATA_CATALOG.md](DATA_CATALOG.md), with the same numbers as CSV in [data_catalog_tables.csv](data_catalog_tables.csv) and [data_catalog_columns.csv](data_catalog_columns.csv) |
| What each input group means, how the data is collected, ticket fields, normal values, data quality, where each number comes from | [build_log/DATA_DESCRIPTION_V1.md](build_log/DATA_DESCRIPTION_V1.md) |
| The raw source files, one section per table, with the use of each column | [reference/DATA_CATALOG.md](reference/DATA_CATALOG.md) |
| Label rules and the issue set | [reference/LABELS.md](reference/LABELS.md) |
| Train / calibration / test weeks | [reference/SPLITS.md](reference/SPLITS.md) |
| Assumptions made about the data | [reference/ASSUMPTIONS.md](reference/ASSUMPTIONS.md) |
| Column names, readings, cleaning rules and gate settings used by the code | [configs/data.yaml](../configs/data.yaml) |

## Layout the code expects

The code reads a local store under `data/store/` (git-ignored):

```
data/store/
  fleet/
    pcs.parquet, pcs_base.parquet, profile_history.parquet    one row per PC
    telemetry/<week>.parquet                                  daily readings, one file per ISO week
    extra/<source>__<table>/<week>.parquet                    the newer reading tables (events, battery, disk, Wi-Fi, drivers, ...)
  tickets_refresh_vpn1/
    <week>.parquet                                            ServiceNow tickets by week opened
    labels/<week>.parquet                                     issue labels per ticket and PC
    ticket_links.parquet                                      ticket to PC links
```

The table list with row counts and column types is in [DATA_CATALOG.md](DATA_CATALOG.md). The catalogue is generated from the stores by `python -m ew docs` (needs the data); it reads schemas and file statistics, never row values.

## Getting data

The pulls are the code in `src/ew/vpn/` (BigQuery for the device readings, ServiceNow for the tickets). They need access that is not part of this repository: credentials come from the environment or a git-ignored `.secrets/` folder, never from the code. The tests use a temporary root (`EW_ROOT`) and never the real folders; `make smoke`, `make run` and `make report` need the store.
