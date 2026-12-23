# Privacy

*What is sensitive, what is masked when, and how the final clean export is made (2026-10-22). Settings:
`configs/privacy.yaml`; code: `src/orion_ew/common/anonymise.py` (salted hashes), `src/orion_ew/common/privacy.py`
(scan), `src/orion_ew/common/textmask.py` (text masking), `scripts/privacy_scan.py`, `scripts/export_clean_repo.py`.*

## What is sensitive

| kind | examples | where defined |
|---|---|---|
| personal columns | caller, assignee, resolver and other people on a ticket; department contact details; journal text (comments, work notes); logged-in and primary user, device IP, gateway, DNS, FQDN, MAC, DHCP address | `configs/privacy.yaml` `personal:` |
| identifiers | ticket number, sys_id, CI name, serial number, computer name and id, hostname, hardware id | `identifiers:` |
| free text | title, description, close notes, event messages - may mention people, hostnames or ticket numbers | `free_text:` |
| secrets | ServiceNow and BigQuery credentials, the hash salt (`.secrets/`), cloud project and dataset names (`configs/bigquery.yaml`) | `never_share:` |

## When what is masked

| phase | files | rule |
|---|---|---|
| **Local work (now, until Prompt 9)** | `data/`, `artifacts/`, `models/`, `runs/`, `logs/`, label sheets | Every column is kept; real ticket numbers and PC names may appear in local files (e.g. the `ticket_number` column added to the label sheets on 22 Oct). These folders are on the never-share list: never committed, exported or put in a review pack. |
| **Model inputs** | `data/features/`, examples | Personal columns enter only as derived counts and codes (distinct users, hostname-pattern code, IP-range code, earlier tickets of the same callers); no name, user ID or address is stored. Work notes and close notes may decide labels but are never model inputs (`labels.model_text`). |
| **Anything shared** (docs, reports, review packs, the API, dashboards shown to others) | `docs/`, `outputs/thesis/results/`, `outputs/review_pack/`, `reports/` | Devices and tickets only as salted hashes (`pc_` / `dev_` / `inc_` + 12 hex characters, `anonymise.key`); ticket text only masked (label review material: `textmask.masker`, which keeps frequent ticket words that are not names, hostnames or serials, numbers -> `#`, everything else -> `▪`; the external review pack: `scripts/build_review_pack.py`); counts and aggregates otherwise. The API returns hashed device keys only and listens on 127.0.0.1. |
| **Privacy scan (Prompt 9, once)** | the `scan:` list of `configs/privacy.yaml` plus any folder passed with `--path` | `python3 scripts/privacy_scan.py --out runs/<date>_privacy_scan/report.md`: looks for the values of every identifier and personal column in the store, e-mail and IP / MAC addresses, cloud project and dataset names, the local user name and absolute paths; reports counts only, never the values. The `reports` stage of `run_all.py` runs it last. |
| **Final clean export** | a new folder outside the project | see below |

The salt (`.secrets/anon_salt`) is created once (`python -m orion_ew.common.anonymise --init`) and never recreated
silently (v4 P7): hashed IDs in every report depend on it. Never print or copy it.

## Final clean export

1. Run the privacy scan; fix every finding in shared files (0 findings required).
2. `python3 scripts/export_clean_repo.py --dest ../orion_clean_export` copies `src/`, `research/`, `app/`,
   `configs/`, `scripts/`, the docs (without `docs/old`), README, requirements and the run scripts. It never copies
   `data/`, `artifacts/`, `outputs/`, `demo/`, `logs/`, `models/`, `runs/`, `reports/`, `archive/`, `notebooks/`,
   `.secrets/`, caches, any data file (.parquet, .jsonl, .joblib, .pkl, .npy, .csv, .gz) or any file over 2 MB; nothing
   is moved or deleted. It then scans every copied text file (salt, keys, tokens, hostnames) and writes
   `EXPORT_CHECK.md` in the export.
3. The never-share configs (`configs/bigquery.yaml`, `configs/servicenow.yaml`, `configs/local.yaml`) stay behind.
4. Planned, not written yet: a cleanup step that writes new copies of `data/daily/` and `data/tickets/` without the
   `personal:` columns (raw files are never edited) and re-runs the scan.
