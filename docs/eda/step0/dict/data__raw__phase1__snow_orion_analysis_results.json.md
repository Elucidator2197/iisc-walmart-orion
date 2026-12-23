# data__raw__phase1__snow_orion_analysis_results.json

- **Source id:** `data__raw__phase1__snow_orion_analysis_results.json`  | **zone:** raw_phase1  | **format:** JSON
- **Files:** 1 (total 2.28 MB); modified 2026-08-23 .. 2026-08-23
- **Location:** `data/raw/phase1`
- **Computed by:** `scripts/b2_profile_other.py` (Python json walk; key names, types and counts only; run 2026-10-27)

## What one document / row is

Top-level types over files: object: 1

## Files

| file | size MB | top-level type | items at top | arrays of objects (path: items) |
|---|---:|---|---:|---|
| snow_orion_analysis_results.json | 2.278 | object | 4 | `results[].orion.matches`: 5; `results[].orion.matches`: 5; `results[].orion.matches`: 1; `results[].orion.matches`: 5; `results[].orion.matches`: 2; `results[].orion.matches`: 1 |

## Key paths (union over files)

`[]` = array element. Types are counts of occurrences. Values are not shown.

| key path | occurrences | types | array length min..max | id-like name |
|---|---:|---|---|---|
| `<root>` | 1 | object:1 |  |  |
| `other_incidents` | 1 | list:1 | 0..0 |  |
| `query` | 1 | object:1 |  |  |
| `query.days` | 1 | int:1 |  |  |
| `query.states` | 1 | str:1 |  |  |
| `query.user` | 1 | str:1 |  | yes |
| `query.user_field` | 1 | str:1 |  | yes |
| `results` | 1 | list:1 | 200..200 |  |
| `results[]` | 200 | object:200 |  |  |
| `results[].device_name` | 200 | str:200 |  | yes |
| `results[].incident` | 200 | object:200 |  | yes |
| `results[].incident.additional_assignee_list` | 200 | str:200 |  | yes |
| `results[].incident.affected_application` | 200 | str:200 |  |  |
| `results[].incident.assigned_to` | 200 | str:200 |  | yes |
| `results[].incident.assignment_group` | 200 | str:200 |  |  |
| `results[].incident.attached_knowledge` | 200 | null:200 |  |  |
| `results[].incident.business_impact` | 200 | str:200 |  |  |
| `results[].incident.business_service` | 200 | str:200 |  |  |
| `results[].incident.caller_id` | 200 | str:200 |  | yes |
| `results[].incident.category` | 200 | str:200 |  |  |
| `results[].incident.cause` | 200 | str:200 |  |  |
| `results[].incident.caused_by` | 200 | str:200 |  |  |
| `results[].incident.close_code` | 200 | null:23, str:177 |  |  |
| `results[].incident.close_notes` | 200 | str:200 |  |  |
| `results[].incident.closed_at` | 200 | str:200 |  |  |
| `results[].incident.closed_by` | 200 | str:200 |  | yes |
| `results[].incident.cmdb_ci` | 200 | str:200 |  | yes |
| `results[].incident.cmdb_ci_business_app` | 200 | str:200 |  | yes |
| `results[].incident.comments` | 200 | str:200 |  |  |
| `results[].incident.company` | 200 | str:200 |  |  |
| `results[].incident.contact_type` | 200 | str:200 |  | yes |
| `results[].incident.correlation_display` | 200 | str:200 |  |  |
| `results[].incident.correlation_id` | 200 | str:200 |  |  |
| `results[].incident.description` | 200 | str:200 |  |  |
| `results[].incident.group_list` | 200 | str:200 |  | yes |
| `results[].incident.hold_reason` | 200 | str:200 |  |  |
| `results[].incident.impact` | 200 | str:200 |  |  |
| `results[].incident.major_incident_state` | 200 | null:200 |  | yes |
| `results[].incident.number` | 200 | str:200 |  | yes |
| `results[].incident.opened_at` | 200 | str:200 |  |  |
| `results[].incident.opened_by` | 200 | str:200 |  | yes |
| `results[].incident.parent_incident` | 200 | str:200 |  | yes |
| `results[].incident.priority` | 200 | str:200 |  |  |
| `results[].incident.problem_id` | 200 | str:200 |  |  |
| `results[].incident.promoted_by` | 200 | str:200 |  | yes |
| `results[].incident.promoted_on` | 200 | str:200 |  |  |
| `results[].incident.proposed_by` | 200 | str:200 |  | yes |
| `results[].incident.proposed_on` | 200 | str:200 |  |  |
| `results[].incident.record_url` | 200 | str:200 |  |  |
| `results[].incident.reopened_by` | 200 | str:200 |  | yes |
| `results[].incident.reopened_time` | 200 | str:200 |  |  |
| `results[].incident.resolved_at` | 200 | str:200 |  |  |
| `results[].incident.resolved_by` | 200 | str:200 |  | yes |
| `results[].incident.rfc` | 200 | str:200 |  |  |
| `results[].incident.short_description` | 200 | str:200 |  |  |
| `results[].incident.state` | 200 | str:200 |  |  |
| `results[].incident.subcategory` | 200 | null:126, str:74 |  |  |
| `results[].incident.sys_created_by` | 200 | str:200 |  | yes |
| `results[].incident.sys_created_on` | 200 | str:200 |  |  |
| `results[].incident.sys_id` | 200 | str:200 |  | yes |
| `results[].incident.sys_updated_by` | 200 | str:200 |  | yes |
| `results[].incident.sys_updated_on` | 200 | str:200 |  |  |
| `results[].incident.u_business_impact_statement` | 200 | str:200 |  |  |
| `results[].incident.u_business_sign_off_poc` | 200 | str:200 |  | yes |
| `results[].incident.u_callback_info` | 200 | str:200 |  |  |
| `results[].incident.u_ci_class_name` | 200 | str:200 |  | yes |
| `results[].incident.u_conference_info` | 200 | str:200 |  |  |
| `results[].incident.u_confidential` | 200 | str:200 |  |  |
| `results[].incident.u_corporate_impacting_incident` | 200 | str:200 |  | yes |
| `results[].incident.u_create_kb_article` | 200 | str:200 |  |  |
| `results[].incident.u_department_city` | 200 | str:200 |  |  |
| `results[].incident.u_department_contact` | 200 | str:200 |  | yes |
| `results[].incident.u_department_id` | 200 | str:200 |  |  |
| `results[].incident.u_department_phone` | 200 | str:200 |  | yes |
| `results[].incident.u_department_state` | 200 | str:200 |  |  |
| `results[].incident.u_department_street` | 200 | str:200 |  |  |
| `results[].incident.u_department_zip` | 200 | str:200 |  |  |
| `results[].incident.u_ext_supplier` | 200 | str:200 |  |  |
| `results[].incident.u_ext_supplier_rltd` | 200 | str:200 |  |  |
| `results[].incident.u_function_impact_type` | 200 | null:200 |  |  |
| `results[].incident.u_function_last_worked` | 200 | str:200 |  |  |
| `results[].incident.u_issue_start` | 200 | str:200 |  |  |
| `results[].incident.u_knowledge_id` | 200 | str:200 |  |  |
| `results[].incident.u_major_incident` | 200 | str:200 |  | yes |
| `results[].incident.u_major_incident_completion_time` | 200 | str:200 |  | yes |
| `results[].incident.u_mi_manager` | 200 | str:200 |  | yes |
| `results[].incident.u_mi_manager_group` | 200 | str:200 |  | yes |
| `results[].incident.u_mim_notes` | 200 | str:200 |  |  |
| `results[].incident.u_mitigation_time` | 200 | str:200 |  |  |
| `results[].incident.u_on_behalf_of` | 200 | str:200 |  | yes |
| `results[].incident.u_opened_from` | 200 | str:200 |  |  |
| `results[].incident.u_pending_reason` | 200 | null:200 |  |  |
| `results[].incident.u_possible_root_cause` | 200 | str:200 |  |  |
| `results[].incident.u_reconvene_approved` | 200 | str:200 |  |  |
| `results[].incident.u_reconvene_requested` | 200 | str:200 |  |  |
| `results[].incident.u_reconvene_start` | 200 | str:200 |  |  |
| `results[].incident.u_record_producer` | 200 | str:200 |  |  |
| `results[].incident.u_request` | 200 | str:200 |  |  |
| `results[].incident.u_requested_item` | 200 | str:200 |  |  |
| `results[].incident.u_resolution_type` | 200 | null:24, str:176 |  |  |
| `results[].incident.u_serial_number` | 200 | str:200 |  | yes |
| `results[].incident.u_service_restored_time` | 200 | str:200 |  |  |
| `results[].incident.u_steps_to_replicate` | 200 | str:200 |  |  |
| `results[].incident.u_time_resolution_team_assembled` | 200 | str:200 |  |  |
| `results[].incident.u_time_to_alert` | 200 | str:200 |  |  |
| `results[].incident.u_time_to_confirm` | 200 | str:200 |  |  |
| `results[].incident.u_time_to_engage` | 200 | str:200 |  |  |
| `results[].incident.u_time_to_escalate` | 200 | str:200 |  |  |
| `results[].incident.u_time_to_mitigate` | 200 | str:200 |  |  |
| `results[].incident.u_workaround` | 200 | str:200 |  |  |
| `results[].incident.u_workaround_provided_dtm` | 200 | str:200 |  |  |
| `results[].incident.u_workaround_provided_ind` | 200 | str:200 |  |  |
| `results[].incident.urgency` | 200 | str:200 |  |  |
| `results[].incident.user_input` | 200 | str:200 |  | yes |
| `results[].incident.watch_list` | 200 | str:200 |  | yes |
| `results[].incident.work_notes` | 200 | str:200 |  |  |
| `results[].orion` | 200 | object:200 |  |  |
| `results[].orion.device_count` | 71 | int:71 |  | yes |
| `results[].orion.diagnosis` | 121 | object:121 |  |  |
| `results[].orion.diagnosis.crashes` | 121 | list:121 | 0..0 |  |
| `results[].orion.diagnosis.device_detail` | 121 | list:121 | 0..9 | yes |
| `results[].orion.diagnosis.device_detail[]` | 672 | object:672 |  | yes |
| `results[].orion.diagnosis.events` | 121 | list:121 | 0..42 |  |
| `results[].orion.diagnosis.events[]` | 1,573 | object:1,573 |  |  |
| `results[].orion.diagnosis.perf_issues` | 121 | list:121 | 0..41 |  |
| `results[].orion.diagnosis.perf_issues[]` | 761 | object:761 |  |  |
| `results[].orion.diagnosis.window` | 121 | str:121 |  |  |
| `results[].orion.found` | 200 | bool:200 |  |  |
| `results[].orion.matches` | 192 | list:192 | 1..5 |  |
| `results[].orion.matches[]` | 537 | object:537 |  |  |
| `results[].orion.matches[].computer_name` | 537 | str:537 |  | yes |
| `results[].orion.matches[].day_count` | 537 | int:537 |  |  |
| `results[].orion.matches[].first_seen` | 537 | str:537 |  |  |
| `results[].orion.matches[].last_seen` | 537 | str:537 |  |  |
| `results[].orion.matches[].model` | 537 | str:537 |  |  |
| `results[].orion.matches[].os` | 182 | str:182 |  |  |
| `results[].orion.matches[].serial_number` | 182 | str:182 |  | yes |
| `results[].orion.strategy` | 200 | str:192, null:8 |  |  |
| `results[].strategy` | 200 | str:200 |  |  |
| `summary` | 1 | object:1 |  |  |
| `summary.device_incidents` | 1 | int:1 |  | yes |
| `summary.orion_matched` | 1 | int:1 |  |  |
| `summary.other_incidents` | 1 | int:1 |  |  |
| `summary.total_fetched` | 1 | int:1 |  |  |

## Anything odd

- `results[].incident.major_incident_state`: always null
- `results[].incident.u_pending_reason`: always null
- `results[].incident.attached_knowledge`: always null
- `results[].incident.u_function_impact_type`: always null
