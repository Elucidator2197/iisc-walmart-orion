# archive__data_old__tickets.parquet

- **Source id:** `archive__data_old__tickets.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 21 (total 897.7 MB on disk); first/last modified 2026-10-22 / 2026-10-24
- **Location:** `_archive/data_old/tickets`
- **Rows (full data):** 2,109,256  | **Columns:** 100
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 20.8 s)

## What one row is

one row per `number` (distinct = rows = 2,109,256, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 2,109,256 | 2,109,256 | 0 | yes |
| record_url | 2,109,256 | 2,109,256 | 0 | yes |
| sys_id | 2,109,256 | 2,109,256 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at_ts` (primary) | date | 2026-05-31 22:07:17 | 2026-10-23 22:19:13 | 2,109,256 | 0 | 22 | 22 | 12 / 101,143 / 110,183 | none |
| `opened_at` | str | 2026-05-31 22:07:17 | 2026-10-23 22:19:13 | 2,109,256 | 0 | 22 | 22 | 12 / 101,143 / 110,183 | none |
| `sys_created_on` | str | 2026-06-01 00:00:01 | 2026-10-23 22:19:13 | 2,109,256 | 0 | 21 | 21 | 75,924 / 101,140 / 110,186 | none |
| `closed_at` | str | 2026-06-01 00:06:50 | 2026-10-23 22:21:21 | 2,109,256 | 0 | 21 | 21 | 27,498 / 89,677 / 135,129 | none |
| `promoted_on` | str | 2026-06-01 15:11:31 | 2026-10-23 04:36:40 | 2,109,256 | 0 | 21 | 21 | 13 / 19 / 34 | none |
| `proposed_on` | str | 2026-06-01 15:11:31 | 2026-10-23 04:36:40 | 2,109,256 | 0 | 21 | 21 | 13 / 20 / 36 | none |
| `reopened_time` | str | 2026-06-01 02:07:57 | 2026-10-23 22:19:09 | 2,109,256 | 0 | 21 | 21 | 1,314 / 2,254 / 2,962 | none |
| `resolved_at` | str | 2026-06-01 00:06:45 | 2026-10-23 22:23:36 | 2,109,256 | 0 | 21 | 21 | 68,676 / 88,449 / 129,809 | none |
| `source_week` | weekstr | 2026-W23 | 2026-W43 | 2,109,256 | 0 | 21 | 21 | 75,924 / 101,136 / 110,186 | none |
| `sys_updated_on` | str | 2026-06-01 00:06:50 | 2026-10-23 22:24:03 | 2,109,256 | 0 | 21 | 21 | 26,997 / 98,698 / 189,049 | none |
| `u_function_last_worked` | str | 2024-06-01 04:00:00 | 2026-10-25 04:00:00 | 2,109,256 | 0 | 126 | 30 | 1 / 653 / 758 | 2024-W23, 2024-W24, 2024-W25, 2024-W26, 2024-W27, 2024-W28, 2024-W29, 2024-W30, 2024-W31, 2024-W32, 2024-W33, 2024-W34, 2024-W35, 2024-W36, 2024-W37, 2024-W38, 2024-W39, 2024-W40, 2024-W41, 2024-W42, 2024-W43, 2024-W44, 2024-W45, 2024-W46, 2024-W47, 2024-W48, 2024-W49, 2024-W50, 2024-W51, 2024-W52, 2025-W01, 2025-W02, 2025-W03, 2025-W04, 2025-W05, 2025-W06, 2025-W07, 2025-W08, 2025-W09, 2025-W10 ... (+56 more; full list in weeks.csv) |
| `u_issue_start` | str | 2025-04-30 05:00:00 | 2026-10-24 03:15:18 | 2,109,256 | 0 | 78 | 75 | 1 / 8 / 26,639 | 2025-W27, 2025-W47, 2025-W51 |
| `u_mitigation_time` | str | 2025-07-27 08:36:00 | 3036-08-05 04:30:00 | 2,109,256 | 0 | 52754 | 25 | 1 / 258 / 417 | 2025-W31, 2025-W32, 2025-W33, 2025-W34, 2025-W35, 2025-W36, 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W41, 2025-W42, 2025-W43, 2025-W44, 2025-W45, 2025-W46, 2025-W47, 2025-W48, 2025-W49, 2025-W50, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W04, 2026-W05, 2026-W06, 2026-W07, 2026-W08, 2026-W09, 2026-W10, 2026-W11, 2026-W12, 2026-W13, 2026-W14, 2026-W15, 2026-W16, 2026-W17, 2026-W18 ... (+52689 more; full list in weeks.csv) |
| `u_reconvene_start` | str | 2026-06-19 14:30:00 | 2026-09-24 23:25:15 | 2,109,256 | 0 | 15 | 8 | 1 / 1 / 2 | 2026-W30, 2026-W31, 2026-W32, 2026-W33, 2026-W34, 2026-W36, 2026-W38 |

Rows per ISO week for every date column: `dict/archive__data_old__tickets.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,109,256 | 21 | 2026-05-31 22:07:17 | 2026-10-23 22:19:13 | 220,625 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 2,109,256 |  | <id: 2,109,256 distinct> |
| `state` | VARCHAR | 0.00% | 7 |  | Closed (1,755,979) ; Resolved (125,499) ; Assigned (114,052) ; Canceled (72,480) ; Work in Progress (24,657) |
| `contact_type` | VARCHAR | 0.01% | 9 |  | <id: 9 distinct> |
| `impact` | VARCHAR | 0.00% | 5 |  | 3 - Moderate (835,031) ; 4 - Minor (702,768) ; 2 - Significant (478,663) ; 1 - Extensive (92,790) ;  (4) |
| `urgency` | VARCHAR | 0.00% | 6 |  | 3 - Medium (824,767) ; 4 - Low (680,862) ; 2 - High (493,174) ; 1 - Critical (110,213) ; (5) (236) |
| `priority` | VARCHAR | 0.00% | 6 |  | 5 - Very Low (705,932) ; 3 - Medium (612,529) ; 4 - Low (570,595) ; 2 - High (143,420) ; 1 - Critical (76,776) |
| `caller_id` | VARCHAR | 0.00% | 276,492 |  | <id: 276,492 distinct> |
| `u_on_behalf_of` | VARCHAR | 80.85% | 101,793 |  | <id: 101,793 distinct> |
| `assignment_group` | VARCHAR | 0.00% | 4,027 |  | <id: 4,027 distinct> |
| `assigned_to` | VARCHAR | 39.31% | 10,281 |  | <id: 10,281 distinct> |
| `category` | VARCHAR | 0.18% | 33 |  | Application ; Network ; Printing ; Hardware ; Storage |
| `subcategory` | VARCHAR | 39.87% | 135 |  | Print queue ; Peripherals / Cables ; Error/Failure ; Data ; SAN Space |
| `cmdb_ci` | VARCHAR | 57.86% | 220,625 |  | <id: 220,625 distinct> |
| `u_ci_class_name` | VARCHAR | 0.04% | 295 |  | <id: 295 distinct> |
| `affected_application` | VARCHAR | 68.63% | 2,080 |  | <id: 2,080 distinct> |
| `sys_updated_by` | VARCHAR | 0.00% | 48,143 |  | <id: 48,143 distinct> |
| `sys_updated_on` | VARCHAR | 0.00% | 1,887,675 |  | <id: 1,887,675 distinct> |
| `sys_created_by` | VARCHAR | 0.00% | 63,217 |  | <id: 63,217 distinct> |
| `sys_created_on` | VARCHAR | 0.00% | 1,784,328 |  | <id: 1,784,328 distinct> |
| `opened_by` | VARCHAR | 22.78% | 62,786 |  | <id: 62,786 distinct> |
| `u_knowledge_id` | VARCHAR | 26.35% | 10,584 |  | <id: 10,584 distinct> |
| `u_major_incident` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_department_id` | VARCHAR | 16.43% | 13,778 |  | <id: 13,778 distinct> |
| `u_department_street` | VARCHAR | 17.10% | 13,135 |  | <id: 13,135 distinct> |
| `u_department_state` | VARCHAR | 17.10% | 210 |  | MA ; TX ; SK ; AZ ; NLE |
| `u_department_zip` | VARCHAR | 17.10% | 9,576 |  | <id: 9,576 distinct> |
| `u_department_city` | VARCHAR | 17.10% | 4,672 |  | <id: 4,672 distinct> |
| `u_department_contact` | VARCHAR | 34.23% | 7,191 |  | <id: 7,191 distinct> |
| `u_department_phone` | VARCHAR | 17.10% | 9,340 |  | <id: 9,340 distinct> |
| `u_serial_number` | VARCHAR | 76.26% | 220,012 |  | <id: 220,012 distinct> |
| `rfc` | VARCHAR | 99.98% | 288 |  | <string, 288 distinct; length 0/0/10> |
| `caused_by` | VARCHAR | 99.86% | 633 |  | <string, 633 distinct; length 0/0/10> |
| `parent_incident` | VARCHAR | 97.85% | 6,406 |  | <id: 6,406 distinct> |
| `problem_id` | VARCHAR | 93.76% | 5,876 |  | <string, 5,876 distinct; length 0/0/10> |
| `record_url` | VARCHAR | 0.00% | 2,109,256 |  | <text: length min 121 / median 146 / max 146> |
| `correlation_id` | VARCHAR | 59.62% | 850,738 |  | <id: 850,738 distinct> |
| `u_issue_start` | VARCHAR | 78.08% | 141,219 |  | <id: 141,219 distinct> |
| `u_mitigation_time` | VARCHAR | 99.72% | 5,878 |  |  ; 2026-08-26 14:07:00 ; 2026-10-23 04:45:15 ; 2026-09-25 00:18:00 ; 2026-06-22 16:03:00 |
| `opened_at` | VARCHAR | 0.00% | 1,783,723 |  | <id: 1,783,723 distinct> |
| `major_incident_state` | VARCHAR | 99.98% | 4 |  | <id: 4 distinct> |
| `business_impact` | VARCHAR | 99.85% | 1,403 |  | <text: length min 0 / median 0 / max 13136> |
| `business_service` | VARCHAR | 99.96% | 4 |  |  (2,108,493) ; All (737) ;  - Production (25) ; Change - CI Not Found (1) |
| `close_code` | VARCHAR | 7.04% | 17 |  | Solved (754,733) ; Integration (616,177) ; Solved Remotely (Permanently) (315,086) ; Solved Remotely (155,232) ; Closed/Resolved by Caller (66,954) |
| `closed_at` | VARCHAR | 13.30% | 1,685,044 |  | <id: 1,685,044 distinct> |
| `closed_by` | VARCHAR | 17.14% | 42,289 |  | <id: 42,289 distinct> |
| `cmdb_ci_business_app` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `company` | VARCHAR | 88.93% | 7,416 |  | <string, 7,416 distinct; length 0/0/51> |
| `hold_reason` | VARCHAR | 99.21% | 6 |  |  (2,092,669) ; Awaiting Problem (7,568) ; Awaiting User Info (7,325) ; Awaiting Vendor (1,650) ; Awaiting MI (32) |
| `promoted_by` | VARCHAR | 99.98% | 46 |  | <id: 46 distinct> |
| `promoted_on` | VARCHAR | 99.98% | 431 |  |  ; 2026-08-18 16:13:11 ; 2026-09-09 22:52:11 ; 2026-08-29 06:42:59 ; 2026-09-23 22:10:13 |
| `proposed_by` | VARCHAR | 99.99% | 77 |  | <id: 77 distinct> |
| `proposed_on` | VARCHAR | 99.98% | 458 |  |  ; 2026-08-18 16:13:11 ; 2026-09-09 22:52:11 ; 2026-08-29 06:42:59 ; 2026-09-23 22:10:13 |
| `reopened_by` | VARCHAR | 97.80% | 16,350 |  | <id: 16,350 distinct> |
| `reopened_time` | VARCHAR | 97.78% | 46,375 |  |  ; 2026-09-11 17:07:11 ; 2026-06-15 23:15:42 ; 2026-09-22 23:16:23 ; 2026-07-29 16:32:02 |
| `resolved_at` | VARCHAR | 10.92% | 1,618,881 |  | <id: 1,618,881 distinct> |
| `resolved_by` | VARCHAR | 28.01% | 23,281 |  | <id: 23,281 distinct> |
| `u_create_kb_article` | VARCHAR | 0.01% | 2 |  | No (2,108,711) ; Yes (293) |
| `u_ext_supplier` | VARCHAR | 98.71% | 182 |  | <string, 182 distinct; length 0/0/36> |
| `u_ext_supplier_rltd` | VARCHAR | 0.00% | 2 |  | false (2,082,138) ; true (27,118) |
| `u_function_last_worked` | VARCHAR | 99.33% | 13,197 |  |  ; 2026-07-24 19:12:25 ; 2026-08-15 01:44:00 ; 2026-10-23 04:35:15 ; 2026-09-24 21:58:00 |
| `u_mi_manager` | VARCHAR | 99.89% | 116 |  | <id: 116 distinct> |
| `u_mi_manager_group` | VARCHAR | 99.89% | 27 |  | <id: 27 distinct> |
| `u_pending_reason` | VARCHAR | 100.00% | 1 |  | Awaiting User Info (3) |
| `u_record_producer` | VARCHAR | 88.43% | 279 |  | <string, 279 distinct; length 0/0/73> |
| `u_request` | VARCHAR | 99.26% | 15,639 |  | <string, 15,639 distinct; length 0/0/11> |
| `u_requested_item` | VARCHAR | 99.25% | 15,724 |  | <string, 15,724 distinct; length 0/0/12> |
| `watch_list` | VARCHAR | 96.15% | 41,551 |  | <text: length min 0 / median 0 / max 2671> |
| `u_reconvene_start` | VARCHAR | 100.00% | 11 |  |  (2,109,246) ; 2026-06-19 14:30:00 (1) ; 2026-06-27 16:00:00 (1) ; 2026-06-29 23:00:00 (1) ; 2026-07-01 18:00:00 (1) |
| `u_reconvene_approved` | VARCHAR | 0.00% | 2 |  | false (2,109,246) ; true (10) |
| `u_service_restored_time` | VARCHAR | 79.60% | 23,005 |  | <string, 23,005 distinct; length 0/0/14> |
| `u_time_to_engage` | VARCHAR | 99.77% | 605 |  | <string, 605 distinct; length 0/0/13> |
| `u_time_to_alert` | VARCHAR | 99.47% | 879 |  | <string, 879 distinct; length 0/0/15> |
| `u_time_to_confirm` | VARCHAR | 99.98% | 11 |  |  (2,108,826) ; 0 Seconds (417) ; 1 Second (4) ; 5 Minutes (2) ; 1 Minute (1) |
| `u_time_to_mitigate` | VARCHAR | 99.97% | 297 |  | <string, 297 distinct; length 0/0/17> |
| `correlation_display` | VARCHAR | 98.97% | 21,576 |  | <string, 21,576 distinct; length 0/0/23> |
| `u_reconvene_requested` | VARCHAR | 0.00% | 2 |  | false (2,109,245) ; true (11) |
| `u_business_sign_off_poc` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `u_major_incident_completion_time` | VARCHAR | 99.98% | 261 |  | <id: 261 distinct> |
| `u_time_to_escalate` | VARCHAR | 99.98% | 190 |  | <string, 190 distinct; length 0/0/12> |
| `u_opened_from` | VARCHAR | 91.32% | 182,746 |  | <string, 182,746 distinct; length 0/0/13> |
| `u_corporate_impacting_incident` | VARCHAR | 0.00% | 2 |  | <id: 2 distinct> |
| `attached_knowledge` | VARCHAR | 100.00% | 0 |  |  |
| `u_confidential` | VARCHAR | 0.00% | 2 |  | false (2,108,920) ; true (336) |
| `additional_assignee_list` | VARCHAR | 98.32% | 4,423 |  | <text: length min 0 / median 0 / max 337> |
| `group_list` | VARCHAR | 100.00% | 1 |  | <id: 1 distinct> |
| `user_input` | VARCHAR | 99.99% | 115 |  | <text: length min 0 / median 0 / max 452> |
| `u_function_impact_type` | VARCHAR | 99.98% | 3 |  | Down (267) ; Intermittent (106) ; Slow (31) |
| `sys_id` | VARCHAR | 0.00% | 2,109,256 |  | <id: 2,109,256 distinct> |
| `source_week` | VARCHAR | 0.00% | 21 |  | 2026-W41 (110,186) ; 2026-W36 (107,192) ; 2026-W30 (107,055) ; 2026-W38 (105,267) ; 2026-W39 (104,564) |
| `opened_at_ts` | TIMESTAMP_NS | 0.00% | 1,783,723 | 2026-05-31 22:07:17 .. 2026-10-23 22:19:13 | 2026-10-23 20:18:54 ; 2026-09-09 16:20:20 ; 2026-09-26 19:05:22 ; 2026-08-15 01:03:43 ; 2026-09-09 18:22:55 |
| `linked_host` | VARCHAR | 57.38% | 113,083 |  | <id: 113,083 distinct> |
| `ci_host` | VARCHAR | 57.86% | 107,546 |  | <id: 107,546 distinct> |
| `link_match` | VARCHAR | 0.00% | 3 |  | none (2,082,051) ; hostname (15,359) ; serial (11,846) |
| `linked` | BOOLEAN | 0.00% | 2 |  | true=27,205 ; false=2,082,051 |
| `issue_type` | VARCHAR | 0.00% | 10 |  | Software / Application (846,936) ; Hardware Fault (294,684) ; Other (275,344) ; Peripheral / Accessory (214,857) ; Access / Account (213,487) |
| `is_device_health` | BOOLEAN | 0.00% | 2 |  | true=436,339 ; false=1,672,917 |
| `pc_key_v4` | VARCHAR | 99.07% | 12,946 |  | <id: 12,946 distinct> |
| `pc_key_v5` | VARCHAR | 96.48% | 45,675 |  | <id: 45,675 distinct> |
| `link_v5` | VARCHAR | 0.00% | 7 |  | none (2,034,053) ; full name (29,639) ; serial (24,096) ; text name (17,580) ; short name (3,024) |
| `short_description` | VARCHAR | 0.00% | 741,266 |  | <text: length min 0 / median 63 / max 160> |
| `description` | VARCHAR | 5.06% | 1,886,002 |  | <text: length min 0 / median 250 / max 851729> |
| `close_notes` | VARCHAR | 12.35% | 1,170,389 |  | <text: length min 0 / median 61 / max 765315> |
| `cause` | VARCHAR | 95.85% | 27,161 |  | <text: length min 0 / median 0 / max 73625> |
| `work_notes` | VARCHAR | 7.08% | 1,918,796 |  | <text: length min 0 / median 162 / max 1.456e+06> |
| `comments` | VARCHAR | 6.45% | 1,951,062 |  | <text: length min 0 / median 107 / max 1.174e+06> |
| `u_business_impact_statement` | VARCHAR | 99.86% | 2,037 |  | <text: length min 0 / median 0 / max 1110> |
| `u_callback_info` | VARCHAR | 92.81% | 100,248 |  | <text: length min 0 / median 0 / max 40> |
| `u_conference_info` | VARCHAR | 99.99% | 203 |  | <text: length min 0 / median 0 / max 1715> |
| `u_mim_notes` | VARCHAR | 99.99% | 158 |  | <text: length min 0 / median 0 / max 40370> |
| `u_possible_root_cause` | VARCHAR | 100.00% | 2 |  | <text: length min 0 / median 0 / max 22> |
| `u_resolution_type` | VARCHAR | 9.59% | 33 |  | <text: length min 6 / median 11 / max 25> |
| `u_time_resolution_team_assembled` | VARCHAR | 99.66% | 6,959 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround_provided_ind` | VARCHAR | 0.00% | 2 |  | <text: length min 4 / median 5 / max 5> |
| `u_workaround_provided_dtm` | VARCHAR | 99.57% | 9,153 |  | <text: length min 0 / median 0 / max 19> |
| `u_workaround` | VARCHAR | 99.57% | 5,440 |  | <text: length min 0 / median 0 / max 24506> |
| `u_steps_to_replicate` | VARCHAR | 99.98% | 206 |  | <text: length min 0 / median 0 / max 2344> |
| `resolution` | VARCHAR | 0.00% | 12 |  | <text: length min 11 / median 18 / max 28> |

Full table: `dict/archive__data_old__tickets.parquet.columns.csv`.

## Anything odd

- `impact`: 0.0% blank strings (not null)
- `urgency`: 0.0% blank strings (not null)
- `priority`: 0.0% blank strings (not null)
- `caller_id`: 0.0% blank strings (not null)
- `u_on_behalf_of`: 80.8% blank strings (not null)
- `assignment_group`: 0.0% blank strings (not null)
- `assigned_to`: 39.3% blank strings (not null)
- `cmdb_ci`: 57.9% blank strings (not null)
- `affected_application`: 68.6% blank strings (not null)
- `opened_by`: 22.8% blank strings (not null)
- `u_knowledge_id`: 26.4% blank strings (not null)
- `u_major_incident`: constant column (one distinct value, 0.0% null)
- `u_major_incident`: 100.0% blank strings (not null)
- `u_department_id`: 16.4% blank strings (not null)
- `u_department_street`: 17.1% blank strings (not null)
- `u_department_state`: 17.1% blank strings (not null)
- `u_department_zip`: 17.1% blank strings (not null)
- `u_department_city`: 17.1% blank strings (not null)
- `u_department_contact`: 34.2% blank strings (not null)
- `u_department_phone`: 17.1% blank strings (not null)
- `u_serial_number`: 76.3% blank strings (not null)
- `rfc`: 100.0% blank strings (not null)
- `caused_by`: 99.9% blank strings (not null)
- `parent_incident`: 97.9% blank strings (not null)
- `problem_id`: 93.8% blank strings (not null)
- `correlation_id`: 59.6% blank strings (not null)
- `u_issue_start`: 78.1% blank strings (not null)
- `u_mitigation_time`: 99.7% blank strings (not null)
- `business_impact`: 99.9% blank strings (not null)
- `business_service`: 100.0% blank strings (not null)
- `closed_at`: 13.3% blank strings (not null)
- `closed_by`: 17.1% blank strings (not null)
- `cmdb_ci_business_app`: constant column (one distinct value, 0.0% null)
- `cmdb_ci_business_app`: 100.0% blank strings (not null)
- `company`: 88.9% blank strings (not null)
- `hold_reason`: 99.2% blank strings (not null)
- `promoted_by`: 100.0% blank strings (not null)
- `promoted_on`: 100.0% blank strings (not null)
- `proposed_by`: 100.0% blank strings (not null)
- `proposed_on`: 100.0% blank strings (not null)
- `reopened_by`: 97.8% blank strings (not null)
- `reopened_time`: 97.8% blank strings (not null)
- `resolved_at`: 10.9% blank strings (not null)
- `resolved_by`: 28.0% blank strings (not null)
- `u_ext_supplier`: 98.7% blank strings (not null)
- `u_function_last_worked`: 99.3% blank strings (not null)
- `u_mi_manager`: 99.9% blank strings (not null)
- `u_mi_manager_group`: 99.9% blank strings (not null)
- `u_pending_reason`: constant column (one distinct value, 100.0% null)
- `u_record_producer`: 88.4% blank strings (not null)
- `u_request`: 99.3% blank strings (not null)
- `u_requested_item`: 99.3% blank strings (not null)
- `watch_list`: 96.1% blank strings (not null)
- `u_reconvene_start`: 100.0% blank strings (not null)
- `u_service_restored_time`: 79.6% blank strings (not null)
- `u_time_to_engage`: 99.8% blank strings (not null)
- `u_time_to_alert`: 99.5% blank strings (not null)
- `u_time_to_confirm`: 100.0% blank strings (not null)
- `u_time_to_mitigate`: 100.0% blank strings (not null)
- `correlation_display`: 99.0% blank strings (not null)
- `u_business_sign_off_poc`: constant column (one distinct value, 0.0% null)
- `u_business_sign_off_poc`: 100.0% blank strings (not null)
- `u_major_incident_completion_time`: 100.0% blank strings (not null)
- `u_time_to_escalate`: 100.0% blank strings (not null)
- `u_opened_from`: 91.3% blank strings (not null)
- `attached_knowledge`: all values empty (null)
- `additional_assignee_list`: 98.3% blank strings (not null)
- `group_list`: constant column (one distinct value, 0.0% null)
- `group_list`: 100.0% blank strings (not null)
- `user_input`: 100.0% blank strings (not null)
- `linked_host`: 57.4% blank strings (not null)
- `ci_host`: 57.9% blank strings (not null)
- `short_description`: 0.0% blank strings (not null)
- `description`: 5.1% blank strings (not null)
- `close_notes`: 12.4% blank strings (not null)
- `cause`: 95.9% blank strings (not null)
- `work_notes`: 7.1% blank strings (not null)
- `comments`: 6.4% blank strings (not null)
- `u_business_impact_statement`: 99.9% blank strings (not null)
- `u_callback_info`: 92.8% blank strings (not null)
- ... 16 more (see stats json)
- NOTE: source was loaded once into a temporary table (free-text columns excluded and replaced by one row hash) so that all statistics run on the full data without re-parsing the files; text columns are summarised in their own single scan

## Schema variation between files

All files have the same column names and types.
