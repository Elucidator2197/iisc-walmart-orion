# data__incoming__snow_incidents_week_W_ext.jsonl_gz

- **Source id:** `data__incoming__snow_incidents_week_W_ext.jsonl_gz`  | **zone:** incoming  | **format:** jsonl (.jsonl.gz)
- **Files:** 1 (total 17.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming` (stem `snow_incidents_week_<W>_ext`)
- **Rows (full data):** 28,995  | **Columns:** 89
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 5.9 s)

## What one row is

one row per `number` (distinct = rows = 28,995, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 28,995 | 28,995 | 0 | yes |
| record_url | 28,995 | 28,995 | 0 | yes |
| sys_id | 28,995 | 28,995 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-10-21 23:41:37 | 2026-10-23 22:19:13 | 28,995 | 0 | 1 | 1 | 28,995 / 28,995 / 28,995 | none |
| `sys_created_on` | date | 2026-10-22 00:00:01 | 2026-10-23 22:19:13 | 28,995 | 0 | 1 | 1 | 28,995 / 28,995 / 28,995 | none |
| `closed_at` | str | 2026-10-22 00:01:08 | 2026-10-23 22:21:21 | 28,995 | 0 | 1 | 1 | 6,114 / 6,114 / 6,114 | none |
| `promoted_on` | str | 2026-10-22 15:20:47 | 2026-10-23 04:36:40 | 28,995 | 0 | 1 | 1 | 3 / 3 / 3 | none |
| `proposed_on` | str | 2026-10-22 15:20:47 | 2026-10-23 04:36:40 | 28,995 | 0 | 1 | 1 | 3 / 3 / 3 | none |
| `reopened_time` | str | 2026-10-22 02:19:57 | 2026-10-23 22:19:09 | 28,995 | 0 | 1 | 1 | 192 / 192 / 192 | none |
| `resolved_at` | str | 2026-10-22 00:01:06 | 2026-10-23 22:23:36 | 28,995 | 0 | 1 | 1 | 15,530 / 15,530 / 15,530 | none |
| `sys_updated_on` | date | 2026-10-22 00:00:19 | 2026-10-23 22:24:03 | 28,995 | 0 | 1 | 1 | 28,995 / 28,995 / 28,995 | none |
| `u_function_last_worked` | str | 2026-10-17 03:00:00 | 2026-10-24 21:00:00 | 28,995 | 0 | 2 | 2 | 1 / 226 / 226 | none |
| `u_issue_start` | str | 2025-05-09 05:00:00 | 2026-10-24 03:15:18 | 28,995 | 0 | 77 | 6 | 1 / 4 / 6,496 | 2025-W20, 2025-W21, 2025-W22, 2025-W23, 2025-W24, 2025-W25, 2025-W27, 2025-W28, 2025-W29, 2025-W30, 2025-W31, 2025-W32, 2025-W33, 2025-W34, 2025-W35, 2025-W36, 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W41, 2025-W42, 2025-W43, 2025-W44, 2025-W45, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W04, 2026-W05, 2026-W06, 2026-W07, 2026-W08 ... (+31 more; full list in weeks.csv) |
| `u_mitigation_time` | str | 2026-10-21 16:14:03 | 2026-10-24 00:05:00 | 28,995 | 0 | 1 | 1 | 115 / 115 / 115 | none |

Rows per ISO week for every date column: `dict/data__incoming__snow_incidents_week_W_ext.jsonl_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 28,995 |  | <id: 28,995 distinct> |
| `state` | VARCHAR | 0.00% | 6 |  | Resolved (10,213) ; Assigned (9,124) ; Closed (5,371) ; Work in Progress (2,628) ; Pending (916) |
| `contact_type` | VARCHAR | 0.01% | 7 |  | <id: 7 distinct> |
| `impact` | VARCHAR | 0.00% | 4 |  | 3 - Moderate (11,541) ; 4 - Minor (9,740) ; 2 - Significant (6,206) ; 1 - Extensive (1,508) |
| `urgency` | VARCHAR | 0.00% | 5 |  | 3 - Medium (10,283) ; 4 - Low (10,113) ; 2 - High (6,738) ; 1 - Critical (1,816) ; (5) (45) |
| `priority` | VARCHAR | 0.00% | 5 |  | 5 - Very Low (10,434) ; 3 - Medium (8,322) ; 4 - Low (7,113) ; 2 - High (1,819) ; 1 - Critical (1,307) |
| `caller_id` | VARCHAR | 0.00% | 14,227 |  | <id: 14,227 distinct> |
| `u_on_behalf_of` | VARCHAR | 78.71% | 4,350 |  | <id: 4,350 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 1,169 |  | <id: 1,169 distinct> |
| `assigned_to` | VARCHAR | 48.29% | 2,142 |  | <id: 2,142 distinct> |
| `category` | VARCHAR | 0.48% | 23 |  | Application (13,029) ; Hardware (5,951) ; Monitoring (5,707) ; Access (1,472) ; Network (493) |
| `subcategory` | VARCHAR | 58.22% | 91 |  | Alert ; Data ; Procedure ; Configuration ; Error/Failure |
| `cmdb_ci` | VARCHAR | 58.90% | 5,015 |  | <id: 5,015 distinct> |
| `u_ci_class_name` | VARCHAR | 0.08% | 106 |  | <id: 106 distinct> |
| `affected_application` | VARCHAR | 69.78% | 593 |  | <string, 593 distinct; length 0/0/92> |
| `sys_updated_by` | VARCHAR | 0.00% | 3,561 |  | <id: 3,561 distinct> |
| `sys_updated_on` | TIMESTAMP | 0.00% | 25,061 | 2026-10-22 00:00:19 .. 2026-10-23 22:24:03 | 2026-10-23 17:03:42 ; 2026-10-23 08:22:14 ; 2026-10-23 08:40:00 ; 2026-10-23 09:10:58 ; 2026-10-23 16:12:01 |
| `sys_created_by` | VARCHAR | 0.00% | 4,620 |  | <id: 4,620 distinct> |
| `sys_created_on` | TIMESTAMP | 0.00% | 24,730 | 2026-10-22 00:00:01 .. 2026-10-23 22:19:13 | 2026-10-23 15:10:30 ; 2026-10-23 08:22:14 ; 2026-10-23 04:26:39 ; 2026-10-23 05:42:04 ; 2026-10-23 06:07:29 |
| `opened_by` | VARCHAR | 22.10% | 4,620 |  | <id: 4,620 distinct> |
| `u_knowledge_id` | VARCHAR | 29.43% | 2,805 |  | <id: 2,805 distinct> |
| `u_major_incident` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_department_id` | VARCHAR | 18.79% | 7,370 |  | <id: 7,370 distinct> |
| `u_department_street` | VARCHAR | 19.31% | 6,971 |  | <id: 6,971 distinct> |
| `u_department_state` | VARCHAR | 19.31% | 186 |  | TX ;  ; IL ; AP ; WA |
| `u_department_zip` | VARCHAR | 19.31% | 6,310 |  | <id: 6,310 distinct> |
| `u_department_city` | VARCHAR | 19.31% | 3,380 |  | <id: 3,380 distinct> |
| `u_department_contact` | VARCHAR | 38.15% | 5,068 |  | <id: 5,068 distinct> |
| `u_department_phone` | VARCHAR | 19.32% | 5,825 |  | <id: 5,825 distinct> |
| `u_serial_number` | VARCHAR | 80.33% | 4,441 |  | <id: 4,441 distinct> |
| `rfc` | VARCHAR | 99.99% | 3 |  | <id: 3 distinct> |
| `caused_by` | VARCHAR | 99.64% | 15 |  | <id: 15 distinct> |
| `parent_incident` | VARCHAR | 98.80% | 103 |  | <id: 103 distinct> |
| `problem_id` | VARCHAR | 98.32% | 195 |  | <string, 195 distinct; length 0/0/10> |
| `record_url` | VARCHAR | 0.00% | 28,995 |  | <text: length min 146 / median 146 / max 146> |
| `correlation_id` | VARCHAR | 61.61% | 11,120 |  | <id: 11,120 distinct> |
| `u_issue_start` | VARCHAR | 77.55% | 2,340 |  | <id: 2,340 distinct> |
| `u_mitigation_time` | VARCHAR | 99.60% | 116 |  |  ; 2026-10-23 18:52:00 ; 2026-10-23 04:45:15 ; 2026-10-23 08:01:00 ; 2026-10-23 10:12:00 |
| `opened_at` | TIMESTAMP | 0.00% | 24,750 | 2026-10-21 23:41:37 .. 2026-10-23 22:19:13 | 2026-10-23 15:10:30 ; 2026-10-23 08:22:14 ; 2026-10-23 04:26:39 ; 2026-10-23 05:42:04 ; 2026-10-23 06:07:29 |
| `major_incident_state` | VARCHAR | 99.99% | 2 |  | <id: 2 distinct> |
| `business_impact` | VARCHAR | 99.78% | 43 |  | <text: length min 0 / median 0 / max 1100> |
| `business_service` | VARCHAR | 99.92% | 2 |  |  (28,972) ; All (23) |
| `close_code` | VARCHAR | 21.56% | 12 |  | Integration (10,734) ; Solved (6,373) ; Solved Remotely (Permanently) (3,408) ; Solved Remotely (1,178) ; Closed/Resolved by Caller (798) |
| `closed_at` | VARCHAR | 78.91% | 5,714 |  | <id: 5,714 distinct> |
| `closed_by` | VARCHAR | 78.91% | 857 |  | <id: 857 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `company` | VARCHAR | 87.76% | 361 |  | <string, 361 distinct; length 0/0/40> |
| `hold_reason` | VARCHAR | 96.84% | 5 |  |  (28,079) ; Awaiting User Info (683) ; Awaiting Vendor (137) ; Awaiting Problem (95) ; Awaiting Change (1) |
| `promoted_by` | VARCHAR | 99.99% | 3 |  | <id: 3 distinct> |
| `promoted_on` | VARCHAR | 99.99% | 4 |  |  (28,992) ; 2026-10-22 15:20:47 (1) ; 2026-10-22 20:38:42 (1) ; 2026-10-23 04:36:40 (1) |
| `proposed_by` | VARCHAR | 100.00% | 2 |  | <id: 2 distinct> |
| `proposed_on` | VARCHAR | 99.99% | 4 |  |  (28,992) ; 2026-10-22 15:20:47 (1) ; 2026-10-22 20:38:42 (1) ; 2026-10-23 04:36:40 (1) |
| `reopened_by` | VARCHAR | 99.35% | 152 |  | <id: 152 distinct> |
| `reopened_time` | VARCHAR | 99.34% | 193 |  |  ; 2026-10-23 16:47:31 ; 2026-10-23 14:41:33 ; 2026-10-23 12:33:29 ; 2026-10-23 18:10:06 |
| `resolved_at` | VARCHAR | 46.44% | 14,238 |  | <id: 14,238 distinct> |
| `resolved_by` | VARCHAR | 54.98% | 1,687 |  | <id: 1,687 distinct> |
| `u_create_kb_article` | VARCHAR | 0.00% | 2 |  | No (28,991) ; Yes (3) |
| `u_ext_supplier` | VARCHAR | 98.91% | 18 |  |  (28,678) ; Century Link (182) ; AT&T (59) ; Spectrum (18) ; Comcast (14) |
| `u_ext_supplier_rltd` | VARCHAR | 0.00% | 2 |  | false (28,678) ; true (317) |
| `u_function_last_worked` | VARCHAR | 99.22% | 228 |  |  ; 2026-10-23 08:16:24 ; 2026-10-23 14:30:00 ; 2026-10-23 04:35:15 ; 2026-10-23 07:02:00 |
| `u_mi_manager` | VARCHAR | 99.90% | 20 |  | <id: 20 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.90% | 9 |  | <id: 9 distinct> |
| `u_pending_reason` | JSON | 100.00% | 0 |  | <nested> |
| `u_record_producer` | VARCHAR | 86.60% | 139 |  | <string, 139 distinct; length 0/0/73> |
| `u_request` | VARCHAR | 99.62% | 111 |  | <string, 111 distinct; length 0/0/11> |
| `u_requested_item` | VARCHAR | 99.62% | 111 |  | <string, 111 distinct; length 0/0/12> |
| `watch_list` | VARCHAR | 96.36% | 834 |  | <text: length min 0 / median 0 / max 533> |
| `u_reconvene_start` | VARCHAR | 100.00% | 1 |  |  (28,995) |
| `u_reconvene_approved` | VARCHAR | 0.00% | 1 |  | false (28,995) |
| `u_service_restored_time` | VARCHAR | 84.86% | 1,192 |  | <string, 1,192 distinct; length 0/0/14> |
| `u_time_to_engage` | VARCHAR | 99.73% | 49 |  | <string, 49 distinct; length 0/0/12> |
| `u_time_to_alert` | VARCHAR | 99.44% | 40 |  | <string, 40 distinct; length 0/0/12> |
| `u_time_to_confirm` | VARCHAR | 99.99% | 2 |  |  (28,992) ; 0 Seconds (3) |
| `u_time_to_mitigate` | VARCHAR | 99.99% | 5 |  |  (28,991) ; 29 Minutes (1) ; 47 Minutes (1) ; 78 Minutes (1) ; 90 Minutes (1) |
| `correlation_display` | VARCHAR | 98.67% | 387 |  | <string, 387 distinct; length 0/0/22> |
| `u_reconvene_requested` | VARCHAR | 0.00% | 1 |  | false (28,995) |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_major_incident_completion_time` | VARCHAR | 99.99% | 3 |  | <id: 3 distinct> |
| `u_time_to_escalate` | VARCHAR | 99.99% | 4 |  |  (28,992) ; 172 Minutes (1) ; 39 Minutes (1) ; 86 Minutes (1) |
| `u_opened_from` | VARCHAR | 91.57% | 2,440 |  | <string, 2,440 distinct; length 0/0/13> |
| `u_corporate_impacting_incident` | VARCHAR | 0.00% | 1 |  | <id: 1 distinct> |
| `attached_knowledge` | JSON | 100.00% | 0 |  | <nested> |
| `u_confidential` | VARCHAR | 0.00% | 2 |  | false (28,990) ; true (5) |
| `additional_assignee_list` | VARCHAR | 99.15% | 115 |  | <id: 115 distinct> |
| `group_list` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `user_input` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_function_impact_type` | VARCHAR | 99.99% | 2 |  | Down (1) ; Slow (1) |
| `sys_id` | VARCHAR | 0.00% | 28,995 |  | <id: 28,995 distinct> |
| `short_description` | VARCHAR | 0.00% | 15,846 |  | <text: length min 0 / median 62 / max 160> |
| `description` | VARCHAR | 5.96% | 26,532 |  | <text: length min 0 / median 273 / max 58493> |
| `close_notes` | VARCHAR | 45.44% | 11,429 |  | <text: length min 0 / median 17 / max 25202> |
| `cause` | VARCHAR | 97.18% | 479 |  | <text: length min 0 / median 0 / max 1469> |
| `work_notes` | VARCHAR | 12.28% | 25,386 |  | <text: length min 0 / median 146 / max 251304> |
| `comments` | VARCHAR | 21.84% | 22,513 |  | <text: length min 0 / median 148 / max 85903> |
| `u_business_impact_statement` | VARCHAR | 99.90% | 25 |  | <text: length min 0 / median 0 / max 224> |
| `u_callback_info` | VARCHAR | 92.81% | 1,802 |  | <text: length min 0 / median 0 / max 40> |
| `u_conference_info` | VARCHAR | 100.00% | 2 |  | <text: length min 0 / median 0 / max 68> |
| `u_mim_notes` | VARCHAR | 100.00% | 1 |  | <text: length min 0 / median 0 / max 0> |
| `u_possible_root_cause` | VARCHAR | 100.00% | 1 |  | <text: length min 0 / median 0 / max 0> |
| `u_resolution_type` | VARCHAR | 23.70% | 30 |  | <text: length min 6 / median 11 / max 25> |
| `u_time_resolution_team_assembled` | VARCHAR | 99.52% | 140 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround_provided_ind` | VARCHAR | 0.00% | 2 |  | <text: length min 4 / median 5 / max 5> |
| `u_workaround_provided_dtm` | VARCHAR | 99.79% | 62 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround` | VARCHAR | 99.79% | 49 |  | <text: length min 0 / median 0 / max 1724> |
| `u_steps_to_replicate` | VARCHAR | 99.99% | 3 |  | <text: length min 0 / median 0 / max 119> |

Full table: `dict/data__incoming__snow_incidents_week_W_ext.jsonl_gz.columns.csv`.

## Anything odd

- `u_on_behalf_of`: 78.7% blank strings (not null)
- `assigned_to`: 48.3% blank strings (not null)
- `cmdb_ci`: 58.9% blank strings (not null)
- `affected_application`: 69.8% blank strings (not null)
- `opened_by`: 22.1% blank strings (not null)
- `u_knowledge_id`: 29.4% blank strings (not null)
- `u_major_incident`: constant column (one distinct value, 0.0% null)
- `u_major_incident`: 100.0% blank strings (not null)
- `u_department_id`: 18.8% blank strings (not null)
- `u_department_street`: 19.3% blank strings (not null)
- `u_department_state`: 19.3% blank strings (not null)
- `u_department_zip`: 19.3% blank strings (not null)
- `u_department_city`: 19.3% blank strings (not null)
- `u_department_contact`: 38.2% blank strings (not null)
- `u_department_phone`: 19.3% blank strings (not null)
- `u_serial_number`: 80.3% blank strings (not null)
- `rfc`: 100.0% blank strings (not null)
- `caused_by`: 99.6% blank strings (not null)
- `parent_incident`: 98.8% blank strings (not null)
- `problem_id`: 98.3% blank strings (not null)
- `correlation_id`: 61.6% blank strings (not null)
- `u_issue_start`: 77.5% blank strings (not null)
- `u_mitigation_time`: 99.6% blank strings (not null)
- `business_impact`: 99.8% blank strings (not null)
- `business_service`: 99.9% blank strings (not null)
- `closed_at`: 78.9% blank strings (not null)
- `closed_by`: 78.9% blank strings (not null)
- `cmdb_ci_business_app`: constant column (one distinct value, 0.0% null)
- `cmdb_ci_business_app`: 100.0% blank strings (not null)
- `company`: 87.8% blank strings (not null)
- `hold_reason`: 96.8% blank strings (not null)
- `promoted_by`: 100.0% blank strings (not null)
- `promoted_on`: 100.0% blank strings (not null)
- `proposed_by`: 100.0% blank strings (not null)
- `proposed_on`: 100.0% blank strings (not null)
- `reopened_by`: 99.4% blank strings (not null)
- `reopened_time`: 99.3% blank strings (not null)
- `resolved_at`: 46.4% blank strings (not null)
- `resolved_by`: 55.0% blank strings (not null)
- `u_ext_supplier`: 98.9% blank strings (not null)
- `u_function_last_worked`: 99.2% blank strings (not null)
- `u_mi_manager`: 99.9% blank strings (not null)
- `u_mi_manager_group`: 99.9% blank strings (not null)
- `u_pending_reason`: all values empty (null)
- `u_record_producer`: 86.6% blank strings (not null)
- `u_request`: 99.6% blank strings (not null)
- `u_requested_item`: 99.6% blank strings (not null)
- `watch_list`: 96.4% blank strings (not null)
- `u_reconvene_start`: constant column (one distinct value, 0.0% null)
- `u_reconvene_start`: 100.0% blank strings (not null)
- `u_reconvene_approved`: constant column (one distinct value, 0.0% null)
- `u_service_restored_time`: 84.9% blank strings (not null)
- `u_time_to_engage`: 99.7% blank strings (not null)
- `u_time_to_alert`: 99.4% blank strings (not null)
- `u_time_to_confirm`: 100.0% blank strings (not null)
- `u_time_to_mitigate`: 100.0% blank strings (not null)
- `correlation_display`: 98.7% blank strings (not null)
- `u_reconvene_requested`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: 100.0% blank strings (not null)
- `u_major_incident_completion_time`: 100.0% blank strings (not null)
- `u_time_to_escalate`: 100.0% blank strings (not null)
- `u_opened_from`: 91.6% blank strings (not null)
- `u_corporate_impacting_incident`: constant column (one distinct value, 0.0% null)
- `attached_knowledge`: all values empty (null)
- `additional_assignee_list`: 99.1% blank strings (not null)
- `group_list`: constant column (one distinct value, 0.0% null)
- `group_list`: 100.0% blank strings (not null)
- `user_input`: constant column (one distinct value, 0.0% null)
- `user_input`: 100.0% blank strings (not null)
- `short_description`: 0.0% blank strings (not null)
- `description`: 6.0% blank strings (not null)
- `close_notes`: 45.4% blank strings (not null)
- `cause`: 97.2% blank strings (not null)
- `work_notes`: 12.3% blank strings (not null)
- `comments`: 21.8% blank strings (not null)
- `u_business_impact_statement`: 99.9% blank strings (not null)
- `u_callback_info`: 92.8% blank strings (not null)
- `u_conference_info`: 100.0% blank strings (not null)
- `u_mim_notes`: constant column (one distinct value, 0.0% null)
- ... 16 more (see stats json)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan
