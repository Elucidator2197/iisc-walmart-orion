# data__incoming__snow_completeness__snow_completeness_D.jsonl_gz

- **Source id:** `data__incoming__snow_completeness__snow_completeness_D.jsonl_gz`  | **zone:** incoming  | **format:** jsonl (.jsonl.gz)
- **Files:** 1 (total 10.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/snow_completeness` (stem `snow_completeness_<D>`)
- **Rows (full data):** 16,728  | **Columns:** 89
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 4.2 s)

## What one row is

one row per `number` (distinct = rows = 16,728, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 16,728 | 16,728 | 0 | yes |
| record_url | 16,728 | 16,728 | 0 | yes |
| sys_id | 16,728 | 16,728 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-08-25 18:07:13 | 2026-08-26 23:59:55 | 16,728 | 0 | 1 | 1 | 16,728 / 16,728 / 16,728 | none |
| `sys_created_on` | date | 2026-08-26 00:00:00 | 2026-08-26 23:59:55 | 16,728 | 0 | 1 | 1 | 16,728 / 16,728 / 16,728 | none |
| `closed_at` | str | 2026-08-26 00:01:22 | 2026-10-23 18:44:41 | 16,728 | 0 | 9 | 9 | 69 / 223 / 8,321 | none |
| `promoted_on` | str | 2026-08-26 17:11:39 | 2026-08-26 21:07:50 | 16,728 | 0 | 1 | 1 | 3 / 3 / 3 | none |
| `proposed_on` | str | 2026-08-26 17:11:39 | 2026-08-26 21:07:50 | 16,728 | 0 | 1 | 1 | 3 / 3 / 3 | none |
| `reopened_time` | str | 2026-08-26 01:46:03 | 2026-10-07 14:27:15 | 16,728 | 0 | 7 | 7 | 2 / 3 / 239 | none |
| `resolved_at` | str | 2026-08-26 00:01:12 | 2026-10-23 18:39:38 | 16,728 | 0 | 9 | 9 | 30 / 214 / 12,115 | none |
| `sys_updated_on` | date | 2026-08-26 00:00:15 | 2026-10-23 21:37:16 | 16,728 | 0 | 9 | 9 | 102 / 249 / 8,383 | none |
| `u_function_last_worked` | str | 2026-08-10 04:00:00 | 2026-09-26 03:30:00 | 16,728 | 0 | 7 | 5 | 1 / 2 / 123 | 2026-W37, 2026-W38 |
| `u_issue_start` | str | 2025-07-21 05:00:00 | 2026-08-27 04:50:42 | 16,728 | 0 | 58 | 9 | 1 / 1 / 3,396 | 2025-W31, 2025-W32, 2025-W33, 2025-W36, 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W41, 2025-W42, 2025-W43, 2025-W44, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W04, 2026-W05, 2026-W06, 2026-W07, 2026-W08, 2026-W09, 2026-W10, 2026-W11, 2026-W12, 2026-W13, 2026-W14, 2026-W15, 2026-W16, 2026-W17, 2026-W19, 2026-W20, 2026-W21, 2026-W22 ... (+9 more; full list in weeks.csv) |
| `u_mitigation_time` | str | 2026-08-26 01:32:00 | 2026-09-03 12:58:56 | 16,728 | 0 | 2 | 2 | 3 / 61 / 61 | none |

Rows per ISO week for every date column: `dict/data__incoming__snow_completeness__snow_completeness_D.jsonl_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 16,728 |  | <id: 16,728 distinct> |
| `state` | VARCHAR | 0.00% | 6 |  | Closed (15,164) ; Assigned (736) ; Canceled (640) ; Resolved (87) ; Work in Progress (68) |
| `contact_type` | VARCHAR | 0.00% | 7 |  | <id: 7 distinct> |
| `impact` | VARCHAR | 0.00% | 4 |  | 3 - Moderate (6,829) ; 4 - Minor (5,556) ; 2 - Significant (3,679) ; 1 - Extensive (664) |
| `urgency` | VARCHAR | 0.00% | 4 |  | 3 - Medium (6,453) ; 4 - Low (5,652) ; 2 - High (3,837) ; 1 - Critical (786) |
| `priority` | VARCHAR | 0.00% | 5 |  | 5 - Very Low (5,717) ; 4 - Low (4,697) ; 3 - Medium (4,680) ; 2 - High (1,089) ; 1 - Critical (545) |
| `caller_id` | VARCHAR | 0.00% | 8,489 |  | <id: 8,489 distinct> |
| `u_on_behalf_of` | VARCHAR | 79.42% | 2,591 |  | <id: 2,591 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 983 |  | <string, 983 distinct; length 3/21/63> |
| `assigned_to` | VARCHAR | 36.75% | 2,004 |  | <id: 2,004 distinct> |
| `category` | VARCHAR | 0.03% | 23 |  | Application (7,596) ; Hardware (3,567) ; Monitoring (3,012) ; Access (844) ; AV / Conf room (373) |
| `subcategory` | VARCHAR | 36.01% | 95 |  | Error/Failure ; Backup failure ; Component Failure ; Alert ; Data |
| `cmdb_ci` | VARCHAR | 60.20% | 3,215 |  | <id: 3,215 distinct> |
| `u_ci_class_name` | VARCHAR | 0.09% | 94 |  | <id: 94 distinct> |
| `affected_application` | VARCHAR | 68.43% | 506 |  | <string, 506 distinct; length 0/0/80> |
| `sys_updated_by` | VARCHAR | 0.00% | 1,551 |  | <id: 1,551 distinct> |
| `sys_updated_on` | TIMESTAMP | 0.00% | 16,286 | 2026-08-26 00:00:15 .. 2026-10-23 21:37:16 | 2026-09-03 16:04:41 ; 2026-09-03 22:31:05 ; 2026-09-04 19:33:57 ; 2026-09-03 12:49:34 ; 2026-09-07 16:35:44 |
| `sys_created_by` | VARCHAR | 0.00% | 3,028 |  | <id: 3,028 distinct> |
| `sys_created_on` | TIMESTAMP | 0.00% | 14,133 | 2026-08-26 00:00:00 .. 2026-08-26 23:59:55 | 2026-08-26 21:01:31 ; 2026-08-26 21:00:04 ; 2026-08-26 21:54:06 ; 2026-08-26 22:02:55 ; 2026-08-26 20:59:56 |
| `opened_by` | VARCHAR | 21.87% | 3,028 |  | <id: 3,028 distinct> |
| `u_knowledge_id` | VARCHAR | 25.41% | 2,200 |  | <id: 2,200 distinct> |
| `u_major_incident` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_department_id` | VARCHAR | 16.41% | 5,595 |  | <id: 5,595 distinct> |
| `u_department_street` | VARCHAR | 17.07% | 5,304 |  | <id: 5,304 distinct> |
| `u_department_state` | VARCHAR | 17.07% | 186 |  | FL ; ON ; MEX ; WV ; CMX |
| `u_department_zip` | VARCHAR | 17.07% | 4,786 |  | <id: 4,786 distinct> |
| `u_department_city` | VARCHAR | 17.07% | 2,792 |  | <id: 2,792 distinct> |
| `u_department_contact` | VARCHAR | 35.19% | 3,891 |  | <id: 3,891 distinct> |
| `u_department_phone` | VARCHAR | 17.07% | 4,421 |  | <id: 4,421 distinct> |
| `u_serial_number` | VARCHAR | 74.42% | 3,007 |  | <id: 3,007 distinct> |
| `rfc` | VARCHAR | 99.96% | 7 |  | <id: 7 distinct> |
| `caused_by` | VARCHAR | 99.66% | 12 |  | <id: 12 distinct> |
| `parent_incident` | VARCHAR | 98.52% | 67 |  | <id: 67 distinct> |
| `problem_id` | VARCHAR | 92.00% | 349 |  | <string, 349 distinct; length 0/0/10> |
| `record_url` | VARCHAR | 0.00% | 16,728 |  | <text: length min 146 / median 146 / max 146> |
| `correlation_id` | VARCHAR | 59.83% | 6,721 |  | <id: 6,721 distinct> |
| `u_issue_start` | VARCHAR | 79.53% | 1,034 |  |  ; 2026-08-26 05:00:00 ; 2026-08-26 22:00:44 ; 2026-08-26 21:58:18 ; 2026-08-26 21:22:35 |
| `u_mitigation_time` | VARCHAR | 99.62% | 65 |  |  ; 2026-08-26 13:00:00 ; 2026-08-27 06:40:11 ; 2026-08-27 01:54:00 ; 2026-08-26 21:00:00 |
| `opened_at` | TIMESTAMP | 0.00% | 14,120 | 2026-08-25 18:07:13 .. 2026-08-26 23:59:55 | 2026-08-26 21:00:59 ; 2026-08-26 20:58:09 ; 2026-08-26 21:54:06 ; 2026-08-26 22:02:54 ; 2026-08-26 20:59:56 |
| `major_incident_state` | VARCHAR | 99.98% | 2 |  | <id: 2 distinct> |
| `business_impact` | VARCHAR | 99.84% | 18 |  | <text: length min 0 / median 0 / max 428> |
| `business_service` | VARCHAR | 99.98% | 2 |  |  (16,725) ; All (3) |
| `close_code` | VARCHAR | 5.27% | 13 |  | Solved (5,689) ; Integration (5,449) ; Solved Remotely (Permanently) (2,591) ; Solved Remotely (1,312) ; Closed/Resolved by Caller (555) |
| `closed_at` | VARCHAR | 5.52% | 15,393 |  | <id: 15,393 distinct> |
| `closed_by` | VARCHAR | 10.11% | 2,676 |  | <id: 2,676 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `company` | VARCHAR | 88.58% | 233 |  | <string, 233 distinct; length 0/0/39> |
| `hold_reason` | VARCHAR | 99.80% | 4 |  |  (16,695) ; Awaiting Problem (26) ; Awaiting Vendor (4) ; Awaiting User Info (3) |
| `promoted_by` | VARCHAR | 99.98% | 3 |  | <id: 3 distinct> |
| `promoted_on` | VARCHAR | 99.98% | 4 |  |  (16,725) ; 2026-08-26 17:11:39 (1) ; 2026-08-26 20:56:57 (1) ; 2026-08-26 21:07:50 (1) |
| `proposed_by` | VARCHAR | 99.99% | 2 |  | <id: 2 distinct> |
| `proposed_on` | VARCHAR | 99.98% | 4 |  |  (16,725) ; 2026-08-26 17:11:39 (1) ; 2026-08-26 20:56:57 (1) ; 2026-08-26 21:07:50 (1) |
| `reopened_by` | VARCHAR | 97.52% | 273 |  | <id: 273 distinct> |
| `reopened_time` | VARCHAR | 97.48% | 421 |  |  ; 2026-08-28 15:18:59 ; 2026-08-29 12:36:42 ; 2026-08-30 11:27:52 ; 2026-08-27 14:52:32 |
| `resolved_at` | VARCHAR | 9.10% | 14,259 |  | <id: 14,259 distinct> |
| `resolved_by` | VARCHAR | 25.44% | 2,191 |  | <id: 2,191 distinct> |
| `u_create_kb_article` | VARCHAR | 0.01% | 2 |  | No (16,724) ; Yes (2) |
| `u_ext_supplier` | VARCHAR | 99.02% | 18 |  |  (16,564) ; Century Link (59) ; AT&T (35) ; Comcast (21) ; Spectrum (14) |
| `u_ext_supplier_rltd` | VARCHAR | 0.00% | 2 |  | false (16,564) ; true (164) |
| `u_function_last_worked` | VARCHAR | 99.23% | 125 |  |  ; 2026-08-26 22:37:38 ; 2026-08-20 13:12:39 ; 2026-08-27 06:37:11 ; 2026-08-26 22:38:38 |
| `u_mi_manager` | VARCHAR | 99.87% | 13 |  | <id: 13 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.88% | 8 |  | <id: 8 distinct> |
| `u_pending_reason` | JSON | 100.00% | 0 |  | <nested> |
| `u_record_producer` | VARCHAR | 86.77% | 131 |  | <string, 131 distinct; length 0/0/73> |
| `u_request` | VARCHAR | 99.24% | 128 |  | <string, 128 distinct; length 0/0/11> |
| `u_requested_item` | VARCHAR | 99.24% | 128 |  | <string, 128 distinct; length 0/0/12> |
| `watch_list` | VARCHAR | 95.68% | 589 |  | <id: 589 distinct> |
| `u_reconvene_start` | VARCHAR | 100.00% | 1 |  |  (16,728) |
| `u_reconvene_approved` | VARCHAR | 0.00% | 1 |  | false (16,728) |
| `u_service_restored_time` | VARCHAR | 80.30% | 1,319 |  | <string, 1,319 distinct; length 0/0/14> |
| `u_time_to_engage` | VARCHAR | 99.76% | 32 |  | <string, 32 distinct; length 0/0/13> |
| `u_time_to_alert` | VARCHAR | 99.46% | 34 |  | <string, 34 distinct; length 0/0/13> |
| `u_time_to_confirm` | VARCHAR | 99.98% | 2 |  |  (16,725) ; 0 Seconds (3) |
| `u_time_to_mitigate` | VARCHAR | 99.97% | 5 |  |  (16,723) ; 13 Minutes (2) ; 33 Minutes (1) ; 40 Minutes (1) ; 70 Minutes (1) |
| `correlation_display` | VARCHAR | 98.65% | 225 |  | <string, 225 distinct; length 0/0/22> |
| `u_reconvene_requested` | VARCHAR | 0.00% | 1 |  | false (16,728) |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_major_incident_completion_time` | VARCHAR | 99.98% | 4 |  | <id: 4 distinct> |
| `u_time_to_escalate` | VARCHAR | 99.98% | 4 |  |  (16,725) ; 11 Minutes (1) ; 2 Minutes (1) ; 6 Minutes (1) |
| `u_opened_from` | VARCHAR | 91.72% | 1,379 |  | <string, 1,379 distinct; length 0/0/13> |
| `u_corporate_impacting_incident` | VARCHAR | 0.00% | 2 |  | <id: 2 distinct> |
| `attached_knowledge` | JSON | 100.00% | 0 |  | <nested> |
| `u_confidential` | VARCHAR | 0.00% | 2 |  | false (16,726) ; true (2) |
| `additional_assignee_list` | VARCHAR | 98.13% | 209 |  | <id: 209 distinct> |
| `group_list` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `user_input` | VARCHAR | 99.99% | 2 |  | <id: 2 distinct> |
| `u_function_impact_type` | VARCHAR | 99.98% | 1 |  | Down (3) |
| `sys_id` | VARCHAR | 0.00% | 16,728 |  | <id: 16,728 distinct> |
| `short_description` | VARCHAR | 0.00% | 10,327 |  | <text: length min 3 / median 62 / max 160> |
| `description` | VARCHAR | 4.77% | 15,613 |  | <text: length min 0 / median 256 / max 851729> |
| `close_notes` | VARCHAR | 10.71% | 11,021 |  | <text: length min 0 / median 53 / max 48538> |
| `cause` | VARCHAR | 94.75% | 515 |  | <text: length min 0 / median 0 / max 5380> |
| `work_notes` | VARCHAR | 7.35% | 15,456 |  | <text: length min 0 / median 159 / max 51181> |
| `comments` | VARCHAR | 6.25% | 15,642 |  | <text: length min 0 / median 107 / max 34100> |
| `u_business_impact_statement` | VARCHAR | 99.85% | 21 |  | <text: length min 0 / median 0 / max 294> |
| `u_callback_info` | VARCHAR | 92.80% | 1,081 |  | <text: length min 0 / median 0 / max 40> |
| `u_conference_info` | VARCHAR | 99.99% | 3 |  | <text: length min 0 / median 0 / max 356> |
| `u_mim_notes` | VARCHAR | 99.99% | 2 |  | <text: length min 0 / median 0 / max 1431> |
| `u_possible_root_cause` | VARCHAR | 100.00% | 1 |  | <text: length min 0 / median 0 / max 0> |
| `u_resolution_type` | VARCHAR | 7.56% | 29 |  | <text: length min 6 / median 11 / max 25> |
| `u_time_resolution_team_assembled` | VARCHAR | 99.56% | 74 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround_provided_ind` | VARCHAR | 0.00% | 2 |  | <text: length min 4 / median 5 / max 5> |
| `u_workaround_provided_dtm` | VARCHAR | 99.67% | 56 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround` | VARCHAR | 99.67% | 51 |  | <text: length min 0 / median 0 / max 1830> |
| `u_steps_to_replicate` | VARCHAR | 99.98% | 4 |  | <text: length min 0 / median 0 / max 83> |

Full table: `dict/data__incoming__snow_completeness__snow_completeness_D.jsonl_gz.columns.csv`.

## Anything odd

- `u_on_behalf_of`: 79.4% blank strings (not null)
- `assigned_to`: 36.8% blank strings (not null)
- `cmdb_ci`: 60.2% blank strings (not null)
- `affected_application`: 68.4% blank strings (not null)
- `opened_by`: 21.9% blank strings (not null)
- `u_knowledge_id`: 25.4% blank strings (not null)
- `u_major_incident`: constant column (one distinct value, 0.0% null)
- `u_major_incident`: 100.0% blank strings (not null)
- `u_department_id`: 16.4% blank strings (not null)
- `u_department_street`: 17.1% blank strings (not null)
- `u_department_state`: 17.1% blank strings (not null)
- `u_department_zip`: 17.1% blank strings (not null)
- `u_department_city`: 17.1% blank strings (not null)
- `u_department_contact`: 35.2% blank strings (not null)
- `u_department_phone`: 17.1% blank strings (not null)
- `u_serial_number`: 74.4% blank strings (not null)
- `rfc`: 100.0% blank strings (not null)
- `caused_by`: 99.7% blank strings (not null)
- `parent_incident`: 98.5% blank strings (not null)
- `problem_id`: 92.0% blank strings (not null)
- `correlation_id`: 59.8% blank strings (not null)
- `u_issue_start`: 79.5% blank strings (not null)
- `u_mitigation_time`: 99.6% blank strings (not null)
- `business_impact`: 99.8% blank strings (not null)
- `business_service`: 100.0% blank strings (not null)
- `closed_at`: 5.5% blank strings (not null)
- `closed_by`: 10.1% blank strings (not null)
- `cmdb_ci_business_app`: constant column (one distinct value, 0.0% null)
- `cmdb_ci_business_app`: 100.0% blank strings (not null)
- `company`: 88.6% blank strings (not null)
- `hold_reason`: 99.8% blank strings (not null)
- `promoted_by`: 100.0% blank strings (not null)
- `promoted_on`: 100.0% blank strings (not null)
- `proposed_by`: 100.0% blank strings (not null)
- `proposed_on`: 100.0% blank strings (not null)
- `reopened_by`: 97.5% blank strings (not null)
- `reopened_time`: 97.5% blank strings (not null)
- `resolved_at`: 9.1% blank strings (not null)
- `resolved_by`: 25.4% blank strings (not null)
- `u_ext_supplier`: 99.0% blank strings (not null)
- `u_function_last_worked`: 99.2% blank strings (not null)
- `u_mi_manager`: 99.9% blank strings (not null)
- `u_mi_manager_group`: 99.9% blank strings (not null)
- `u_pending_reason`: all values empty (null)
- `u_record_producer`: 86.8% blank strings (not null)
- `u_request`: 99.2% blank strings (not null)
- `u_requested_item`: 99.2% blank strings (not null)
- `watch_list`: 95.7% blank strings (not null)
- `u_reconvene_start`: constant column (one distinct value, 0.0% null)
- `u_reconvene_start`: 100.0% blank strings (not null)
- `u_reconvene_approved`: constant column (one distinct value, 0.0% null)
- `u_service_restored_time`: 80.3% blank strings (not null)
- `u_time_to_engage`: 99.8% blank strings (not null)
- `u_time_to_alert`: 99.5% blank strings (not null)
- `u_time_to_confirm`: 100.0% blank strings (not null)
- `u_time_to_mitigate`: 100.0% blank strings (not null)
- `correlation_display`: 98.6% blank strings (not null)
- `u_reconvene_requested`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: 100.0% blank strings (not null)
- `u_major_incident_completion_time`: 100.0% blank strings (not null)
- `u_time_to_escalate`: 100.0% blank strings (not null)
- `u_opened_from`: 91.7% blank strings (not null)
- `attached_knowledge`: all values empty (null)
- `additional_assignee_list`: 98.1% blank strings (not null)
- `group_list`: constant column (one distinct value, 0.0% null)
- `group_list`: 100.0% blank strings (not null)
- `user_input`: 100.0% blank strings (not null)
- `u_function_impact_type`: constant column (one distinct value, 100.0% null)
- `description`: 4.8% blank strings (not null)
- `close_notes`: 10.7% blank strings (not null)
- `cause`: 94.7% blank strings (not null)
- `work_notes`: 7.4% blank strings (not null)
- `comments`: 6.2% blank strings (not null)
- `u_business_impact_statement`: 99.9% blank strings (not null)
- `u_callback_info`: 92.8% blank strings (not null)
- `u_conference_info`: 100.0% blank strings (not null)
- `u_mim_notes`: 100.0% blank strings (not null)
- `u_possible_root_cause`: constant column (one distinct value, 0.0% null)
- `u_possible_root_cause`: 100.0% blank strings (not null)
- ... 12 more (see stats json)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan
