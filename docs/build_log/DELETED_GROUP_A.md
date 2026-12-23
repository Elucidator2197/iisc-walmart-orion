# Group A deleted (27 Oct 2026, on the user's instruction)

Deleted from the list in `docs/build_log/ARCHIVE_SPACE.md` section 2, group A. Before deleting, the duplicates were checked by SHA-256 against the kept copies, and the 51 files in `.git/objects/pack/` were confirmed to be all `tmp_pack_*`.

| id | deleted | kept copy or note |
|---|---|---|
| A1 | `.git/objects/pack/tmp_pack_*` (51 files), `.git/objects/1c/tmp_obj_htEftn` | the 2 commits and 851 loose objects are intact; `git count-objects -v`: garbage 0 |
| A2 | `_archive/runs/2026-10-25_11g/cache/` | rebuilt by the new frame builder |
| A3 | `_archive/runs/2026-10-24_11f/cache/` | rebuilt by the new frame builder |
| A4 | `_archive/AG3_prefinal/frame_R1.parquet` | `data/cases/frame_R1.parquet` (SHA-256 219699fc627e...) |
| A5 | `_archive/artifacts/model.joblib` | `_archive/models_old/v4/model.joblib` (SHA-256 1ae9740d1fa7...) |
| A6 | `data/incoming/snow_refresh_2026-10-24/snow_incidents_week_2026-W41.jsonl.gz`, `..._W42.jsonl.gz` | `data/raw/snow/incidents/2026-W41/` and `2026-W42/snow_refresh_2026-10-24.jsonl.gz` (SHA-256 b057f3433ecc..., ec48037bf7eb...) |
| A7 | `data/cases/sat_coverage_*.parquet` (4 files) | rebuilt on demand by `ew/cases/frame.py` (3-4 minutes per variant) |

Free disk: 18.36 GB before, 24.64 GB after (6.5 GB freed).
