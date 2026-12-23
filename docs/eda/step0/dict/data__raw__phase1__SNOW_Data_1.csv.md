# data__raw__phase1__SNOW_Data_1.csv

- **Source id:** `data__raw__phase1__SNOW_Data_1.csv`  | **zone:** raw_phase1  | **format:** csv (.csv)
- **Files:** 1 (total 9.3 MB on disk); first/last modified 2026-08-03 / 2026-08-03
- **Location:** `data/raw/phase1` (stem `SNOW Data (1)`)
- **Rows:** 814  | **Columns:** 347
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 16.4 s)

## What one row is

one row per `number` (distinct = rows = 814, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 814 | 814 | 0 | yes |
| sys_id | 814 | 814 | 0 | yes |
| task_effective_number | 814 | 814 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2024-04-15 22:05:09 | 2026-05-09 14:51:04 | 814 | 0 | 108 | 40 | 1 / 3 / 466 | 2024-W17, 2024-W18, 2024-W19, 2024-W20, 2024-W21, 2024-W22, 2024-W23, 2024-W24, 2024-W25, 2024-W26, 2024-W27, 2024-W28, 2024-W29, 2024-W30, 2024-W31, 2024-W32, 2024-W33, 2024-W34, 2024-W35, 2024-W36, 2024-W37, 2024-W38, 2024-W39, 2024-W40, 2024-W41, 2024-W42, 2024-W44, 2024-W45, 2024-W46, 2024-W47, 2024-W48, 2024-W49, 2024-W50, 2024-W51, 2024-W52, 2025-W01, 2025-W02, 2025-W03, 2025-W04, 2025-W05 ... (+28 more; full list in weeks.csv) |
| `sys_created_on` | date | 2024-04-15 22:05:09 | 2026-05-09 14:54:59 | 814 | 0 | 108 | 40 | 1 / 3 / 466 | 2024-W17, 2024-W18, 2024-W19, 2024-W20, 2024-W21, 2024-W22, 2024-W23, 2024-W24, 2024-W25, 2024-W26, 2024-W27, 2024-W28, 2024-W29, 2024-W30, 2024-W31, 2024-W32, 2024-W33, 2024-W34, 2024-W35, 2024-W36, 2024-W37, 2024-W38, 2024-W39, 2024-W40, 2024-W41, 2024-W42, 2024-W44, 2024-W45, 2024-W46, 2024-W47, 2024-W48, 2024-W49, 2024-W50, 2024-W51, 2024-W52, 2025-W01, 2025-W02, 2025-W03, 2025-W04, 2025-W05 ... (+28 more; full list in weeks.csv) |
| `activity_due` | date | 2026-01-27 01:00:34 | 2026-05-12 17:38:49 | 814 | 0 | 16 | 8 | 1 / 1 / 804 | 2026-W06, 2026-W07, 2026-W08, 2026-W12, 2026-W15, 2026-W16, 2026-W18, 2026-W19 |
| `sys_updated_on` | date | 2026-01-20 01:03:32 | 2026-06-03 10:34:09 | 814 | 0 | 20 | 19 | 1 / 5 / 461 | 2026-W20 |
| `u_user_updated` | date | 2026-01-19 05:16:14 | 2026-06-03 10:34:09 | 811 | 0 | 20 | 17 | 1 / 7 / 457 | 2026-W19, 2026-W20, 2026-W22 |
| `business_duration` | date | 1970-01-01 00:00:00 | 1970-05-10 20:35:20 | 807 | 0 | 19 | 13 | 1 / 20 / 543 | 1970-W12, 1970-W13, 1970-W15, 1970-W16, 1970-W17, 1970-W18 |
| `calendar_duration` | date | 1970-01-01 00:00:14 | 1971-06-30 19:36:57 | 807 | 0 | 79 | 40 | 1 / 6 / 410 | 1970-W23, 1970-W39, 1970-W40, 1970-W41, 1970-W42, 1970-W43, 1970-W44, 1970-W46, 1970-W47, 1970-W48, 1970-W49, 1970-W50, 1970-W51, 1970-W52, 1970-W53, 1971-W01, 1971-W03, 1971-W04, 1971-W05, 1971-W06, 1971-W07, 1971-W08, 1971-W09, 1971-W10, 1971-W11, 1971-W12, 1971-W13, 1971-W14, 1971-W15, 1971-W16, 1971-W17, 1971-W18, 1971-W19, 1971-W20, 1971-W21, 1971-W22, 1971-W23, 1971-W24, 1971-W25 |
| `closed_at` | date | 2026-01-20 01:03:32 | 2026-05-27 02:22:46 | 807 | 0 | 19 | 18 | 1 / 6 / 460 | 2026-W20 |
| `resolved_at` | date | 2026-01-20 01:00:41 | 2026-05-13 01:56:39 | 787 | 0 | 17 | 16 | 1 / 7 / 474 | 2026-W19 |
| `u_issue_start` | date | 2025-10-08 20:41:02 | 2026-02-24 22:17:18 | 73 | 0 | 21 | 7 | 1 / 1 / 56 | 2025-W43, 2025-W44, 2025-W45, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2026-W01, 2026-W05, 2026-W06, 2026-W07, 2026-W08 |
| `u_service_restored_time` | date | 1970-01-01 00:21:15 | 1970-04-14 05:27:48 | 70 | 0 | 16 | 8 | 1 / 2 / 51 | 1970-W05, 1970-W07, 1970-W08, 1970-W09, 1970-W10, 1970-W11, 1970-W12, 1970-W14 |
| `reopened_time` | date | 2025-12-26 13:18:33 | 2026-03-06 14:39:04 | 47 | 0 | 11 | 9 | 1 / 2 / 27 | 2026-W01, 2026-W09 |
| `u_function_last_worked` | date | 2026-01-19 22:00:45 | 2026-01-23 20:00:00 | 10 | 0 | 1 | 1 | 10 / 10 / 10 | none |
| `u_time_to_alert` | date | 1970-01-01 00:00:01 | 1970-01-01 00:40:00 | 9 | 0 | 1 | 1 | 9 / 9 / 9 | none |
| `u_mitigation_time` | date | 2026-01-19 23:32:00 | 2026-01-20 01:08:00 | 2 | 0 | 1 | 1 | 2 / 2 / 2 | none |
| `u_time_resolution_team_assembled` | date | 2026-01-19 23:21:00 | 2026-01-20 00:47:00 | 2 | 0 | 1 | 1 | 2 / 2 / 2 | none |
| `u_time_to_engage` | date | 1970-01-01 00:47:00 | 1970-01-01 01:04:15 | 2 | 0 | 1 | 1 | 2 / 2 / 2 | none |
| `work_start` | date | 2026-01-20 15:00:00 | 2026-01-20 15:00:00 | 2 | 0 | 1 | 1 | 2 / 2 / 2 | none |
| `promoted_on` | date | 2026-01-20 13:51:39 | 2026-01-20 13:51:39 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |
| `proposed_on` | date | 2026-01-20 13:51:39 | 2026-01-20 13:51:39 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |
| `u_major_incident_completion_time` | date | 1970-01-01 00:08:15 | 1970-01-01 00:08:15 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |
| `u_time_to_confirm` | date | 1970-01-01 00:00:00 | 1970-01-01 00:00:00 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |
| `u_time_to_escalate` | date | 1970-01-01 15:34:54 | 1970-01-01 15:34:54 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |

Rows per ISO week for every date column: `dict/data__raw__phase1__SNOW_Data_1.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `actions_taken` | VARCHAR | 0.00% | 3 |  | [] (812) ; ["{\"2026-03-02 14:49:59\":\"April Da... (1) ; ["{\"2026-03-30 13:45:01\":\"Austin D... (1) |
| `actions_taken_dv` | VARCHAR | 99.75% | 3 |  | <text: length min 73 / median 77 / max 81> |
| `active` | BOOLEAN | 0.00% | 2 |  | true=7 ; false=807 |
| `active_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `activity_due` | TIMESTAMP | 0.00% | 580 | 2026-01-27 01:00:34 .. 2026-05-12 17:38:49 | 2026-01-27 01:15:23 ; 2026-01-27 01:02:49 ; 2026-01-27 01:13:13 ; 2026-01-27 01:04:39 ; 2026-01-27 01:17:46 |
| `activity_due_dv` | VARCHAR | 100.00% | 0 |  |  |
| `additional_assignee_list` | VARCHAR | 96.19% | 29 |  | <id: 29 distinct> |
| `additional_assignee_list_dv` | VARCHAR | 96.19% | 29 |  | <id: 29 distinct> |
| `approval` | VARCHAR | 0.00% | 1 |  | not requested (814) |
| `approval_dv` | VARCHAR | 0.00% | 2 |  | Not Yet Requested (792) ; No solicitada todavía (22) |
| `approval_history` | VARCHAR | 100.00% | 0 |  |  |
| `approval_history_dv` | VARCHAR | 100.00% | 0 |  |  |
| `approval_set` | VARCHAR | 100.00% | 0 |  |  |
| `approval_set_dv` | VARCHAR | 100.00% | 0 |  |  |
| `assigned_to` | VARCHAR | 50.37% | 236 |  | <id: 236 distinct> |
| `assigned_to_dv` | VARCHAR | 50.37% | 236 |  | <id: 236 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 159 |  | <id: 159 distinct> |
| `assignment_group_dv` | VARCHAR | 0.00% | 159 |  | <id: 159 distinct> |
| `business_duration` | TIMESTAMP | 0.86% | 502 | 1970-01-01 00:00:00 .. 1970-05-10 20:35:20 | 1970-01-02 00:32:26 ; 1970-01-02 11:19:31 ; 1970-01-01 03:16:31 ; 1970-01-04 03:43:13 ; 1970-01-01 05:43:17 |
| `business_duration_dv` | VARCHAR | 0.86% | 440 |  | <string, 440 distinct; length 5/16/28> |
| `business_impact` | VARCHAR | 100.00% | 0 |  |  |
| `business_impact_dv` | VARCHAR | 100.00% | 0 |  |  |
| `business_service` | VARCHAR | 100.00% | 0 |  |  |
| `business_service_dv` | VARCHAR | 100.00% | 0 |  |  |
| `business_stc` | BIGINT | 0.86% | 502 | 0 .. 1.122e+07 | 88346 ; 127171 ; 11791 ; 272593 ; 20597 |
| `business_stc_dv` | VARCHAR | 11.79% | 485 |  | <string, 485 distinct; length 5/7/10> |
| `calendar_duration` | TIMESTAMP | 0.86% | 803 | 1970-01-01 00:00:14 .. 1971-06-30 19:36:57 | 1970-01-04 00:32:26 ; 1970-01-05 22:03:01 ; 1970-01-01 03:31:09 ; 1970-01-12 03:43:13 ; 1970-01-01 20:55:14 |
| `calendar_duration_dv` | VARCHAR | 0.86% | 736 |  | <string, 736 distinct; length 6/25/28> |
| `calendar_stc` | BIGINT | 0.86% | 803 | 14 .. 4.716e+07 | 261146 ; 424981 ; 12669 ; 963793 ; 75314 |
| `calendar_stc_dv` | VARCHAR | 1.97% | 794 |  | <string, 794 distinct; length 5/7/10> |
| `caller_id` | VARCHAR | 0.00% | 607 |  | <id: 607 distinct> |
| `caller_id_dv` | VARCHAR | 0.00% | 607 |  | <id: 607 distinct> |
| `category` | VARCHAR | 0.00% | 14 |  | application (428) ; hardware (284) ; monitoring (43) ; network (20) ; access (11) |
| `category_dv` | VARCHAR | 0.00% | 17 |  | Application (420) ; Hardware (284) ; Monitoring (43) ; Network (20) ; Access (8) |
| `cause` | VARCHAR | 95.33% | 32 |  | <text: length min 2 / median 21 / max 1181> |
| `cause_dv` | VARCHAR | 100.00% | 0 |  |  |
| `caused_by` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `caused_by_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `child_incidents` | BIGINT | 0.00% | 3 | 0 .. 100 | 0 ; 1 ; 100 |
| `child_incidents_dv` | VARCHAR | 100.00% | 0 |  |  |
| `close_code` | VARCHAR | 5.90% | 7 |  | Integration (369) ; Solved (305) ; Solved Remotely (Permanently) (43) ; Solved Remotely (27) ; Closed/Resolved by Caller (14) |
| `close_code_dv` | VARCHAR | 98.89% | 2 |  | Solucionado (8) ; No solucionado (1) |
| `close_notes` | VARCHAR | 6.76% | 537 |  | <text: length min 3 / median 180 / max 2312> |
| `close_notes_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `closed_at` | TIMESTAMP | 0.86% | 804 | 2026-01-20 01:03:32 .. 2026-05-27 02:22:46 | 2026-01-29 22:35:47 ; 2026-01-31 20:31:51 ; 2026-01-27 01:38:18 ; 2026-02-07 00:32:49 ; 2026-01-27 16:50:08 |
| `closed_at_dv` | VARCHAR | 100.00% | 0 |  |  |
| `closed_by` | VARCHAR | 14.13% | 227 |  | <id: 227 distinct> |
| `closed_by_dv` | VARCHAR | 14.13% | 227 |  | <id: 227 distinct> |
| `cmdb_ci` | VARCHAR | 74.82% | 169 |  | <id: 169 distinct> |
| `cmdb_ci_dv` | VARCHAR | 74.82% | 169 |  | <id: 169 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `cmdb_ci_business_app_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `comments` | VARCHAR | 0.25% | 812 |  | <text: length min 91 / median 1451 / max 70082> |
| `comments_dv` | VARCHAR | 0.25% | 811 |  | <text: length min 81 / median 121 / max 1063> |
| `comments_and_work_notes` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `comments_and_work_notes_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `company` | VARCHAR | 37.84% | 18 |  | <id: 18 distinct> |
| `company_dv` | VARCHAR | 84.64% | 15 |  | <id: 15 distinct> |
| `contact_type` | VARCHAR | 0.00% | 7 |  | <id: 7 distinct> |
| `contact_type_dv` | VARCHAR | 4.67% | 9 |  | <id: 9 distinct> |
| `correlation_display` | VARCHAR | 99.63% | 3 |  | <id: 3 distinct> |
| `correlation_display_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `correlation_id` | VARCHAR | 33.91% | 538 |  | <string, 538 distinct; length 6/25/36> |
| `correlation_id_dv` | VARCHAR | 100.00% | 0 |  |  |
| `delivery_plan` | VARCHAR | 100.00% | 0 |  |  |
| `delivery_plan_dv` | VARCHAR | 100.00% | 0 |  |  |
| `delivery_task` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `delivery_task_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `description` | VARCHAR | 0.61% | 807 |  | <text: length min 3 / median 403 / max 19881> |
| `description_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `due_date` | VARCHAR | 100.00% | 0 |  |  |
| `due_date_dv` | VARCHAR | 100.00% | 0 |  |  |
| `escalation` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `escalation_dv` | VARCHAR | 0.00% | 1 |  | Normal (814) |
| `expected_start` | VARCHAR | 100.00% | 0 |  |  |
| `expected_start_dv` | VARCHAR | 100.00% | 0 |  |  |
| `follow_up` | VARCHAR | 100.00% | 0 |  |  |
| `follow_up_dv` | VARCHAR | 100.00% | 0 |  |  |
| `group_list` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `group_list_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `hold_reason` | BIGINT | 99.75% | 1 | 6 .. 6 | 6 |
| `hold_reason_dv` | VARCHAR | 99.75% | 1 |  | Awaiting Problem (2) |
| `impact` | BIGINT | 0.00% | 4 | 1 .. 4 | 4 ; 2 ; 3 ; 1 |
| `impact_dv` | VARCHAR | 0.00% | 7 |  | 4 - Minor (321) ; 3 - Moderate (255) ; 2 - Significant (212) ; 4  - Menor (9) ; 3 - Moderado (8) |
| `incident_state` | BIGINT | 0.00% | 4 | 7 .. 15 | <id: 4 distinct> |
| `incident_state_dv` | VARCHAR | 0.00% | 6 |  | <id: 6 distinct> |
| `knowledge` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `knowledge_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `lessons_learned` | VARCHAR | 100.00% | 0 |  |  |
| `lessons_learned_dv` | VARCHAR | 100.00% | 0 |  |  |
| `location` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `location_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `made_sla` | BOOLEAN | 0.00% | 1 |  | true=814 ; false=0 |
| `made_sla_dv` | VARCHAR | 97.30% | 1 |  | verdadero (22) |
| `major_incident_state` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `major_incident_state_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `notify` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `notify_dv` | VARCHAR | 0.00% | 2 |  | Do Not Notify (792) ; No notificar (22) |
| `number` | VARCHAR | 0.00% | 814 |  | <id: 814 distinct> |
| `number_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `opened_at` | TIMESTAMP | 0.00% | 795 | 2024-04-15 22:05:09 .. 2026-05-09 14:51:04 | 2026-01-19 21:13:25 ; 2026-01-19 21:40:29 ; 2026-01-19 21:43:29 ; 2026-01-19 20:18:01 ; 2026-01-19 19:16:43 |
| `opened_at_dv` | VARCHAR | 100.00% | 0 |  |  |
| `opened_by` | VARCHAR | 0.00% | 237 |  | <id: 237 distinct> |
| `opened_by_dv` | VARCHAR | 7.86% | 236 |  | <id: 236 distinct> |
| `order` | BIGINT | 96.31% | 2 | 100 .. 200 | 100 ; 200 |
| `order_dv` | VARCHAR | 100.00% | 0 |  |  |
| `overview` | VARCHAR | 100.00% | 0 |  |  |
| `overview_dv` | VARCHAR | 100.00% | 0 |  |  |
| `parent` | VARCHAR | 90.91% | 21 |  | <id: 21 distinct> |
| `parent_dv` | VARCHAR | 91.03% | 20 |  | <id: 20 distinct> |
| `parent_incident` | VARCHAR | 99.26% | 4 |  | <id: 4 distinct> |
| `parent_incident_dv` | VARCHAR | 99.26% | 4 |  | <id: 4 distinct> |
| `priority` | BIGINT | 0.00% | 4 | 2 .. 5 | 5 ; 3 ; 4 ; 2 |
| `priority_dv` | VARCHAR | 0.00% | 8 |  | 5 - Very Low (284) ; 4 - Low (245) ; 3 - Medium (223) ; 2 - High (40) ; 4  - Bajo (12) |
| `problem_id` | VARCHAR | 90.05% | 25 |  | <id: 25 distinct> |
| `problem_id_dv` | VARCHAR | 90.17% | 24 |  | <id: 24 distinct> |
| `promoted_by` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `promoted_by_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `promoted_on` | TIMESTAMP | 99.88% | 1 | 2026-01-20 13:51:39 .. 2026-01-20 13:51:39 | 2026-01-20 13:51:39 |
| `promoted_on_dv` | VARCHAR | 100.00% | 0 |  |  |
| `proposed_by` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `proposed_by_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `proposed_on` | TIMESTAMP | 99.88% | 1 | 2026-01-20 13:51:39 .. 2026-01-20 13:51:39 | 2026-01-20 13:51:39 |
| `proposed_on_dv` | VARCHAR | 100.00% | 0 |  |  |
| `reassignment_count` | BIGINT | 0.00% | 16 | 0 .. 29 | 0 ; 3 ; 1 ; 2 ; 4 |
| `reassignment_count_dv` | VARCHAR | 100.00% | 0 |  |  |
| `rejection_goto` | VARCHAR | 100.00% | 0 |  |  |
| `rejection_goto_dv` | VARCHAR | 100.00% | 0 |  |  |
| `reopen_count` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 2 ; 1 ; 3 |
| `reopen_count_dv` | VARCHAR | 100.00% | 0 |  |  |
| `reopened_by` | VARCHAR | 94.23% | 39 |  | <id: 39 distinct> |
| `reopened_by_dv` | VARCHAR | 94.23% | 39 |  | <id: 39 distinct> |
| `reopened_time` | TIMESTAMP | 94.23% | 47 | 2025-12-26 13:18:33 .. 2026-03-06 14:39:04 | 2026-01-30 20:59:25 ; 2026-01-20 01:15:47 ; 2026-01-20 13:58:32 ; 2026-01-20 01:16:17 ; 2026-01-20 00:55:24 |
| `reopened_time_dv` | VARCHAR | 100.00% | 0 |  |  |
| `resolved_at` | TIMESTAMP | 3.32% | 722 | 2026-01-20 01:00:41 .. 2026-05-13 01:56:39 | 2026-01-22 21:45:51 ; 2026-01-24 19:43:30 ; 2026-01-20 01:14:38 ; 2026-01-31 00:01:14 ; 2026-01-20 16:11:57 |
| `resolved_at_dv` | VARCHAR | 100.00% | 0 |  |  |
| `resolved_by` | VARCHAR | 18.30% | 204 |  | <id: 204 distinct> |
| `resolved_by_dv` | VARCHAR | 18.30% | 204 |  | <id: 204 distinct> |
| `rfc` | VARCHAR | 99.75% | 2 |  | <id: 2 distinct> |
| `rfc_dv` | VARCHAR | 99.75% | 2 |  | <id: 2 distinct> |
| `route_reason` | VARCHAR | 100.00% | 0 |  |  |
| `route_reason_dv` | VARCHAR | 100.00% | 0 |  |  |
| `service_offering` | VARCHAR | 100.00% | 0 |  |  |
| `service_offering_dv` | VARCHAR | 100.00% | 0 |  |  |
| `severity` | BIGINT | 0.00% | 1 | 3 .. 3 | 3 |
| `severity_dv` | VARCHAR | 0.00% | 2 |  | 3 - Low (792) ; 3 - Baja (22) |
| `short_description` | VARCHAR | 0.00% | 594 |  | <text: length min 5 / median 74 / max 160> |
| `short_description_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `skills` | VARCHAR | 100.00% | 0 |  |  |
| `skills_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sla_due` | VARCHAR | 100.00% | 0 |  |  |
| `sla_due_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sn_esign_document` | VARCHAR | 100.00% | 0 |  |  |
| `sn_esign_document_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sn_esign_esignature_configuration` | VARCHAR | 100.00% | 0 |  |  |
| `sn_esign_esignature_configuration_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sn_hr_le_activity` | VARCHAR | 100.00% | 0 |  |  |
| `sn_hr_le_activity_dv` | VARCHAR | 100.00% | 0 |  |  |
| `state` | BIGINT | 0.00% | 4 | 7 .. 15 | 7 ; 15 ; 8 ; 11 |
| `state_dv` | VARCHAR | 0.00% | 6 |  | Closed (773) ; Cerrado (14) ; Canceled (12) ; Cancelado (8) ; Assigned (5) |
| `subcategory` | VARCHAR | 65.11% | 50 |  | application-data ; network-configuration ; hardware-maintenance ; application-access ; application-error_failure |
| `subcategory_dv` | VARCHAR | 65.36% | 34 |  | Data ; Configuration ; Maintenance ; Access ; Error/Failure |
| `sys_class_name` | VARCHAR | 0.00% | 1 |  | incident (814) |
| `sys_class_name_dv` | VARCHAR | 0.00% | 2 |  | Incident (792) ; Incidente (22) |
| `sys_created_by` | VARCHAR | 0.00% | 237 |  | <id: 237 distinct> |
| `sys_created_by_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `sys_created_on` | TIMESTAMP | 0.00% | 795 | 2024-04-15 22:05:09 .. 2026-05-09 14:54:59 | 2026-01-19 21:21:57 ; 2026-01-19 21:40:42 ; 2026-01-19 21:43:29 ; 2026-01-19 20:18:01 ; 2026-01-19 19:16:43 |
| `sys_created_on_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sys_domain` | VARCHAR | 0.00% | 1 |  | global (814) |
| `sys_domain_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sys_domain_path` | VARCHAR | 0.00% | 1 |  | / (814) |
| `sys_domain_path_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sys_id` | VARCHAR | 0.00% | 814 |  | <id: 814 distinct> |
| `sys_mod_count` | BIGINT | 0.00% | 118 | 1 .. 3665 | 5 ; 87 ; 20 ; 135 ; 17 |
| `sys_mod_count_dv` | VARCHAR | 99.51% | 4 |  | 1,711 (1) ; 2,296 (1) ; 2,973 (1) ; 3,665 (1) |
| `sys_tags` | VARCHAR | 100.00% | 0 |  |  |
| `sys_tags_dv` | VARCHAR | 100.00% | 0 |  |  |
| `sys_updated_by` | VARCHAR | 0.00% | 78 |  | <id: 78 distinct> |
| `sys_updated_by_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `sys_updated_on` | TIMESTAMP | 0.00% | 811 | 2026-01-20 01:03:32 .. 2026-06-03 10:34:09 | 2026-01-29 22:35:47 ; 2026-01-31 20:31:51 ; 2026-01-27 01:38:18 ; 2026-02-07 00:32:49 ; 2026-01-27 16:50:08 |
| `sys_updated_on_dv` | VARCHAR | 100.00% | 0 |  |  |
| `task_effective_number` | VARCHAR | 0.00% | 814 |  | <id: 814 distinct> |
| `task_effective_number_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `time_worked` | VARCHAR | 100.00% | 0 |  |  |
| `time_worked_dv` | VARCHAR | 100.00% | 0 |  |  |
| `timeline` | VARCHAR | 100.00% | 0 |  |  |
| `timeline_dv` | VARCHAR | 100.00% | 0 |  |  |
| `trigger_rule` | VARCHAR | 100.00% | 0 |  |  |
| `trigger_rule_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_affected_application` | VARCHAR | 57.74% | 84 |  | <string, 84 distinct; length 32/32/32> |
| `u_affected_application_dv` | VARCHAR | 57.74% | 84 |  | <string, 84 distinct; length 4/29/79> |
| `u_application_category` | VARCHAR | 100.00% | 0 |  |  |
| `u_application_category_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_business_impact_statement` | VARCHAR | 99.88% | 2 |  | <text: length min 78 / median 78 / max 78> |
| `u_business_impact_statement_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_business_sign_off_poc_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_call` | VARCHAR | 100.00% | 0 |  |  |
| `u_call_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_callback_info` | VARCHAR | 93.00% | 55 |  | <text: length min 3 / median 12 / max 24> |
| `u_callback_info_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_ci_class_name` | VARCHAR | 0.00% | 45 |  | <id: 45 distinct> |
| `u_ci_class_name_dv` | VARCHAR | 0.25% | 44 |  | <id: 44 distinct> |
| `u_closure_code` | VARCHAR | 100.00% | 0 |  |  |
| `u_closure_code_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_conference_info` | VARCHAR | 99.88% | 2 |  | <text: length min 68 / median 68 / max 68> |
| `u_conference_info_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_confidential` | BOOLEAN | 0.00% | 2 |  | true=1 ; false=813 |
| `u_confidential_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `u_corporate_impacting_incident` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_corporate_impacting_incident_dv` | VARCHAR | 97.30% | 1 |  | <id: 1 distinct> |
| `u_create_kb_article` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_create_kb_article_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_customer` | VARCHAR | 0.00% | 615 |  | <string, 615 distinct; length 32/32/32> |
| `u_customer_dv` | VARCHAR | 0.00% | 615 |  | <string, 615 distinct; length 13/31/60> |
| `u_department` | VARCHAR | 5.90% | 591 |  | <string, 591 distinct; length 32/32/32> |
| `u_department_dv` | VARCHAR | 5.90% | 591 |  | <string, 591 distinct; length 4/7/9> |
| `u_estimated_task_time` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_estimated_task_time_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_ext_supplier` | VARCHAR | 99.02% | 5 |  | <id: 5 distinct> |
| `u_ext_supplier_dv` | VARCHAR | 99.02% | 5 |  | <id: 5 distinct> |
| `u_ext_supplier_rltd` | BOOLEAN | 0.00% | 2 |  | true=8 ; false=806 |
| `u_ext_supplier_rltd_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `u_function_impact_type` | VARCHAR | 99.88% | 1 |  | intermittent (1) |
| `u_function_impact_type_dv` | VARCHAR | 99.88% | 1 |  | Intermittent (1) |
| `u_function_last_worked` | TIMESTAMP | 98.77% | 10 | 2026-01-19 22:00:45 .. 2026-01-23 20:00:00 | 2026-01-19 22:00:45 ; 2026-01-20 00:40:00 ; 2026-01-23 20:00:00 ; 2026-01-20 01:12:26 ; 2026-01-20 01:02:29 |
| `u_function_last_worked_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_how_detected` | VARCHAR | 100.00% | 0 |  |  |
| `u_how_detected_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_issue_start` | TIMESTAMP | 91.03% | 37 | 2025-10-08 20:41:02 .. 2026-02-24 22:17:18 | 2026-01-20 06:00:00 ; 2026-01-19 22:16:45 ; 2026-01-19 15:21:22 ; 2026-01-16 06:00:00 ; 2026-01-11 20:23:49 |
| `u_issue_start_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_knowledge_id` | VARCHAR | 11.79% | 305 |  | <string, 305 distinct; length 32/32/32> |
| `u_knowledge_id_dv` | VARCHAR | 12.41% | 303 |  | <string, 303 distinct; length 14/14/16> |
| `u_last_inbound` | VARCHAR | 100.00% | 0 |  |  |
| `u_last_inbound_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_major_incident` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_major_incident_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_major_incident_completion_time` | TIMESTAMP | 99.88% | 1 | 1970-01-01 00:08:15 .. 1970-01-01 00:08:15 | 1970-01-01 00:08:15 |
| `u_major_incident_completion_time_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `u_manual_reassignment_count` | BIGINT | 0.00% | 13 | 0 .. 23 | 0 ; 2 ; 1 ; 4 ; 6 |
| `u_manual_reassignment_count_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_mi_candidate_dtm` | VARCHAR | 100.00% | 0 |  |  |
| `u_mi_candidate_dtm_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_mi_candidate_flag` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_mi_candidate_flag_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `u_mi_manager` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `u_mi_manager_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `u_mi_manager_group_dv` | VARCHAR | 99.88% | 1 |  | <id: 1 distinct> |
| `u_mim_notes` | VARCHAR | 0.00% | 1 |  | <text: length min 2 / median 2 / max 2> |
| `u_mim_notes_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_on_behalf_of` | VARCHAR | 81.94% | 134 |  | <id: 134 distinct> |
| `u_on_behalf_of_dv` | VARCHAR | 81.94% | 134 |  | <id: 134 distinct> |
| `u_opened_from` | VARCHAR | 91.77% | 67 |  | <string, 67 distinct; length 32/32/32> |
| `u_opened_from_dv` | VARCHAR | 91.77% | 67 |  | <string, 67 distinct; length 13/13/13> |
| `u_pending_reason` | VARCHAR | 100.00% | 0 |  |  |
| `u_pending_reason_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_possible_root_cause` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_possible_root_cause_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_reconvene_approved` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_reconvene_approved_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `u_reconvene_requested` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_reconvene_requested_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `u_reconvene_start` | VARCHAR | 100.00% | 0 |  |  |
| `u_reconvene_start_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_record_producer` | VARCHAR | 90.05% | 23 |  | <id: 23 distinct> |
| `u_record_producer_dv` | VARCHAR | 90.05% | 23 |  | <id: 23 distinct> |
| `u_related_incidents` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `u_related_incidents_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_request` | VARCHAR | 96.44% | 29 |  | <id: 29 distinct> |
| `u_request_dv` | VARCHAR | 96.44% | 29 |  | <id: 29 distinct> |
| `u_requested_item` | VARCHAR | 96.44% | 29 |  | <id: 29 distinct> |
| `u_requested_item_dv` | VARCHAR | 96.44% | 29 |  | <id: 29 distinct> |
| `u_resolution_type` | VARCHAR | 6.88% | 25 |  | <text: length min 6 / median 11 / max 25> |
| `u_resolution_type_dv` | VARCHAR | 97.42% | 8 |  | <text: length min 10 / median 14 / max 25> |
| `u_schedule` | VARCHAR | 100.00% | 0 |  |  |
| `u_schedule_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_serial_number` | VARCHAR | 79.36% | 126 |  | <id: 126 distinct> |
| `u_serial_number_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_service_level` | VARCHAR | 100.00% | 0 |  |  |
| `u_service_level_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_service_restored_action` | VARCHAR | 100.00% | 0 |  |  |
| `u_service_restored_action_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_service_restored_reason` | VARCHAR | 100.00% | 0 |  |  |
| `u_service_restored_reason_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_service_restored_time` | TIMESTAMP | 91.40% | 66 | 1970-01-01 00:21:15 .. 1970-04-14 05:27:48 | 1970-01-03 13:12:50 ; 1970-01-01 15:43:09 ; 1970-01-21 14:26:35 ; 1970-03-24 05:18:48 ; 1970-01-01 20:52:51 |
| `u_service_restored_time_dv` | VARCHAR | 91.40% | 48 |  | <string, 48 distinct; length 10/12/14> |
| `u_steps_to_replicate` | VARCHAR | 99.88% | 2 |  | <text: length min 78 / median 78 / max 78> |
| `u_steps_to_replicate_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_suppress_alert` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_suppress_alert_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `u_task_cost` | DOUBLE | 0.98% | 1 | 0 .. 0 | <id: 1 distinct> |
| `u_task_cost_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_time_resolution_team_assembled` | TIMESTAMP | 99.75% | 2 | 2026-01-19 23:21:00 .. 2026-01-20 00:47:00 | 2026-01-19 23:21:00 ; 2026-01-20 00:47:00 |
| `u_time_resolution_team_assembled_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_time_to_alert` | TIMESTAMP | 98.89% | 4 | 1970-01-01 00:00:01 .. 1970-01-01 00:40:00 | 1970-01-01 00:16:00 ; 1970-01-01 00:40:00 ; 1970-01-01 00:01:00 ; 1970-01-01 00:00:01 |
| `u_time_to_alert_dv` | VARCHAR | 98.89% | 4 |  | 1 Minute (5) ; 1 Second (2) ; 16 Minutes (1) ; 40 Minutes (1) |
| `u_time_to_confirm` | TIMESTAMP | 99.88% | 1 | 1970-01-01 00:00:00 .. 1970-01-01 00:00:00 | 1970-01-01 00:00:00 |
| `u_time_to_confirm_dv` | VARCHAR | 99.88% | 1 |  | 0 Seconds (1) |
| `u_time_to_engage` | TIMESTAMP | 99.75% | 2 | 1970-01-01 00:47:00 .. 1970-01-01 01:04:15 | 1970-01-01 01:04:15 ; 1970-01-01 00:47:00 |
| `u_time_to_engage_dv` | VARCHAR | 99.75% | 2 |  | 47 Minutes (1) ; 64 Minutes (1) |
| `u_time_to_escalate` | TIMESTAMP | 99.88% | 1 | 1970-01-01 15:34:54 .. 1970-01-01 15:34:54 | 1970-01-01 15:34:54 |
| `u_time_to_escalate_dv` | VARCHAR | 99.88% | 1 |  | 934 Minutes (1) |
| `u_timezone` | VARCHAR | 99.88% | 1 |  | US/Pacific (1) |
| `u_timezone_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_type` | VARCHAR | 100.00% | 0 |  |  |
| `u_type_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_user_updated` | TIMESTAMP | 0.37% | 809 | 2026-01-19 05:16:14 .. 2026-06-03 10:34:09 | <id: 809 distinct> |
| `u_user_updated_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `u_webhooks` | VARCHAR | 35.63% | 30 |  | <text: length min 80 / median 670 / max 2250> |
| `u_webhooks_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_workaround` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_workaround_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_workaround_provided_dtm` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_workaround_provided_dtm_dv` | VARCHAR | 100.00% | 0 |  | <text: length min  / median  / max > |
| `u_workaround_provided_ind` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `u_workaround_provided_ind_dv` | VARCHAR | 97.30% | 1 |  | <text: length min 5 / median 5 / max 5> |
| `universal_request` | VARCHAR | 100.00% | 0 |  |  |
| `universal_request_dv` | VARCHAR | 100.00% | 0 |  |  |
| `upon_approval` | VARCHAR | 0.00% | 1 |  | proceed (814) |
| `upon_approval_dv` | VARCHAR | 0.00% | 2 |  | Proceed to Next Task (792) ; Pasar a la tarea siguiente (22) |
| `upon_reject` | VARCHAR | 0.00% | 1 |  | cancel (814) |
| `upon_reject_dv` | VARCHAR | 0.00% | 2 |  | Cancel all future Tasks (792) ; Cancelar todas las tareas futuras (22) |
| `urgency` | BIGINT | 0.00% | 4 | 1 .. 4 | 3 ; 2 ; 4 ; 1 |
| `urgency_dv` | VARCHAR | 0.00% | 7 |  | 3 - Medium (364) ; 4 - Low (282) ; 2 - High (132) ; 1 - Critical (14) ; 3 - Medio (8) |
| `user_input` | VARCHAR | 99.88% | 2 |  | <text: length min 78 / median 78 / max 78> |
| `user_input_dv` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `variables` | VARCHAR | 100.00% | 0 |  |  |
| `variables_dv` | VARCHAR | 100.00% | 0 |  |  |
| `watch_list` | VARCHAR | 93.37% | 52 |  | <text: length min 32 / median 32 / max 230> |
| `watch_list_dv` | VARCHAR | 93.37% | 52 |  | <text: length min 18 / median 36 / max 243> |
| `wf_activity` | VARCHAR | 100.00% | 0 |  |  |
| `wf_activity_dv` | VARCHAR | 100.00% | 0 |  |  |
| `work_end` | VARCHAR | 100.00% | 0 |  |  |
| `work_end_dv` | VARCHAR | 100.00% | 0 |  |  |
| `work_notes` | VARCHAR | 2.83% | 792 |  | <text: length min 97 / median 1731 / max 226392> |
| `work_notes_dv` | VARCHAR | 2.83% | 731 |  | <text: length min 74 / median 321 / max 17575> |
| `work_notes_list` | VARCHAR | 98.89% | 6 |  | <text: length min 32 / median 32 / max 32> |
| `work_notes_list_dv` | VARCHAR | 98.89% | 6 |  | <text: length min 18 / median 35 / max 36> |
| `work_start` | TIMESTAMP | 99.75% | 1 | 2026-01-20 15:00:00 .. 2026-01-20 15:00:00 | 2026-01-20 15:00:00 |
| `work_start_dv` | VARCHAR | 100.00% | 0 |  |  |
| `x_att2_att_ebond_ebonded` | BOOLEAN | 0.00% | 1 |  | true=0 ; false=814 |
| `x_att2_att_ebond_ebonded_dv` | VARCHAR | 97.30% | 1 |  | falso (22) |
| `x_att2_att_ebond_service_category` | VARCHAR | 100.00% | 0 |  |  |
| `x_att2_att_ebond_service_category_dv` | VARCHAR | 100.00% | 0 |  |  |
| `u_mitigation_time` | TIMESTAMP | 99.75% | 2 | 2026-01-19 23:32:00 .. 2026-01-20 01:08:00 | 2026-01-19 23:32:00 ; 2026-01-20 01:08:00 |
| `u_mitigation_time_dv` | VARCHAR | 100.00% | 0 |  |  |

Full table: `dict/data__raw__phase1__SNOW_Data_1.csv.columns.csv`.

## Anything odd

- `active_dv`: constant column (one distinct value, 97.3% null)
- `activity_due_dv`: all values empty (null)
- `approval`: constant column (one distinct value, 0.0% null)
- `approval_history`: all values empty (null)
- `approval_history_dv`: all values empty (null)
- `approval_set`: all values empty (null)
- `approval_set_dv`: all values empty (null)
- `business_duration`: 807 values before 2000-01-01
- `business_impact`: all values empty (null)
- `business_impact_dv`: all values empty (null)
- `business_service`: all values empty (null)
- `business_service_dv`: all values empty (null)
- `calendar_duration`: 807 values before 2000-01-01
- `cause_dv`: all values empty (null)
- `caused_by`: constant column (one distinct value, 99.9% null)
- `caused_by_dv`: constant column (one distinct value, 99.9% null)
- `child_incidents_dv`: all values empty (null)
- `close_notes_dv`: all values empty (null)
- `closed_at_dv`: all values empty (null)
- `cmdb_ci_business_app`: all values empty (null)
- `cmdb_ci_business_app_dv`: all values empty (null)
- `comments_and_work_notes`: all values empty (null)
- `comments_and_work_notes_dv`: all values empty (null)
- `correlation_display_dv`: all values empty (null)
- `correlation_id_dv`: all values empty (null)
- `delivery_plan`: all values empty (null)
- `delivery_plan_dv`: all values empty (null)
- `delivery_task`: all values empty (null)
- `delivery_task_dv`: all values empty (null)
- `description_dv`: all values empty (null)
- `due_date`: all values empty (null)
- `due_date_dv`: all values empty (null)
- `escalation`: constant column (one distinct value, 0.0% null)
- `escalation_dv`: constant column (one distinct value, 0.0% null)
- `expected_start`: all values empty (null)
- `expected_start_dv`: all values empty (null)
- `follow_up`: all values empty (null)
- `follow_up_dv`: all values empty (null)
- `group_list`: all values empty (null)
- `group_list_dv`: all values empty (null)
- `hold_reason`: constant column (one distinct value, 99.8% null)
- `hold_reason_dv`: constant column (one distinct value, 99.8% null)
- `knowledge`: constant column (one distinct value, 0.0% null)
- `knowledge_dv`: constant column (one distinct value, 97.3% null)
- `lessons_learned`: all values empty (null)
- `lessons_learned_dv`: all values empty (null)
- `location`: constant column (one distinct value, 99.9% null)
- `location_dv`: constant column (one distinct value, 99.9% null)
- `made_sla`: constant column (one distinct value, 0.0% null)
- `made_sla_dv`: constant column (one distinct value, 97.3% null)
- `major_incident_state`: constant column (one distinct value, 99.9% null)
- `major_incident_state_dv`: constant column (one distinct value, 99.9% null)
- `notify`: constant column (one distinct value, 0.0% null)
- `number_dv`: all values empty (null)
- `opened_at_dv`: all values empty (null)
- `order_dv`: all values empty (null)
- `overview`: all values empty (null)
- `overview_dv`: all values empty (null)
- `promoted_by`: constant column (one distinct value, 99.9% null)
- `promoted_by_dv`: constant column (one distinct value, 99.9% null)
- `promoted_on`: constant column (one distinct value, 99.9% null)
- `promoted_on_dv`: all values empty (null)
- `proposed_by`: constant column (one distinct value, 99.9% null)
- `proposed_by_dv`: constant column (one distinct value, 99.9% null)
- `proposed_on`: constant column (one distinct value, 99.9% null)
- `proposed_on_dv`: all values empty (null)
- `reassignment_count_dv`: all values empty (null)
- `rejection_goto`: all values empty (null)
- `rejection_goto_dv`: all values empty (null)
- `reopen_count_dv`: all values empty (null)
- `reopened_time_dv`: all values empty (null)
- `resolved_at_dv`: all values empty (null)
- `route_reason`: all values empty (null)
- `route_reason_dv`: all values empty (null)
- `service_offering`: all values empty (null)
- `service_offering_dv`: all values empty (null)
- `severity`: constant column (one distinct value, 0.0% null)
- `short_description_dv`: all values empty (null)
- `skills`: all values empty (null)
- `skills_dv`: all values empty (null)
- ... 168 more (see stats json)
