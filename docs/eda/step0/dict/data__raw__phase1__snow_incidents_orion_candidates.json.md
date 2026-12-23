# data__raw__phase1__snow_incidents_orion_candidates.json

- **Source id:** `data__raw__phase1__snow_incidents_orion_candidates.json`  | **zone:** raw_phase1  | **format:** JSON
- **Files:** 1 (total 57.58 MB); modified 2026-08-31 .. 2026-08-31
- **Location:** `data/raw/phase1`
- **Computed by:** `scripts/b2_profile_other.py` (Python json walk; key names, types and counts only; run 2026-10-27)

## What one document / row is

Top-level types over files: object: 1

## Files

| file | size MB | top-level type | items at top | arrays of objects (path: items) |
|---|---:|---|---:|---|
| snow_incidents_orion_candidates.json | 57.584 | object | 3 | `incidents`: 14,057 |

## Key paths (union over files)

`[]` = array element. Types are counts of occurrences. Values are not shown.

| key path | occurrences | types | array length min..max | id-like name |
|---|---:|---|---|---|
| `<root>` | 1 | object:1 |  |  |
| `fetched` | 1 | int:1 |  |  |
| `incidents` | 1 | list:1 | 14057..14057 |  |
| `incidents[]` | 300 | object:300 |  |  |
| `incidents[].additional_assignee_list` | 300 | str:300 |  | yes |
| `incidents[].affected_application` | 300 | str:300 |  |  |
| `incidents[].assigned_to` | 300 | str:300 |  | yes |
| `incidents[].assignment_group` | 300 | str:300 |  |  |
| `incidents[].attached_knowledge` | 300 | null:300 |  |  |
| `incidents[].business_impact` | 300 | str:300 |  |  |
| `incidents[].business_service` | 300 | str:300 |  |  |
| `incidents[].caller_id` | 300 | str:300 |  | yes |
| `incidents[].category` | 300 | str:300 |  |  |
| `incidents[].cause` | 300 | str:300 |  |  |
| `incidents[].caused_by` | 300 | str:300 |  |  |
| `incidents[].close_code` | 300 | null:12, str:288 |  |  |
| `incidents[].close_notes` | 300 | str:300 |  |  |
| `incidents[].closed_at` | 300 | str:300 |  |  |
| `incidents[].closed_by` | 300 | str:300 |  | yes |
| `incidents[].cmdb_ci` | 300 | str:300 |  | yes |
| `incidents[].cmdb_ci_business_app` | 300 | str:300 |  | yes |
| `incidents[].comments` | 300 | str:300 |  |  |
| `incidents[].company` | 300 | str:300 |  |  |
| `incidents[].contact_type` | 300 | str:300 |  | yes |
| `incidents[].correlation_display` | 300 | str:300 |  |  |
| `incidents[].correlation_id` | 300 | str:300 |  |  |
| `incidents[].description` | 300 | str:300 |  |  |
| `incidents[].group_list` | 300 | str:300 |  | yes |
| `incidents[].hold_reason` | 300 | str:300 |  |  |
| `incidents[].impact` | 300 | str:300 |  |  |
| `incidents[].major_incident_state` | 300 | null:300 |  | yes |
| `incidents[].number` | 300 | str:300 |  | yes |
| `incidents[].opened_at` | 300 | str:300 |  |  |
| `incidents[].opened_by` | 300 | str:300 |  | yes |
| `incidents[].parent_incident` | 300 | str:300 |  | yes |
| `incidents[].priority` | 300 | str:300 |  |  |
| `incidents[].problem_id` | 300 | str:300 |  |  |
| `incidents[].promoted_by` | 300 | str:300 |  | yes |
| `incidents[].promoted_on` | 300 | str:300 |  |  |
| `incidents[].proposed_by` | 300 | str:300 |  | yes |
| `incidents[].proposed_on` | 300 | str:300 |  |  |
| `incidents[].record_url` | 300 | str:300 |  |  |
| `incidents[].reopened_by` | 300 | str:300 |  | yes |
| `incidents[].reopened_time` | 300 | str:300 |  |  |
| `incidents[].resolved_at` | 300 | str:300 |  |  |
| `incidents[].resolved_by` | 300 | str:300 |  | yes |
| `incidents[].rfc` | 300 | str:300 |  |  |
| `incidents[].short_description` | 300 | str:300 |  |  |
| `incidents[].state` | 300 | str:300 |  |  |
| `incidents[].subcategory` | 300 | null:159, str:141 |  |  |
| `incidents[].sys_created_by` | 300 | str:300 |  | yes |
| `incidents[].sys_created_on` | 300 | str:300 |  |  |
| `incidents[].sys_id` | 300 | str:300 |  | yes |
| `incidents[].sys_updated_by` | 300 | str:300 |  | yes |
| `incidents[].sys_updated_on` | 300 | str:300 |  |  |
| `incidents[].u_business_impact_statement` | 300 | str:300 |  |  |
| `incidents[].u_business_sign_off_poc` | 300 | str:300 |  | yes |
| `incidents[].u_callback_info` | 300 | str:300 |  |  |
| `incidents[].u_ci_class_name` | 300 | str:300 |  | yes |
| `incidents[].u_conference_info` | 300 | str:300 |  |  |
| `incidents[].u_confidential` | 300 | str:300 |  |  |
| `incidents[].u_corporate_impacting_incident` | 300 | str:300 |  | yes |
| `incidents[].u_create_kb_article` | 300 | str:300 |  |  |
| `incidents[].u_department_city` | 300 | str:300 |  |  |
| `incidents[].u_department_contact` | 300 | str:300 |  | yes |
| `incidents[].u_department_id` | 300 | str:300 |  |  |
| `incidents[].u_department_phone` | 300 | str:300 |  | yes |
| `incidents[].u_department_state` | 300 | str:300 |  |  |
| `incidents[].u_department_street` | 300 | str:300 |  |  |
| `incidents[].u_department_zip` | 300 | str:300 |  |  |
| `incidents[].u_ext_supplier` | 300 | str:300 |  |  |
| `incidents[].u_ext_supplier_rltd` | 300 | str:300 |  |  |
| `incidents[].u_function_impact_type` | 300 | null:300 |  |  |
| `incidents[].u_function_last_worked` | 300 | str:300 |  |  |
| `incidents[].u_issue_start` | 300 | str:300 |  |  |
| `incidents[].u_knowledge_id` | 300 | str:300 |  |  |
| `incidents[].u_major_incident` | 300 | str:300 |  | yes |
| `incidents[].u_major_incident_completion_time` | 300 | str:300 |  | yes |
| `incidents[].u_mi_manager` | 300 | str:300 |  | yes |
| `incidents[].u_mi_manager_group` | 300 | str:300 |  | yes |
| `incidents[].u_mim_notes` | 300 | str:300 |  |  |
| `incidents[].u_mitigation_time` | 300 | str:300 |  |  |
| `incidents[].u_on_behalf_of` | 300 | str:300 |  | yes |
| `incidents[].u_opened_from` | 300 | str:300 |  |  |
| `incidents[].u_pending_reason` | 300 | null:300 |  |  |
| `incidents[].u_possible_root_cause` | 300 | str:300 |  |  |
| `incidents[].u_reconvene_approved` | 300 | str:300 |  |  |
| `incidents[].u_reconvene_requested` | 300 | str:300 |  |  |
| `incidents[].u_reconvene_start` | 300 | str:300 |  |  |
| `incidents[].u_record_producer` | 300 | str:300 |  |  |
| `incidents[].u_request` | 300 | str:300 |  |  |
| `incidents[].u_requested_item` | 300 | str:300 |  |  |
| `incidents[].u_resolution_type` | 300 | null:12, str:288 |  |  |
| `incidents[].u_serial_number` | 300 | str:300 |  | yes |
| `incidents[].u_service_restored_time` | 300 | str:300 |  |  |
| `incidents[].u_steps_to_replicate` | 300 | str:300 |  |  |
| `incidents[].u_time_resolution_team_assembled` | 300 | str:300 |  |  |
| `incidents[].u_time_to_alert` | 300 | str:300 |  |  |
| `incidents[].u_time_to_confirm` | 300 | str:300 |  |  |
| `incidents[].u_time_to_engage` | 300 | str:300 |  |  |
| `incidents[].u_time_to_escalate` | 300 | str:300 |  |  |
| `incidents[].u_time_to_mitigate` | 300 | str:300 |  |  |
| `incidents[].u_workaround` | 300 | str:300 |  |  |
| `incidents[].u_workaround_provided_dtm` | 300 | str:300 |  |  |
| `incidents[].u_workaround_provided_ind` | 300 | str:300 |  |  |
| `incidents[].urgency` | 300 | str:300 |  |  |
| `incidents[].user_input` | 300 | str:300 |  | yes |
| `incidents[].watch_list` | 300 | str:300 |  | yes |
| `incidents[].work_notes` | 300 | str:300 |  |  |
| `total_available` | 1 | int:1 |  |  |

## Anything odd

- `incidents[].major_incident_state`: always null
- `incidents[].u_pending_reason`: always null
- `incidents[].attached_knowledge`: always null
- `incidents[].u_function_impact_type`: always null
- NOTE: table profile of array `incidents` failed: ReadError: IOException: IO Error: Could not read from file "<project>/data/raw/phase1/snow_incidents_orion_candidates.json": Invalid argument  LINE 1: ....json' AS __file FROM (SELECT unnest("incidents") AS r FROM read_json('<project>/data...   
