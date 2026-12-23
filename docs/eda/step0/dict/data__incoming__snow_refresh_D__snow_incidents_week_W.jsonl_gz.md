# data__incoming__snow_refresh_D__snow_incidents_week_W.jsonl_gz

- **Source id:** `data__incoming__snow_refresh_D__snow_incidents_week_W.jsonl_gz`  | **zone:** incoming  | **format:** jsonl (.jsonl.gz)
- **Files:** 1 (total 29.7 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/snow_refresh_<D>` (stem `snow_incidents_week_<W>`)
- **Rows (full data):** 46,931  | **Columns:** 89
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 8.4 s)

## What one row is

one row per `number` (distinct = rows = 46,931, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 46,931 | 46,931 | 0 | yes |
| record_url | 46,931 | 46,931 | 0 | yes |
| sys_id | 46,931 | 46,931 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-10-18 23:53:15 | 2026-10-21 23:59:52 | 46,931 | 0 | 2 | 2 | 2 / 46,929 / 46,929 | none |
| `sys_created_on` | date | 2026-10-19 00:00:02 | 2026-10-21 23:59:52 | 46,931 | 0 | 1 | 1 | 46,931 / 46,931 / 46,931 | none |
| `closed_at` | str | 2026-10-19 00:01:28 | 2026-10-23 22:12:48 | 46,931 | 0 | 1 | 1 | 12,087 / 12,087 / 12,087 | none |
| `promoted_on` | str | 2026-10-19 14:17:51 | 2026-10-21 16:08:11 | 46,931 | 0 | 1 | 1 | 11 / 11 / 11 | none |
| `proposed_on` | str | 2026-10-19 14:17:51 | 2026-10-21 16:08:11 | 46,931 | 0 | 1 | 1 | 11 / 11 / 11 | none |
| `reopened_time` | str | 2026-10-19 01:55:49 | 2026-10-23 22:13:58 | 46,931 | 0 | 1 | 1 | 670 / 670 / 670 | none |
| `resolved_at` | str | 2026-10-19 00:01:20 | 2026-10-23 22:14:17 | 46,931 | 0 | 1 | 1 | 33,648 / 33,648 / 33,648 | none |
| `sys_updated_on` | date | 2026-10-19 00:00:24 | 2026-10-23 22:15:05 | 46,931 | 0 | 1 | 1 | 46,931 / 46,931 / 46,931 | none |
| `u_function_last_worked` | str | 2026-10-14 14:09:00 | 2026-10-25 04:00:00 | 46,931 | 0 | 2 | 2 | 6 / 327 / 327 | none |
| `u_issue_start` | str | 2025-05-16 05:00:00 | 2026-10-22 04:54:16 | 46,931 | 0 | 76 | 12 | 1 / 1 / 9,867 | 2025-W21, 2025-W23, 2025-W24, 2025-W25, 2025-W26, 2025-W27, 2025-W28, 2025-W29, 2025-W30, 2025-W31, 2025-W32, 2025-W33, 2025-W34, 2025-W35, 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W41, 2025-W42, 2025-W43, 2025-W44, 2025-W45, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W05, 2026-W06, 2026-W07, 2026-W08, 2026-W09, 2026-W10, 2026-W12 ... (+24 more; full list in weeks.csv) |
| `u_mitigation_time` | str | 2026-10-17 13:30:00 | 2026-10-22 13:43:00 | 46,931 | 0 | 2 | 2 | 1 / 198 / 198 | none |

Rows per ISO week for every date column: `dict/data__incoming__snow_refresh_D__snow_incidents_week_W.jsonl_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 46,931 |  | <id: 46,931 distinct> |
| `state` | VARCHAR | 0.00% | 6 |  | Resolved (23,176) ; Closed (10,576) ; Assigned (7,491) ; Work in Progress (2,609) ; Pending (1,572) |
| `contact_type` | VARCHAR | 0.00% | 7 |  | <id: 7 distinct> |
| `impact` | VARCHAR | 0.00% | 4 |  | 3 - Moderate (19,148) ; 4 - Minor (15,329) ; 2 - Significant (10,443) ; 1 - Extensive (2,011) |
| `urgency` | VARCHAR | 0.00% | 5 |  | 3 - Medium (17,582) ; 4 - Low (15,544) ; 2 - High (10,989) ; 1 - Critical (2,784) ; (5) (32) |
| `priority` | VARCHAR | 0.00% | 5 |  | 5 - Very Low (15,880) ; 3 - Medium (13,536) ; 4 - Low (12,570) ; 2 - High (3,193) ; 1 - Critical (1,752) |
| `caller_id` | VARCHAR | 0.00% | 21,761 |  | <id: 21,761 distinct> |
| `u_on_behalf_of` | VARCHAR | 77.80% | 7,006 |  | <id: 7,006 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 1,323 |  | <id: 1,323 distinct> |
| `assigned_to` | VARCHAR | 40.84% | 2,754 |  | <id: 2,754 distinct> |
| `category` | VARCHAR | 0.19% | 22 |  | Application (21,156) ; Hardware (10,297) ; Monitoring (8,368) ; Access (2,626) ; Network (977) |
| `subcategory` | VARCHAR | 47.64% | 100 |  | Alert ; Change ; Data ; Performance ; Error/Failure |
| `cmdb_ci` | VARCHAR | 60.16% | 7,596 |  | <id: 7,596 distinct> |
| `u_ci_class_name` | VARCHAR | 0.07% | 110 |  | <id: 110 distinct> |
| `affected_application` | VARCHAR | 68.53% | 684 |  | <string, 684 distinct; length 0/0/89> |
| `sys_updated_by` | VARCHAR | 0.00% | 5,050 |  | <id: 5,050 distinct> |
| `sys_updated_on` | TIMESTAMP | 0.00% | 42,733 | 2026-10-19 00:00:24 .. 2026-10-23 22:15:05 | 2026-10-21 21:26:54 ; 2026-10-20 10:22:24 ; 2026-10-22 19:06:22 ; 2026-10-20 06:33:17 ; 2026-10-20 21:01:23 |
| `sys_created_by` | VARCHAR | 0.00% | 7,143 |  | <id: 7,143 distinct> |
| `sys_created_on` | TIMESTAMP | 0.00% | 40,014 | 2026-10-19 00:00:02 .. 2026-10-21 23:59:52 | 2026-10-21 21:26:47 ; 2026-10-20 07:40:35 ; 2026-10-21 14:09:12 ; 2026-10-20 05:28:11 ; 2026-10-20 20:26:20 |
| `opened_by` | VARCHAR | 21.34% | 7,143 |  | <id: 7,143 distinct> |
| `u_knowledge_id` | VARCHAR | 27.13% | 3,398 |  | <id: 3,398 distinct> |
| `u_major_incident` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_department_id` | VARCHAR | 17.72% | 8,929 |  | <id: 8,929 distinct> |
| `u_department_street` | VARCHAR | 18.29% | 8,432 |  | <id: 8,432 distinct> |
| `u_department_state` | VARCHAR | 18.29% | 188 |  | TX ; GA ; PA ; TN ; CA |
| `u_department_zip` | VARCHAR | 18.29% | 7,491 |  | <id: 7,491 distinct> |
| `u_department_city` | VARCHAR | 18.29% | 3,781 |  | <id: 3,781 distinct> |
| `u_department_contact` | VARCHAR | 37.83% | 5,859 |  | <id: 5,859 distinct> |
| `u_department_phone` | VARCHAR | 18.29% | 6,950 |  | <id: 6,950 distinct> |
| `u_serial_number` | VARCHAR | 77.36% | 7,216 |  | <id: 7,216 distinct> |
| `rfc` | VARCHAR | 99.98% | 8 |  | <id: 8 distinct> |
| `caused_by` | VARCHAR | 99.77% | 13 |  | <id: 13 distinct> |
| `parent_incident` | VARCHAR | 97.04% | 201 |  | <id: 201 distinct> |
| `problem_id` | VARCHAR | 95.72% | 438 |  | <string, 438 distinct; length 0/0/10> |
| `record_url` | VARCHAR | 0.00% | 46,931 |  | <text: length min 146 / median 146 / max 146> |
| `correlation_id` | VARCHAR | 61.55% | 18,034 |  | <id: 18,034 distinct> |
| `u_issue_start` | VARCHAR | 78.74% | 3,803 |  | <id: 3,803 distinct> |
| `u_mitigation_time` | VARCHAR | 99.58% | 199 |  |  ; 2026-10-20 17:45:32 ; 2026-10-21 01:17:30 ; 2026-10-20 15:09:00 ; 2026-10-21 14:46:00 |
| `opened_at` | TIMESTAMP | 0.00% | 40,080 | 2026-10-18 23:53:15 .. 2026-10-21 23:59:52 | 2026-10-21 21:26:47 ; 2026-10-20 07:40:35 ; 2026-10-21 14:09:12 ; 2026-10-20 05:28:11 ; 2026-10-20 20:26:20 |
| `major_incident_state` | VARCHAR | 99.98% | 2 |  | <id: 2 distinct> |
| `business_impact` | VARCHAR | 99.84% | 53 |  | <text: length min 0 / median 0 / max 1094> |
| `business_service` | VARCHAR | 99.94% | 2 |  |  (46,903) ; All (28) |
| `close_code` | VARCHAR | 14.11% | 12 |  | Integration (15,547) ; Solved (13,371) ; Solved Remotely (Permanently) (5,995) ; Solved Remotely (2,794) ; Closed/Resolved by Caller (1,428) |
| `closed_at` | VARCHAR | 74.25% | 11,306 |  | <id: 11,306 distinct> |
| `closed_by` | VARCHAR | 74.25% | 1,924 |  | <id: 1,924 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `company` | VARCHAR | 87.58% | 576 |  | <string, 576 distinct; length 0/0/43> |
| `hold_reason` | VARCHAR | 96.65% | 5 |  |  (45,359) ; Awaiting User Info (1,217) ; Awaiting Problem (204) ; Awaiting Vendor (149) ; Awaiting Change (2) |
| `promoted_by` | VARCHAR | 99.98% | 4 |  | <id: 4 distinct> |
| `promoted_on` | VARCHAR | 99.98% | 12 |  |  (46,920) ; 2026-10-19 14:17:51 (1) ; 2026-10-19 16:56:07 (1) ; 2026-10-19 18:20:40 (1) ; 2026-10-19 21:42:41 (1) |
| `proposed_by` | VARCHAR | 100.00% | 3 |  | <id: 3 distinct> |
| `proposed_on` | VARCHAR | 99.98% | 12 |  |  (46,920) ; 2026-10-19 14:17:51 (1) ; 2026-10-19 16:56:07 (1) ; 2026-10-19 18:20:40 (1) ; 2026-10-19 21:42:41 (1) |
| `reopened_by` | VARCHAR | 98.59% | 477 |  | <id: 477 distinct> |
| `reopened_time` | VARCHAR | 98.57% | 670 |  |  ; 2026-10-22 19:30:20 ; 2026-10-21 22:00:34 ; 2026-10-22 12:53:14 ; 2026-10-20 13:27:29 |
| `resolved_at` | VARCHAR | 28.30% | 30,979 |  | <id: 30,979 distinct> |
| `resolved_by` | VARCHAR | 39.37% | 2,603 |  | <id: 2,603 distinct> |
| `u_create_kb_article` | VARCHAR | 0.01% | 2 |  | No (46,917) ; Yes (7) |
| `u_ext_supplier` | VARCHAR | 98.85% | 32 |  | <string, 32 distinct; length 0/0/30> |
| `u_ext_supplier_rltd` | VARCHAR | 0.00% | 2 |  | false (46,390) ; true (541) |
| `u_function_last_worked` | VARCHAR | 99.29% | 306 |  |  ; 2026-10-22 04:00:00 ; 2026-10-21 17:00:00 ; 2026-10-21 13:16:12 ; 2026-10-21 21:44:11 |
| `u_mi_manager` | VARCHAR | 99.92% | 20 |  | <id: 20 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.92% | 10 |  | <id: 10 distinct> |
| `u_pending_reason` | JSON | 100.00% | 0 |  | <nested> |
| `u_record_producer` | VARCHAR | 85.85% | 165 |  | <string, 165 distinct; length 0/0/73> |
| `u_request` | VARCHAR | 99.35% | 305 |  | <string, 305 distinct; length 0/0/11> |
| `u_requested_item` | VARCHAR | 99.35% | 306 |  | <string, 306 distinct; length 0/0/12> |
| `watch_list` | VARCHAR | 96.12% | 1,392 |  | <text: length min 0 / median 0 / max 1561> |
| `u_reconvene_start` | VARCHAR | 100.00% | 1 |  |  (46,931) |
| `u_reconvene_approved` | VARCHAR | 0.00% | 1 |  | false (46,931) |
| `u_service_restored_time` | VARCHAR | 82.75% | 2,222 |  | <string, 2,222 distinct; length 0/0/14> |
| `u_time_to_engage` | VARCHAR | 99.76% | 60 |  | <string, 60 distinct; length 0/0/12> |
| `u_time_to_alert` | VARCHAR | 99.60% | 72 |  | <string, 72 distinct; length 0/0/13> |
| `u_time_to_confirm` | VARCHAR | 99.98% | 2 |  |  (46,920) ; 0 Seconds (11) |
| `u_time_to_mitigate` | VARCHAR | 99.97% | 15 |  |  (46,917) ; 100 Minutes (1) ; 10202 Minutes (1) ; 106 Minutes (1) ; 114 Minutes (1) |
| `correlation_display` | VARCHAR | 98.57% | 670 |  | <string, 670 distinct; length 0/0/22> |
| `u_reconvene_requested` | VARCHAR | 0.00% | 1 |  | false (46,931) |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_major_incident_completion_time` | VARCHAR | 99.98% | 12 |  | <id: 12 distinct> |
| `u_time_to_escalate` | VARCHAR | 99.98% | 11 |  |  (46,920) ; 37 Minutes (2) ; 18 Minutes (1) ; 27 Minutes (1) ; 28 Minutes (1) |
| `u_opened_from` | VARCHAR | 91.34% | 4,060 |  | <string, 4,060 distinct; length 0/0/13> |
| `u_corporate_impacting_incident` | VARCHAR | 0.00% | 1 |  | <id: 1 distinct> |
| `attached_knowledge` | JSON | 100.00% | 0 |  | <nested> |
| `u_confidential` | VARCHAR | 0.00% | 2 |  | false (46,924) ; true (7) |
| `additional_assignee_list` | VARCHAR | 98.65% | 282 |  | <id: 282 distinct> |
| `group_list` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `user_input` | VARCHAR | 99.99% | 6 |  | <id: 6 distinct> |
| `u_function_impact_type` | VARCHAR | 99.98% | 2 |  | Intermittent (6) ; Down (5) |
| `sys_id` | VARCHAR | 0.00% | 46,931 |  | <id: 46,931 distinct> |
| `short_description` | VARCHAR | 0.01% | 24,512 |  | <text: length min 0 / median 62 / max 160> |
| `description` | VARCHAR | 5.28% | 43,217 |  | <text: length min 0 / median 258 / max 169399> |
| `close_notes` | VARCHAR | 27.47% | 24,066 |  | <text: length min 0 / median 52 / max 47342> |
| `cause` | VARCHAR | 96.09% | 809 |  | <text: length min 0 / median 0 / max 13737> |
| `work_notes` | VARCHAR | 9.48% | 42,295 |  | <text: length min 0 / median 160 / max 59776> |
| `comments` | VARCHAR | 14.42% | 39,811 |  | <text: length min 0 / median 162 / max 50446> |
| `u_business_impact_statement` | VARCHAR | 99.89% | 48 |  | <text: length min 0 / median 0 / max 574> |
| `u_callback_info` | VARCHAR | 92.90% | 2,784 |  | <text: length min 0 / median 0 / max 40> |
| `u_conference_info` | VARCHAR | 99.99% | 6 |  | <text: length min 0 / median 0 / max 303> |
| `u_mim_notes` | VARCHAR | 99.99% | 8 |  | <text: length min 0 / median 0 / max 2343> |
| `u_possible_root_cause` | VARCHAR | 100.00% | 1 |  | <text: length min 0 / median 0 / max 0> |
| `u_resolution_type` | VARCHAR | 16.81% | 31 |  | <text: length min 6 / median 11 / max 25> |
| `u_time_resolution_team_assembled` | VARCHAR | 99.50% | 235 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround_provided_ind` | VARCHAR | 0.00% | 2 |  | <text: length min 4 / median 5 / max 5> |
| `u_workaround_provided_dtm` | VARCHAR | 99.80% | 94 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround` | VARCHAR | 99.80% | 68 |  | <text: length min 0 / median 0 / max 3758> |
| `u_steps_to_replicate` | VARCHAR | 99.98% | 8 |  | <text: length min 0 / median 0 / max 70> |

Full table: `dict/data__incoming__snow_refresh_D__snow_incidents_week_W.jsonl_gz.columns.csv`.

## Anything odd

- `u_on_behalf_of`: 77.8% blank strings (not null)
- `assigned_to`: 40.8% blank strings (not null)
- `cmdb_ci`: 60.2% blank strings (not null)
- `affected_application`: 68.5% blank strings (not null)
- `opened_by`: 21.3% blank strings (not null)
- `u_knowledge_id`: 27.1% blank strings (not null)
- `u_major_incident`: constant column (one distinct value, 0.0% null)
- `u_major_incident`: 100.0% blank strings (not null)
- `u_department_id`: 17.7% blank strings (not null)
- `u_department_street`: 18.3% blank strings (not null)
- `u_department_state`: 18.3% blank strings (not null)
- `u_department_zip`: 18.3% blank strings (not null)
- `u_department_city`: 18.3% blank strings (not null)
- `u_department_contact`: 37.8% blank strings (not null)
- `u_department_phone`: 18.3% blank strings (not null)
- `u_serial_number`: 77.4% blank strings (not null)
- `rfc`: 100.0% blank strings (not null)
- `caused_by`: 99.8% blank strings (not null)
- `parent_incident`: 97.0% blank strings (not null)
- `problem_id`: 95.7% blank strings (not null)
- `correlation_id`: 61.6% blank strings (not null)
- `u_issue_start`: 78.7% blank strings (not null)
- `u_mitigation_time`: 99.6% blank strings (not null)
- `business_impact`: 99.8% blank strings (not null)
- `business_service`: 99.9% blank strings (not null)
- `closed_at`: 74.2% blank strings (not null)
- `closed_by`: 74.2% blank strings (not null)
- `cmdb_ci_business_app`: constant column (one distinct value, 0.0% null)
- `cmdb_ci_business_app`: 100.0% blank strings (not null)
- `company`: 87.6% blank strings (not null)
- `hold_reason`: 96.7% blank strings (not null)
- `promoted_by`: 100.0% blank strings (not null)
- `promoted_on`: 100.0% blank strings (not null)
- `proposed_by`: 100.0% blank strings (not null)
- `proposed_on`: 100.0% blank strings (not null)
- `reopened_by`: 98.6% blank strings (not null)
- `reopened_time`: 98.6% blank strings (not null)
- `resolved_at`: 28.3% blank strings (not null)
- `resolved_by`: 39.4% blank strings (not null)
- `u_ext_supplier`: 98.8% blank strings (not null)
- `u_function_last_worked`: 99.3% blank strings (not null)
- `u_mi_manager`: 99.9% blank strings (not null)
- `u_mi_manager_group`: 99.9% blank strings (not null)
- `u_pending_reason`: all values empty (null)
- `u_record_producer`: 85.8% blank strings (not null)
- `u_request`: 99.4% blank strings (not null)
- `u_requested_item`: 99.3% blank strings (not null)
- `watch_list`: 96.1% blank strings (not null)
- `u_reconvene_start`: constant column (one distinct value, 0.0% null)
- `u_reconvene_start`: 100.0% blank strings (not null)
- `u_reconvene_approved`: constant column (one distinct value, 0.0% null)
- `u_service_restored_time`: 82.7% blank strings (not null)
- `u_time_to_engage`: 99.8% blank strings (not null)
- `u_time_to_alert`: 99.6% blank strings (not null)
- `u_time_to_confirm`: 100.0% blank strings (not null)
- `u_time_to_mitigate`: 100.0% blank strings (not null)
- `correlation_display`: 98.6% blank strings (not null)
- `u_reconvene_requested`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: 100.0% blank strings (not null)
- `u_major_incident_completion_time`: 100.0% blank strings (not null)
- `u_time_to_escalate`: 100.0% blank strings (not null)
- `u_opened_from`: 91.3% blank strings (not null)
- `u_corporate_impacting_incident`: constant column (one distinct value, 0.0% null)
- `attached_knowledge`: all values empty (null)
- `additional_assignee_list`: 98.7% blank strings (not null)
- `group_list`: constant column (one distinct value, 0.0% null)
- `group_list`: 100.0% blank strings (not null)
- `user_input`: 100.0% blank strings (not null)
- `short_description`: 0.0% blank strings (not null)
- `description`: 5.3% blank strings (not null)
- `close_notes`: 27.5% blank strings (not null)
- `cause`: 96.1% blank strings (not null)
- `work_notes`: 9.5% blank strings (not null)
- `comments`: 14.4% blank strings (not null)
- `u_business_impact_statement`: 99.9% blank strings (not null)
- `u_callback_info`: 92.9% blank strings (not null)
- `u_conference_info`: 100.0% blank strings (not null)
- `u_mim_notes`: 100.0% blank strings (not null)
- `u_possible_root_cause`: constant column (one distinct value, 0.0% null)
- ... 13 more (see stats json)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan
