# data__store__tickets___by_folder__W.parquet

- **Source id:** `data__store__tickets___by_folder__W.parquet`  | **zone:** store_tickets  | **format:** parquet (.parquet)
- **Files:** 39 (total 1,617.5 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/tickets/_by_folder` (stem `<W>`)
- **Rows (full data):** 3,954,917  | **Columns:** 101
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 75.2 s)

## What one row is

one row per `number` (distinct = rows = 3,954,917, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 3,954,917 | 3,954,917 | 0 | yes |
| record_url | 3,954,917 | 3,954,917 | 0 | yes |
| sys_id | 3,954,917 | 3,954,917 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at_ts` (primary) | date | 2026-01-31 23:32:13 | 2026-10-24 22:23:00 | 3,954,917 | 0 | 39 | 39 | 11,030 / 103,121 / 118,284 | none |
| `opened_at` | str | 2026-01-31 23:32:13 | 2026-10-24 22:23:00 | 3,954,917 | 0 | 39 | 39 | 11,030 / 103,121 / 118,284 | none |
| `sys_created_on` | str | 2026-02-01 00:00:15 | 2026-10-24 22:23:01 | 3,954,917 | 0 | 39 | 39 | 11,023 / 103,126 / 118,283 | none |
| `_week` | weekstr | 2026-W05 | 2026-W43 | 3,954,917 | 0 | 39 | 39 | 11,030 / 103,121 / 118,284 | none |
| `closed_at` | str | 2026-02-01 00:05:29 | 2026-10-24 22:21:22 | 3,954,917 | 0 | 39 | 39 | 3,434 / 95,659 / 170,081 | none |
| `promoted_on` | str | 2026-02-02 16:25:26 | 2026-10-24 01:15:54 | 3,954,917 | 0 | 38 | 38 | 5 / 19 / 34 | none |
| `proposed_on` | str | 2026-02-01 13:42:00 | 2026-10-24 01:15:54 | 3,954,917 | 0 | 39 | 39 | 1 / 19 / 36 | none |
| `reopened_time` | str | 2026-02-01 07:43:46 | 2026-10-24 22:19:39 | 3,954,917 | 0 | 39 | 39 | 37 / 2,358 / 3,126 | none |
| `resolved_at` | str | 2026-02-01 00:05:27 | 2026-10-24 22:22:35 | 3,954,917 | 0 | 39 | 39 | 5,507 / 93,472 / 164,949 | none |
| `source_week` | weekstr | 2026-W05 | 2026-W43 | 3,954,917 | 0 | 39 | 39 | 11,023 / 103,126 / 118,283 | none |
| `sys_updated_on` | str | 2026-02-01 00:05:29 | 2026-10-24 22:23:02 | 3,954,917 | 0 | 39 | 39 | 3,397 / 99,292 / 189,620 | none |
| `u_function_last_worked` | str | 2024-06-01 04:00:00 | 2026-10-25 04:00:00 | 3,954,917 | 0 | 126 | 49 | 1 / 679 / 1,793 | 2024-W23, 2024-W24, 2024-W25, 2024-W26, 2024-W27, 2024-W28, 2024-W29, 2024-W30, 2024-W31, 2024-W32, 2024-W33, 2024-W34, 2024-W35, 2024-W36, 2024-W37, 2024-W38, 2024-W39, 2024-W40, 2024-W41, 2024-W42, 2024-W43, 2024-W44, 2024-W45, 2024-W46, 2024-W47, 2024-W48, 2024-W49, 2024-W50, 2024-W51, 2024-W52, 2025-W01, 2025-W02, 2025-W03, 2025-W04, 2025-W05, 2025-W06, 2025-W07, 2025-W08, 2025-W09, 2025-W10 ... (+37 more; full list in weeks.csv) |
| `u_issue_start` | str | 2025-01-15 06:35:08 | 2026-10-25 03:19:59 | 3,954,917 | 0 | 93 | 81 | 1 / 77 / 38,431 | 2025-W04, 2025-W05, 2025-W06, 2025-W07, 2025-W08, 2025-W09, 2025-W10, 2025-W11, 2025-W12, 2025-W14, 2025-W16, 2025-W17 |
| `u_mitigation_time` | str | 2025-05-04 19:19:00 | 3036-08-05 04:30:00 | 3,954,917 | 0 | 52766 | 43 | 1 / 238 / 417 | 2025-W19, 2025-W20, 2025-W21, 2025-W22, 2025-W23, 2025-W24, 2025-W25, 2025-W26, 2025-W27, 2025-W28, 2025-W29, 2025-W31, 2025-W32, 2025-W33, 2025-W34, 2025-W35, 2025-W36, 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W41, 2025-W42, 2025-W43, 2025-W44, 2025-W45, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W04, 2026-W45, 2026-W46, 2026-W47 ... (+52683 more; full list in weeks.csv) |

Rows per ISO week for every date column: `dict/data__store__tickets___by_folder__W.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 3,954,917 | 39 | 2026-01-31 23:32:13 | 2026-10-24 22:23:00 | 362,213 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 3,954,917 |  | <id: 3,954,917 distinct> |
| `state` | VARCHAR | 0.00% | 7 |  | Closed (3,514,391) ; Canceled (141,152) ; Resolved (129,305) ; Assigned (126,538) ; Work in Progress (26,263) |
| `contact_type` | VARCHAR | 0.01% | 9 |  | <id: 9 distinct> |
| `impact` | VARCHAR | 0.00% | 5 |  | 3 - Moderate (1,503,513) ; 4 - Minor (1,291,771) ; 2 - Significant (989,460) ; 1 - Extensive (170,166) ;  (7) |
| `urgency` | VARCHAR | 0.00% | 6 |  | 3 - Medium (1,482,981) ; 4 - Low (1,239,801) ; 2 - High (1,033,135) ; 1 - Critical (198,745) ; (5) (248) |
| `priority` | VARCHAR | 0.00% | 6 |  | 5 - Very Low (1,290,869) ; 3 - Medium (1,114,454) ; 4 - Low (1,020,654) ; 2 - High (389,727) ; 1 - Critical (139,206) |
| `caller_id` | VARCHAR | 0.00% | 371,689 |  | <id: 371,689 distinct> |
| `u_on_behalf_of` | VARCHAR | 81.96% | 138,309 |  | <id: 138,309 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 4,778 |  | <id: 4,778 distinct> |
| `assigned_to` | VARCHAR | 39.79% | 13,155 |  | <id: 13,155 distinct> |
| `category` | VARCHAR | 0.10% | 34 |  | Application ; Hardware ; Monitoring ; AV / Conf room ; Access |
| `subcategory` | VARCHAR | 36.93% | 136 |  | Access ; Maintenance ; Component Failure ; Alert ; Data |
| `cmdb_ci` | VARCHAR | 57.17% | 339,343 |  | <id: 339,343 distinct> |
| `u_ci_class_name` | VARCHAR | 0.03% | 344 |  | <id: 344 distinct> |
| `affected_application` | VARCHAR | 69.57% | 2,557 |  | <id: 2,557 distinct> |
| `sys_updated_by` | VARCHAR | 0.00% | 68,597 |  | <id: 68,597 distinct> |
| `sys_updated_on` | VARCHAR | 0.00% | 3,509,994 |  | <id: 3,509,994 distinct> |
| `sys_created_by` | VARCHAR | 0.00% | 84,907 |  | <id: 84,907 distinct> |
| `sys_created_on` | VARCHAR | 0.00% | 3,301,403 |  | <id: 3,301,403 distinct> |
| `opened_by` | VARCHAR | 25.02% | 83,263 |  | <id: 83,263 distinct> |
| `u_knowledge_id` | VARCHAR | 26.70% | 14,101 |  | <id: 14,101 distinct> |
| `u_major_incident` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_department_id` | VARCHAR | 16.19% | 14,158 |  | <id: 14,158 distinct> |
| `u_department_street` | VARCHAR | 16.84% | 13,314 |  | <id: 13,314 distinct> |
| `u_department_state` | VARCHAR | 16.84% | 213 |  | KA ; AZ ; SA ; CA ; PR |
| `u_department_zip` | VARCHAR | 16.84% | 9,668 |  | <id: 9,668 distinct> |
| `u_department_city` | VARCHAR | 16.84% | 4,712 |  | <id: 4,712 distinct> |
| `u_department_contact` | VARCHAR | 33.30% | 7,244 |  | <id: 7,244 distinct> |
| `u_department_phone` | VARCHAR | 16.84% | 9,403 |  | <id: 9,403 distinct> |
| `u_serial_number` | VARCHAR | 74.36% | 362,213 |  | <id: 362,213 distinct> |
| `rfc` | VARCHAR | 99.98% | 575 |  | <string, 575 distinct; length 0/0/10> |
| `caused_by` | VARCHAR | 99.91% | 1,021 |  | <string, 1,021 distinct; length 0/0/10> |
| `parent_incident` | VARCHAR | 97.93% | 11,239 |  | <id: 11,239 distinct> |
| `problem_id` | VARCHAR | 93.61% | 8,649 |  | <string, 8,649 distinct; length 0/0/10> |
| `record_url` | VARCHAR | 0.00% | 3,954,917 |  | <text: length min 121 / median 146 / max 146> |
| `correlation_id` | VARCHAR | 61.28% | 1,529,457 |  | <id: 1,529,457 distinct> |
| `u_issue_start` | VARCHAR | 75.81% | 241,462 |  | <id: 241,462 distinct> |
| `u_mitigation_time` | VARCHAR | 99.74% | 9,916 |  |  ; 2026-05-12 21:18:03 ; 2026-06-02 22:41:00 ; 2026-05-29 09:28:06 ; 2026-02-17 14:15:00 |
| `opened_at` | VARCHAR | 0.00% | 3,299,866 |  | <id: 3,299,866 distinct> |
| `major_incident_state` | VARCHAR | 99.98% | 5 |  | <id: 5 distinct> |
| `business_impact` | VARCHAR | 99.84% | 2,583 |  | <text: length min 0 / median 0 / max 65859> |
| `business_service` | VARCHAR | 99.93% | 4 |  |  (3,952,043) ; All (2,848) ;  - Production (25) ; Change - CI Not Found (1) |
| `close_code` | VARCHAR | 5.67% | 17 |  | Solved (1,400,460) ; Integration (1,124,268) ; Solved Remotely (Permanently) (710,685) ; Solved Remotely (288,234) ; Closed/Resolved by Caller (117,529) |
| `closed_at` | VARCHAR | 7.56% | 3,305,581 |  | <id: 3,305,581 distinct> |
| `closed_by` | VARCHAR | 11.71% | 63,743 |  | <id: 63,743 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `company` | VARCHAR | 89.23% | 11,006 |  | <string, 11,006 distinct; length 0/0/51> |
| `hold_reason` | VARCHAR | 99.56% | 6 |  |  (3,937,655) ; Awaiting Problem (8,029) ; Awaiting User Info (7,466) ; Awaiting Vendor (1,720) ; Awaiting MI (32) |
| `promoted_by` | VARCHAR | 99.98% | 67 |  | <id: 67 distinct> |
| `promoted_on` | VARCHAR | 99.98% | 701 |  |  ; 2026-02-17 14:48:47 ; 2026-10-02 23:26:53 ; 2026-07-31 16:50:09 ; 2026-06-13 02:21:08 |
| `proposed_by` | VARCHAR | 99.99% | 113 |  | <id: 113 distinct> |
| `proposed_on` | VARCHAR | 99.98% | 745 |  |  ; 2026-02-17 14:48:47 ; 2026-10-02 23:26:53 ; 2026-07-31 16:50:09 ; 2026-06-13 02:21:08 |
| `reopened_by` | VARCHAR | 97.75% | 26,786 |  | <id: 26,786 distinct> |
| `reopened_time` | VARCHAR | 97.72% | 89,159 |  |  ; 2026-07-16 13:48:42 ; 2026-08-06 14:39:47 ; 2026-03-04 11:33:29 ; 2026-04-25 18:58:12 |
| `resolved_at` | VARCHAR | 7.93% | 3,031,429 |  | <id: 3,031,429 distinct> |
| `resolved_by` | VARCHAR | 28.75% | 34,993 |  | <id: 34,993 distinct> |
| `u_create_kb_article` | VARCHAR | 0.01% | 2 |  | No (3,953,907) ; Yes (581) |
| `u_ext_supplier` | VARCHAR | 99.01% | 280 |  | <string, 280 distinct; length 0/0/45> |
| `u_ext_supplier_rltd` | VARCHAR | 0.00% | 2 |  | false (3,915,711) ; true (39,206) |
| `u_function_last_worked` | VARCHAR | 99.28% | 27,113 |  |  ; 2026-05-12 21:13:16 ; 2026-04-15 23:20:31 ; 2026-02-13 12:59:28 ; 2026-06-19 13:52:08 |
| `u_mi_manager` | VARCHAR | 99.91% | 140 |  | <id: 140 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.90% | 29 |  | <id: 29 distinct> |
| `u_pending_reason` | VARCHAR | 100.00% | 1 |  | Awaiting User Info (3) |
| `u_record_producer` | VARCHAR | 88.98% | 293 |  | <string, 293 distinct; length 0/0/73> |
| `u_request` | VARCHAR | 99.28% | 28,559 |  | <string, 28,559 distinct; length 0/0/11> |
| `u_requested_item` | VARCHAR | 99.27% | 28,703 |  | <string, 28,703 distinct; length 0/0/12> |
| `watch_list` | VARCHAR | 96.25% | 71,297 |  | <text: length min 0 / median 0 / max 3349> |
| `u_reconvene_start` | VARCHAR | 100.00% | 18 |  |  (3,954,900) ; 2026-02-03 07:17:43 (1) ; 2026-02-06 12:37:29 (1) ; 2026-02-09 15:30:54 (1) ; 2026-02-23 17:00:00 (1) |
| `u_reconvene_approved` | VARCHAR | 0.00% | 2 |  | false (3,954,899) ; true (18) |
| `u_service_restored_time` | VARCHAR | 76.90% | 40,068 |  | <string, 40,068 distinct; length 0/0/14> |
| `u_time_to_engage` | VARCHAR | 99.79% | 973 |  | <string, 973 distinct; length 0/0/14> |
| `u_time_to_alert` | VARCHAR | 99.40% | 1,278 |  | <string, 1,278 distinct; length 0/0/15> |
| `u_time_to_confirm` | VARCHAR | 99.98% | 18 |  |  (3,954,217) ; 0 Seconds (677) ; 1 Second (6) ; 12 Minutes (2) ; 5 Minutes (2) |
| `u_time_to_mitigate` | VARCHAR | 99.98% | 401 |  | <string, 401 distinct; length 0/0/17> |
| `correlation_display` | VARCHAR | 99.01% | 39,244 |  | <string, 39,244 distinct; length 0/0/23> |
| `u_reconvene_requested` | VARCHAR | 0.00% | 2 |  | false (3,954,900) ; true (17) |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 2 |  | <id: 2 distinct> |
| `u_major_incident_completion_time` | VARCHAR | 99.98% | 337 |  | <id: 337 distinct> |
| `u_time_to_escalate` | VARCHAR | 99.98% | 252 |  | <string, 252 distinct; length 0/0/13> |
| `u_opened_from` | VARCHAR | 91.17% | 348,472 |  | <string, 348,472 distinct; length 0/0/13> |
| `u_corporate_impacting_incident` | VARCHAR | 0.00% | 2 |  | <id: 2 distinct> |
| `attached_knowledge` | VARCHAR | 100.00% | 0 |  |  |
| `u_confidential` | VARCHAR | 0.00% | 2 |  | false (3,953,707) ; true (1,210) |
| `additional_assignee_list` | VARCHAR | 98.30% | 7,084 |  | <text: length min 0 / median 0 / max 337> |
| `group_list` | VARCHAR | 100.00% | 4 |  | <id: 4 distinct> |
| `user_input` | VARCHAR | 99.99% | 213 |  | <text: length min 0 / median 0 / max 1206> |
| `u_function_impact_type` | VARCHAR | 99.98% | 3 |  | Down (432) ; Intermittent (171) ; Slow (43) |
| `sys_id` | VARCHAR | 0.00% | 3,954,917 |  | <id: 3,954,917 distinct> |
| `source_week` | VARCHAR | 0.00% | 39 |  | 2026-W38 ; 2026-W30 ; 2026-W35 ; 2026-W37 ; 2026-W24 |
| `opened_at_ts` | TIMESTAMP_NS | 0.00% | 3,299,866 | 2026-01-31 23:32:13 .. 2026-10-24 22:23:00 | 2026-09-18 06:40:21 ; 2026-07-25 17:58:47 ; 2026-08-25 20:10:18 ; 2026-09-08 22:27:02 ; 2026-09-15 17:36:23 |
| `linked_host` | VARCHAR | 56.87% | 180,147 |  | <id: 180,147 distinct> |
| `ci_host` | VARCHAR | 57.17% | 175,041 |  | <id: 175,041 distinct> |
| `link_match` | VARCHAR | 0.00% | 3 |  | none (3,919,871) ; hostname (20,701) ; serial (14,345) |
| `linked` | BOOLEAN | 0.00% | 2 |  | true=35,046 ; false=3,919,871 |
| `issue_type` | VARCHAR | 0.00% | 10 |  | Software / Application (1,547,928) ; Hardware Fault (533,732) ; Other (515,915) ; Access / Account (467,133) ; Peripheral / Accessory (397,035) |
| `is_device_health` | BOOLEAN | 0.00% | 2 |  | true=785,674 ; false=3,169,243 |
| `pc_key_v4` | VARCHAR | 99.11% | 13,941 |  | <id: 13,941 distinct> |
| `_week` | VARCHAR | 0.00% | 39 |  | 2026-W38 ; 2026-W30 ; 2026-W35 ; 2026-W37 ; 2026-W24 |
| `_rank` | BIGINT | 0.00% | 4 | 0 .. 3 | 1 ; 0 ; 2 ; 3 |
| `_order` | BIGINT | 0.00% | 47 | 0 .. 3803 | 3300 ; 2500 ; 3001 ; 3201 ; 1900 |
| `short_description` | VARCHAR | 0.00% | 1,287,541 |  | <text: length min 0 / median 63 / max 160> |
| `description` | VARCHAR | 5.10% | 3,544,252 |  | <text: length min 0 / median 254 / max 2.823e+06> |
| `close_notes` | VARCHAR | 9.41% | 2,281,041 |  | <text: length min 0 / median 61 / max 964806> |
| `cause` | VARCHAR | 95.93% | 48,633 |  | <text: length min 0 / median 0 / max 73625> |
| `work_notes` | VARCHAR | 6.80% | 3,589,660 |  | <text: length min 0 / median 151 / max 7.009e+06> |
| `comments` | VARCHAR | 4.89% | 3,722,440 |  | <text: length min 0 / median 107 / max 1.484e+06> |
| `u_business_impact_statement` | VARCHAR | 99.88% | 3,372 |  | <text: length min 0 / median 0 / max 2570> |
| `u_callback_info` | VARCHAR | 92.82% | 172,247 |  | <text: length min 0 / median 0 / max 40> |
| `u_conference_info` | VARCHAR | 99.99% | 326 |  | <text: length min 0 / median 0 / max 1715> |
| `u_mim_notes` | VARCHAR | 99.99% | 270 |  | <text: length min 0 / median 0 / max 40370> |
| `u_possible_root_cause` | VARCHAR | 100.00% | 16 |  | <text: length min 0 / median 0 / max 55> |
| `u_resolution_type` | VARCHAR | 8.10% | 34 |  | <text: length min 6 / median 11 / max 25> |
| `u_time_resolution_team_assembled` | VARCHAR | 99.70% | 11,793 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround_provided_ind` | VARCHAR | 0.00% | 2 |  | <text: length min 4 / median 5 / max 5> |
| `u_workaround_provided_dtm` | VARCHAR | 99.43% | 22,579 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround` | VARCHAR | 99.43% | 10,917 |  | <text: length min 0 / median 0 / max 24506> |
| `u_steps_to_replicate` | VARCHAR | 99.98% | 326 |  | <text: length min 0 / median 0 / max 6342> |
| `resolution` | VARCHAR | 0.00% | 12 |  | <text: length min 11 / median 18 / max 28> |

Full table: `dict/data__store__tickets___by_folder__W.parquet.columns.csv`.

## Anything odd

- `impact`: 0.0% blank strings (not null)
- `urgency`: 0.0% blank strings (not null)
- `priority`: 0.0% blank strings (not null)
- `caller_id`: 0.0% blank strings (not null)
- `u_on_behalf_of`: 82.0% blank strings (not null)
- `assignment_group`: 0.0% blank strings (not null)
- `assigned_to`: 39.8% blank strings (not null)
- `cmdb_ci`: 57.2% blank strings (not null)
- `affected_application`: 69.6% blank strings (not null)
- `opened_by`: 25.0% blank strings (not null)
- `u_knowledge_id`: 26.7% blank strings (not null)
- `u_major_incident`: constant column (one distinct value, 0.0% null)
- `u_major_incident`: 100.0% blank strings (not null)
- `u_department_id`: 16.2% blank strings (not null)
- `u_department_street`: 16.8% blank strings (not null)
- `u_department_state`: 16.8% blank strings (not null)
- `u_department_zip`: 16.8% blank strings (not null)
- `u_department_city`: 16.8% blank strings (not null)
- `u_department_contact`: 33.3% blank strings (not null)
- `u_department_phone`: 16.8% blank strings (not null)
- `u_serial_number`: 74.4% blank strings (not null)
- `rfc`: 100.0% blank strings (not null)
- `caused_by`: 99.9% blank strings (not null)
- `parent_incident`: 97.9% blank strings (not null)
- `problem_id`: 93.6% blank strings (not null)
- `correlation_id`: 61.3% blank strings (not null)
- `u_issue_start`: 75.8% blank strings (not null)
- `u_mitigation_time`: 99.7% blank strings (not null)
- `business_impact`: 99.8% blank strings (not null)
- `business_service`: 99.9% blank strings (not null)
- `closed_at`: 7.6% blank strings (not null)
- `closed_by`: 11.7% blank strings (not null)
- `cmdb_ci_business_app`: constant column (one distinct value, 0.0% null)
- `cmdb_ci_business_app`: 100.0% blank strings (not null)
- `company`: 89.2% blank strings (not null)
- `hold_reason`: 99.6% blank strings (not null)
- `promoted_by`: 100.0% blank strings (not null)
- `promoted_on`: 100.0% blank strings (not null)
- `proposed_by`: 100.0% blank strings (not null)
- `proposed_on`: 100.0% blank strings (not null)
- `reopened_by`: 97.7% blank strings (not null)
- `reopened_time`: 97.7% blank strings (not null)
- `resolved_at`: 7.9% blank strings (not null)
- `resolved_by`: 28.7% blank strings (not null)
- `u_ext_supplier`: 99.0% blank strings (not null)
- `u_function_last_worked`: 99.3% blank strings (not null)
- `u_mi_manager`: 99.9% blank strings (not null)
- `u_mi_manager_group`: 99.9% blank strings (not null)
- `u_pending_reason`: constant column (one distinct value, 100.0% null)
- `u_record_producer`: 89.0% blank strings (not null)
- `u_request`: 99.3% blank strings (not null)
- `u_requested_item`: 99.3% blank strings (not null)
- `watch_list`: 96.2% blank strings (not null)
- `u_reconvene_start`: 100.0% blank strings (not null)
- `u_service_restored_time`: 76.9% blank strings (not null)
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
- `linked_host`: 56.9% blank strings (not null)
- `ci_host`: 57.2% blank strings (not null)
- `short_description`: 0.0% blank strings (not null)
- `description`: 5.1% blank strings (not null)
- `close_notes`: 9.4% blank strings (not null)
- `cause`: 95.9% blank strings (not null)
- `work_notes`: 6.8% blank strings (not null)
- `comments`: 4.9% blank strings (not null)
- `u_business_impact_statement`: 99.9% blank strings (not null)
- `u_callback_info`: 92.8% blank strings (not null)
- `u_conference_info`: 100.0% blank strings (not null)
- `u_mim_notes`: 100.0% blank strings (not null)
- ... 17 more (see stats json)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan

## Schema variation between files

All files have the same column names and types.
