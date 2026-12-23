# data__raw__snow__incidents.jsonl_gz

- **Source id:** `data__raw__snow__incidents.jsonl_gz`  | **zone:** raw_snow  | **format:** jsonl (.jsonl.gz)
- **Files:** 50 (total 2,668.1 MB on disk); first/last modified 2026-09-13 / 2026-10-25
- **Location:** `data/raw/snow/incidents`
- **Rows (full data):** 4,481,277  | **Columns:** 89
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 142.7 s)

## What one row is

no tested key is unique. Closest: number + opened_at (day) + u_confidential -> 4,481,277 rows, 3,954,924 distinct, 526,353 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| u_serial_number | 4,481,277 | 362,332 | 4,118,945 | no |
| u_serial_number + opened_at (day) | 4,481,277 | 727,162 | 3,754,115 | no |
| u_serial_number + sys_created_on (day) | 4,481,277 | 727,171 | 3,754,106 | no |
| cmdb_ci | 4,481,277 | 339,584 | 4,141,693 | no |
| cmdb_ci + opened_at (day) | 4,481,277 | 905,684 | 3,575,593 | no |
| cmdb_ci + sys_created_on (day) | 4,481,277 | 905,686 | 3,575,591 | no |
| number | 4,481,277 | 3,954,917 | 526,360 | no |
| number + opened_at (day) | 4,481,277 | 3,954,917 | 526,360 | no |
| number + sys_created_on (day) | 4,481,277 | 3,954,917 | 526,360 | no |
| sys_id | 4,481,277 | 3,954,917 | 526,360 | no |
| sys_id + opened_at (day) | 4,481,277 | 3,954,917 | 526,360 | no |
| sys_id + sys_created_on (day) | 4,481,277 | 3,954,917 | 526,360 | no |
| number + opened_at (day) + u_reconvene_approved | 4,481,277 | 3,954,917 | 526,360 | no |
| number + opened_at (day) + u_corporate_impacting_incident | 4,481,277 | 3,954,917 | 526,360 | no |
| number + opened_at (day) + u_confidential | 4,481,277 | 3,954,924 | 526,353 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **356,026** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on number + opened_at (day): 388,247 keys appear more than once, 526,360 surplus rows; 234,423 of those keys have identical copies (same values), 153,824 have differing values; 387,255 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-01-31 23:32:13 | 2026-10-24 22:23:00 | 4,481,277 | 0 | 39 | 39 | 11,030 / 104,567 / 314,846 | none |
| `sys_created_on` | date | 2026-02-01 00:00:15 | 2026-10-24 22:23:01 | 4,481,277 | 0 | 39 | 39 | 11,023 / 104,564 / 314,849 | none |
| `closed_at` | str | 2026-02-01 00:05:29 | 2026-10-24 22:21:22 | 4,481,277 | 0 | 39 | 39 | 3,434 / 98,125 / 194,518 | none |
| `promoted_on` | str | 2026-02-02 16:25:26 | 2026-10-24 01:15:54 | 4,481,277 | 0 | 38 | 38 | 5 / 19 / 82 | none |
| `proposed_on` | str | 2026-02-01 13:42:00 | 2026-10-24 01:15:54 | 4,481,277 | 0 | 39 | 39 | 1 / 19 / 87 | none |
| `reopened_time` | str | 2026-02-01 07:43:46 | 2026-10-24 22:19:39 | 4,481,277 | 0 | 39 | 39 | 37 / 2,421 / 5,503 | none |
| `resolved_at` | str | 2026-02-01 00:05:27 | 2026-10-24 22:22:35 | 4,481,277 | 0 | 39 | 39 | 5,507 / 95,223 / 247,303 | none |
| `sys_updated_on` | date | 2026-02-01 00:05:29 | 2026-10-24 22:23:02 | 4,481,277 | 0 | 39 | 39 | 3,397 / 99,292 / 312,874 | none |
| `u_function_last_worked` | str | 2024-06-01 04:00:00 | 2026-10-25 04:00:00 | 4,481,277 | 0 | 126 | 49 | 1 / 709 / 1,858 | 2024-W23, 2024-W24, 2024-W25, 2024-W26, 2024-W27, 2024-W28, 2024-W29, 2024-W30, 2024-W31, 2024-W32, 2024-W33, 2024-W34, 2024-W35, 2024-W36, 2024-W37, 2024-W38, 2024-W39, 2024-W40, 2024-W41, 2024-W42, 2024-W43, 2024-W44, 2024-W45, 2024-W46, 2024-W47, 2024-W48, 2024-W49, 2024-W50, 2024-W51, 2024-W52, 2025-W01, 2025-W02, 2025-W03, 2025-W04, 2025-W05, 2025-W06, 2025-W07, 2025-W08, 2025-W09, 2025-W10 ... (+37 more; full list in weeks.csv) |
| `u_issue_start` | str | 2025-01-15 06:35:08 | 2026-10-25 03:19:59 | 4,481,277 | 0 | 93 | 81 | 1 / 82 / 76,370 | 2025-W04, 2025-W05, 2025-W06, 2025-W07, 2025-W08, 2025-W09, 2025-W10, 2025-W11, 2025-W12, 2025-W14, 2025-W16, 2025-W17 |
| `u_mitigation_time` | str | 2025-05-04 19:19:00 | 3036-08-05 04:30:00 | 4,481,277 | 0 | 52766 | 43 | 1 / 238 / 1,031 | 2025-W19, 2025-W20, 2025-W21, 2025-W22, 2025-W23, 2025-W24, 2025-W25, 2025-W26, 2025-W27, 2025-W28, 2025-W29, 2025-W31, 2025-W32, 2025-W33, 2025-W34, 2025-W35, 2025-W36, 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W41, 2025-W42, 2025-W43, 2025-W44, 2025-W45, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W04, 2026-W45, 2026-W46, 2026-W47 ... (+52683 more; full list in weeks.csv) |

Rows per ISO week for every date column: `dict/data__raw__snow__incidents.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| snow_history_2 | 1,836,403 | 18 | 2026-01-31 23:32:13 | 2026-05-31 23:59:17 | 180,065 |
| snow_history | 1,209,085 | 12 | 2026-05-31 22:07:17 | 2026-08-23 23:59:51 | 140,151 |
| snow_week_pull | 861,823 | 9 | 2026-08-26 00:00:10 | 2026-10-21 23:59:52 | 93,607 |
| snow_refresh_2026-10-24 | 252,850 | 3 | 2026-10-03 17:32:39 | 2026-10-21 23:59:52 | 33,790 |
| snow_refresh_2026-10-22 | 210,911 | 2 | 2026-09-27 23:39:11 | 2026-10-11 23:59:48 | 30,014 |
| snow_gap_days_2026-08-24 | 32,867 | 1 | 2026-08-23 23:06:27 | 2026-08-25 23:59:34 | 5,712 |
| snow_ext_2026-10-24 | 28,995 | 1 | 2026-10-21 23:41:37 | 2026-10-23 22:19:13 | 4,441 |
| snow_completeness_2026-08-26 | 16,728 | 1 | 2026-08-25 18:07:13 | 2026-08-26 23:59:55 | 3,007 |
| snow_repull_D3_2026-10-23 | 14,575 | 1 | 2026-10-22 23:57:35 | 2026-10-23 23:59:31 | 2,155 |
| snow_gap_days_2026-09-13 | 8,616 | 1 | 2026-09-12 19:39:47 | 2026-09-13 23:59:53 | 1,062 |
| D4_tickets_2026-10-24 | 8,424 | 1 | 2026-10-23 23:49:02 | 2026-10-24 22:23:00 | 957 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 3,954,917 |  | <id: 3,954,917 distinct> |
| `state` | VARCHAR | 0.00% | 7 |  | Closed (3,770,886) ; Resolved (260,456) ; Assigned (214,522) ; Canceled (156,842) ; Work in Progress (48,863) |
| `contact_type` | VARCHAR | 0.01% | 9 |  | <id: 9 distinct> |
| `impact` | VARCHAR | 0.00% | 5 |  | 3 - Moderate (1,715,555) ; 4 - Minor (1,464,216) ; 2 - Significant (1,105,214) ; 1 - Extensive (196,283) ;  (9) |
| `urgency` | VARCHAR | 0.00% | 6 |  | 3 - Medium (1,672,969) ; 4 - Low (1,415,744) ; 2 - High (1,162,553) ; 1 - Critical (229,499) ; (5) (503) |
| `priority` | VARCHAR | 0.00% | 6 |  | 5 - Very Low (1,472,331) ; 3 - Medium (1,271,340) ; 4 - Low (1,150,358) ; 2 - High (425,425) ; 1 - Critical (161,814) |
| `caller_id` | VARCHAR | 0.00% | 371,959 |  | <id: 371,959 distinct> |
| `u_on_behalf_of` | VARCHAR | 81.66% | 138,417 |  | <id: 138,417 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 4,783 |  | <id: 4,783 distinct> |
| `assigned_to` | VARCHAR | 40.25% | 13,178 |  | <id: 13,178 distinct> |
| `category` | VARCHAR | 0.24% | 34 |  | Hardware ; Network ; Monitoring ; Printing ; Application |
| `subcategory` | VARCHAR | 38.30% | 136 |  | Alert ; Print queue ; Procedure ; Works as designed ; Error/Failure |
| `cmdb_ci` | VARCHAR | 57.21% | 339,584 |  | <id: 339,584 distinct> |
| `u_ci_class_name` | VARCHAR | 0.03% | 344 |  | <id: 344 distinct> |
| `affected_application` | VARCHAR | 69.56% | 2,558 |  | <id: 2,558 distinct> |
| `sys_updated_by` | VARCHAR | 0.00% | 70,825 |  | <id: 70,825 distinct> |
| `sys_updated_on` | TIMESTAMP | 0.00% | 3,617,118 | 2026-02-01 00:05:29 .. 2026-10-24 22:23:02 | 2026-08-27 22:26:38 ; 2026-02-26 17:44:46 ; 2026-06-02 21:15:12 ; 2026-08-11 20:46:19 ; 2026-10-22 01:38:04 |
| `sys_created_by` | VARCHAR | 0.00% | 84,907 |  | <id: 84,907 distinct> |
| `sys_created_on` | TIMESTAMP | 0.00% | 3,301,403 | 2026-02-01 00:00:15 .. 2026-10-24 22:23:01 | 2026-08-18 21:04:15 ; 2026-02-18 17:35:13 ; 2026-06-02 20:45:19 ; 2026-08-04 19:38:08 ; 2026-10-11 19:22:24 |
| `opened_by` | VARCHAR | 24.85% | 83,335 |  | <id: 83,335 distinct> |
| `u_knowledge_id` | VARCHAR | 26.97% | 14,129 |  | <id: 14,129 distinct> |
| `u_major_incident` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_department_id` | VARCHAR | 16.32% | 14,158 |  | <id: 14,158 distinct> |
| `u_department_street` | VARCHAR | 16.97% | 13,327 |  | <id: 13,327 distinct> |
| `u_department_state` | VARCHAR | 16.97% | 213 |  |  ; FL ; VA ; IN ; NE |
| `u_department_zip` | VARCHAR | 16.97% | 9,672 |  | <id: 9,672 distinct> |
| `u_department_city` | VARCHAR | 16.97% | 4,712 |  | <id: 4,712 distinct> |
| `u_department_contact` | VARCHAR | 33.62% | 7,244 |  | <id: 7,244 distinct> |
| `u_department_phone` | VARCHAR | 16.97% | 9,430 |  | <id: 9,430 distinct> |
| `u_serial_number` | VARCHAR | 74.67% | 362,332 |  | <id: 362,332 distinct> |
| `rfc` | VARCHAR | 99.98% | 576 |  | <string, 576 distinct; length 0/0/10> |
| `caused_by` | VARCHAR | 99.89% | 1,021 |  | <string, 1,021 distinct; length 0/0/10> |
| `parent_incident` | VARCHAR | 97.83% | 11,242 |  | <id: 11,242 distinct> |
| `problem_id` | VARCHAR | 93.83% | 8,657 |  | <string, 8,657 distinct; length 0/0/10> |
| `record_url` | VARCHAR | 0.00% | 3,954,917 |  | <text: length min 121 / median 146 / max 146> |
| `correlation_id` | VARCHAR | 61.29% | 1,530,292 |  | <id: 1,530,292 distinct> |
| `u_issue_start` | VARCHAR | 75.92% | 241,469 |  | <id: 241,469 distinct> |
| `u_mitigation_time` | VARCHAR | 99.73% | 9,920 |  |  ; 2026-10-21 18:36:02 ; 2026-06-02 21:53:00 ; 2026-08-27 11:06:00 ; 2026-03-06 14:10:00 |
| `opened_at` | TIMESTAMP | 0.00% | 3,299,866 | 2026-01-31 23:32:13 .. 2026-10-24 22:23:00 | 2026-08-18 21:04:15 ; 2026-02-18 17:33:51 ; 2026-06-02 20:45:19 ; 2026-08-04 19:38:08 ; 2026-10-11 19:22:24 |
| `major_incident_state` | VARCHAR | 99.98% | 5 |  | <id: 5 distinct> |
| `business_impact` | VARCHAR | 99.84% | 2,583 |  | <text: length min 0 / median 0 / max 65859> |
| `business_service` | VARCHAR | 99.93% | 4 |  |  (4,478,121) ; All (3,112) ;  - Production (43) ; Change - CI Not Found (1) |
| `close_code` | VARCHAR | 6.46% | 17 |  | Solved (1,539,062) ; Integration (1,302,689) ; Solved Remotely (Permanently) (788,152) ; Solved Remotely (319,490) ; Closed/Resolved by Caller (137,852) |
| `closed_at` | VARCHAR | 12.34% | 3,307,212 |  | <id: 3,307,212 distinct> |
| `closed_by` | VARCHAR | 16.21% | 63,789 |  | <id: 63,789 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `company` | VARCHAR | 89.09% | 11,006 |  | <string, 11,006 distinct; length 0/0/51> |
| `hold_reason` | VARCHAR | 99.34% | 6 |  |  (4,451,575) ; Awaiting User Info (14,856) ; Awaiting Problem (11,876) ; Awaiting Vendor (2,914) ; Awaiting MI (32) |
| `promoted_by` | VARCHAR | 99.98% | 67 |  | <id: 67 distinct> |
| `promoted_on` | VARCHAR | 99.98% | 701 |  |  ; 2026-07-22 02:57:24 ; 2026-09-02 15:33:24 |
| `proposed_by` | VARCHAR | 99.99% | 113 |  | <id: 113 distinct> |
| `proposed_on` | VARCHAR | 99.98% | 745 |  |  ; 2026-07-22 02:57:24 ; 2026-09-02 15:33:24 ; 2026-08-26 19:14:53 |
| `reopened_by` | VARCHAR | 97.84% | 26,813 |  | <id: 26,813 distinct> |
| `reopened_time` | VARCHAR | 97.81% | 89,383 |  |  ; 2026-09-16 17:09:43 ; 2026-04-29 21:26:54 ; 2026-10-19 07:50:01 ; 2026-08-12 18:34:48 |
| `resolved_at` | VARCHAR | 10.12% | 3,033,532 |  | <id: 3,033,532 distinct> |
| `resolved_by` | VARCHAR | 30.16% | 35,010 |  | <id: 35,010 distinct> |
| `u_create_kb_article` | VARCHAR | 0.01% | 2 |  | No (4,480,144) ; Yes (630) |
| `u_ext_supplier` | VARCHAR | 98.92% | 280 |  | <string, 280 distinct; length 0/0/45> |
| `u_ext_supplier_rltd` | VARCHAR | 0.00% | 2 |  | false (4,433,135) ; true (48,142) |
| `u_function_last_worked` | VARCHAR | 99.29% | 27,127 |  |  ; 2026-02-23 04:45:27 ; 2026-07-08 04:43:36 ; 2026-10-21 04:46:14 ; 2026-06-02 21:49:00 |
| `u_mi_manager` | VARCHAR | 99.90% | 140 |  | <id: 140 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.90% | 29 |  | <id: 29 distinct> |
| `u_pending_reason` | VARCHAR | 100.00% | 1 |  | Awaiting User Info (5) |
| `u_record_producer` | VARCHAR | 88.65% | 293 |  | <string, 293 distinct; length 0/0/73> |
| `u_request` | VARCHAR | 99.29% | 28,566 |  | <string, 28,566 distinct; length 0/0/11> |
| `u_requested_item` | VARCHAR | 99.28% | 28,710 |  | <string, 28,710 distinct; length 0/0/12> |
| `watch_list` | VARCHAR | 96.25% | 71,519 |  | <text: length min 0 / median 0 / max 3349> |
| `u_reconvene_start` | VARCHAR | 100.00% | 18 |  |  (4,481,260) ; 2026-02-03 07:17:43 (1) ; 2026-02-06 12:37:29 (1) ; 2026-02-09 15:30:54 (1) ; 2026-02-23 17:00:00 (1) |
| `u_reconvene_approved` | VARCHAR | 0.00% | 2 |  | false (4,481,259) ; true (18) |
| `u_service_restored_time` | VARCHAR | 77.37% | 40,093 |  | <string, 40,093 distinct; length 0/0/14> |
| `u_time_to_engage` | VARCHAR | 99.78% | 974 |  | <string, 974 distinct; length 0/0/14> |
| `u_time_to_alert` | VARCHAR | 99.42% | 1,280 |  | <string, 1,280 distinct; length 0/0/15> |
| `u_time_to_confirm` | VARCHAR | 99.98% | 18 |  |  (4,480,450) ; 0 Seconds (802) ; 1 Second (7) ; 12 Minutes (2) ; 5 Minutes (2) |
| `u_time_to_mitigate` | VARCHAR | 99.98% | 401 |  | <string, 401 distinct; length 0/0/17> |
| `correlation_display` | VARCHAR | 98.98% | 39,742 |  | <string, 39,742 distinct; length 0/0/23> |
| `u_reconvene_requested` | VARCHAR | 0.00% | 2 |  | false (4,481,258) ; true (19) |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 2 |  | <id: 2 distinct> |
| `u_major_incident_completion_time` | VARCHAR | 99.98% | 337 |  | <id: 337 distinct> |
| `u_time_to_escalate` | VARCHAR | 99.98% | 252 |  | <string, 252 distinct; length 0/0/13> |
| `u_opened_from` | VARCHAR | 91.25% | 348,472 |  | <string, 348,472 distinct; length 0/0/13> |
| `u_corporate_impacting_incident` | VARCHAR | 0.00% | 2 |  | <id: 2 distinct> |
| `attached_knowledge` | JSON | 100.00% | 0 |  | <nested> |
| `u_confidential` | VARCHAR | 0.00% | 2 |  | false (4,479,997) ; true (1,280) |
| `additional_assignee_list` | VARCHAR | 98.35% | 7,089 |  | <text: length min 0 / median 0 / max 337> |
| `group_list` | VARCHAR | 100.00% | 4 |  | <id: 4 distinct> |
| `user_input` | VARCHAR | 99.99% | 213 |  | <text: length min 0 / median 0 / max 1206> |
| `u_function_impact_type` | VARCHAR | 99.98% | 3 |  | Down (514) ; Intermittent (200) ; Slow (55) |
| `sys_id` | VARCHAR | 0.00% | 3,954,917 |  | <id: 3,954,917 distinct> |
| `short_description` | VARCHAR | 0.00% | 1,289,354 |  | <text: length min 0 / median 63 / max 160> |
| `description` | VARCHAR | 5.08% | 3,551,242 |  | <text: length min 0 / median 254 / max 2.823e+06> |
| `close_notes` | VARCHAR | 11.41% | 2,282,651 |  | <text: length min 0 / median 55 / max 964806> |
| `cause` | VARCHAR | 96.00% | 48,698 |  | <text: length min 0 / median 0 / max 73625> |
| `work_notes` | VARCHAR | 7.13% | 3,628,600 |  | <text: length min 0 / median 152 / max 7.009e+06> |
| `comments` | VARCHAR | 6.04% | 3,840,294 |  | <text: length min 0 / median 107 / max 1.484e+06> |
| `u_business_impact_statement` | VARCHAR | 99.88% | 3,373 |  | <text: length min 0 / median 0 / max 2570> |
| `u_callback_info` | VARCHAR | 92.87% | 172,276 |  | <text: length min 0 / median 0 / max 40> |
| `u_conference_info` | VARCHAR | 99.99% | 326 |  | <text: length min 0 / median 0 / max 1715> |
| `u_mim_notes` | VARCHAR | 99.99% | 270 |  | <text: length min 0 / median 0 / max 40370> |
| `u_possible_root_cause` | VARCHAR | 100.00% | 16 |  | <text: length min 0 / median 0 / max 55> |
| `u_resolution_type` | VARCHAR | 9.01% | 34 |  | <text: length min 6 / median 11 / max 25> |
| `u_time_resolution_team_assembled` | VARCHAR | 99.68% | 11,800 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround_provided_ind` | VARCHAR | 0.00% | 2 |  | <text: length min 4 / median 5 / max 5> |
| `u_workaround_provided_dtm` | VARCHAR | 99.47% | 22,580 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround` | VARCHAR | 99.47% | 10,922 |  | <text: length min 0 / median 0 / max 24506> |
| `u_steps_to_replicate` | VARCHAR | 99.98% | 326 |  | <text: length min 0 / median 0 / max 6342> |

Full table: `dict/data__raw__snow__incidents.jsonl_gz.columns.csv`.

## Anything odd

- `impact`: 0.0% blank strings (not null)
- `urgency`: 0.0% blank strings (not null)
- `priority`: 0.0% blank strings (not null)
- `caller_id`: 0.0% blank strings (not null)
- `u_on_behalf_of`: 81.7% blank strings (not null)
- `assignment_group`: 0.0% blank strings (not null)
- `assigned_to`: 40.3% blank strings (not null)
- `cmdb_ci`: 57.2% blank strings (not null)
- `affected_application`: 69.6% blank strings (not null)
- `opened_by`: 24.8% blank strings (not null)
- `u_knowledge_id`: 27.0% blank strings (not null)
- `u_major_incident`: constant column (one distinct value, 0.0% null)
- `u_major_incident`: 100.0% blank strings (not null)
- `u_department_id`: 16.3% blank strings (not null)
- `u_department_street`: 17.0% blank strings (not null)
- `u_department_state`: 17.0% blank strings (not null)
- `u_department_zip`: 17.0% blank strings (not null)
- `u_department_city`: 17.0% blank strings (not null)
- `u_department_contact`: 33.6% blank strings (not null)
- `u_department_phone`: 17.0% blank strings (not null)
- `u_serial_number`: 74.7% blank strings (not null)
- `rfc`: 100.0% blank strings (not null)
- `caused_by`: 99.9% blank strings (not null)
- `parent_incident`: 97.8% blank strings (not null)
- `problem_id`: 93.8% blank strings (not null)
- `correlation_id`: 61.3% blank strings (not null)
- `u_issue_start`: 75.9% blank strings (not null)
- `u_mitigation_time`: 99.7% blank strings (not null)
- `business_impact`: 99.8% blank strings (not null)
- `business_service`: 99.9% blank strings (not null)
- `closed_at`: 12.3% blank strings (not null)
- `closed_by`: 16.2% blank strings (not null)
- `cmdb_ci_business_app`: constant column (one distinct value, 0.0% null)
- `cmdb_ci_business_app`: 100.0% blank strings (not null)
- `company`: 89.1% blank strings (not null)
- `hold_reason`: 99.3% blank strings (not null)
- `promoted_by`: 100.0% blank strings (not null)
- `promoted_on`: 100.0% blank strings (not null)
- `proposed_by`: 100.0% blank strings (not null)
- `proposed_on`: 100.0% blank strings (not null)
- `reopened_by`: 97.8% blank strings (not null)
- `reopened_time`: 97.8% blank strings (not null)
- `resolved_at`: 10.1% blank strings (not null)
- `resolved_by`: 30.2% blank strings (not null)
- `u_ext_supplier`: 98.9% blank strings (not null)
- `u_function_last_worked`: 99.3% blank strings (not null)
- `u_mi_manager`: 99.9% blank strings (not null)
- `u_mi_manager_group`: 99.9% blank strings (not null)
- `u_pending_reason`: constant column (one distinct value, 100.0% null)
- `u_record_producer`: 88.6% blank strings (not null)
- `u_request`: 99.3% blank strings (not null)
- `u_requested_item`: 99.3% blank strings (not null)
- `watch_list`: 96.3% blank strings (not null)
- `u_reconvene_start`: 100.0% blank strings (not null)
- `u_service_restored_time`: 77.4% blank strings (not null)
- `u_time_to_engage`: 99.8% blank strings (not null)
- `u_time_to_alert`: 99.4% blank strings (not null)
- `u_time_to_confirm`: 100.0% blank strings (not null)
- `u_time_to_mitigate`: 100.0% blank strings (not null)
- `correlation_display`: 99.0% blank strings (not null)
- `u_business_sign_off_poc`: 100.0% blank strings (not null)
- `u_major_incident_completion_time`: 100.0% blank strings (not null)
- `u_time_to_escalate`: 100.0% blank strings (not null)
- `u_opened_from`: 91.2% blank strings (not null)
- `attached_knowledge`: all values empty (null)
- `additional_assignee_list`: 98.3% blank strings (not null)
- `group_list`: 100.0% blank strings (not null)
- `user_input`: 100.0% blank strings (not null)
- `short_description`: 0.0% blank strings (not null)
- `description`: 5.1% blank strings (not null)
- `close_notes`: 11.4% blank strings (not null)
- `cause`: 96.0% blank strings (not null)
- `work_notes`: 7.1% blank strings (not null)
- `comments`: 6.0% blank strings (not null)
- `u_business_impact_statement`: 99.9% blank strings (not null)
- `u_callback_info`: 92.9% blank strings (not null)
- `u_conference_info`: 100.0% blank strings (not null)
- `u_mim_notes`: 100.0% blank strings (not null)
- `u_possible_root_cause`: 100.0% blank strings (not null)
- `u_time_resolution_team_assembled`: 99.7% blank strings (not null)
- ... 13 more (see stats json)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan
