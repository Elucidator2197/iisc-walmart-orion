# Source Catalog
Dataset: `wmt-ebs-ade-prod.data_oasis_orion_raw_vw`
Generated: 2026-10-24 16:44:10

## Tables (28)

| Table | Rows | Min Date | Max Date |
|-------|------|----------|----------|
| application_crash_daily_log | 139,734,258 | 2025-09-08 | 2026-10-23 |
| application_performance_daily_summary | 2,815,677,368 | 2025-09-08 | 2026-10-23 |
| battery_daily_detail | 140,371,949 | 2025-09-08 | 2026-10-23 |
| device_daily_detail | 140,360,810 | 2025-09-08 | 2026-10-23 |
| device_disk_latency_daily_detail | 107,933,600 | 2026-08-12 | 2026-10-23 |
| device_driver_errors_daily_detail | 151,833,996 | 2025-09-23 | 2026-10-23 |
| device_drivers_daily_detail | 5,190,858,094 | 2025-09-23 | 2026-10-23 |
| device_performance_category_daily_detail | 3,178,154,170 | 2025-09-08 | 2026-10-23 |
| device_performance_daily_summary | 140,370,391 | 2025-09-08 | 2026-10-23 |
| device_performance_event_daily_summary | 239,067,542 | 2025-09-08 | 2026-10-23 |
| dhcp_interface_daily_detail | 134,604,651 | 2025-09-08 | 2026-10-23 |
| event_details_daily_log | 5,414,491,042 | 2026-02-05 | 2026-10-23 |
| gpu_utilization_daily_detail | 60,362,208 | 2026-04-16 | 2026-10-23 |
| hygiene_checks_daily_summary | 360,964,457 | 2025-09-23 | 2026-10-23 |
| installed_application_daily_detail | 23,050,935,543 | 2025-09-08 | 2026-10-23 |
| intune_mdm_certificate_status_daily_detail | 3,043,277 | 2026-10-14 | 2026-10-23 |
| network_adapter_daily_detail | 534,532,593 | 2025-09-08 | 2026-10-23 |
| remediation_action_log | N/A |  |  |
| slowness_predictions_daily | 2,386,344 | 2026-09-09 | 2026-10-23 |
| slowness_tanium_targets_daily | 391,078 | 2026-09-13 | 2026-10-23 |
| stability_predictions_daily | 1,194,057 | 2026-09-09 | 2026-10-23 |
| stability_tanium_targets_daily | 271,029 | 2026-09-13 | 2026-10-23 |
| storage_predictions_daily | 3,868,392 | 2026-07-30 | 2026-10-23 |
| system_events_daily_log | 13,919,053,806 | 2026-03-23 | 2026-10-23 |
| tanium_targets_daily | 142,873 | 2026-08-03 | 2026-10-23 |
| top_process_metric_daily_detail | 425,092,029 | 2026-02-05 | 2026-10-23 |
| user_profile_daily_detail | 29,800,553 | 2026-10-14 | 2026-10-23 |
| wireless_network_daily_detail | 125,574,300 | 2025-09-08 | 2026-10-23 |

## Columns (380)

See `source_catalog.csv` for the full column inventory with fill rates and distinct counts.

### application_crash_daily_log

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,431 |
| 2 | computer_id | STRING | 100% | 9,437 |
| 3 | process_name | STRING | 100% | 438 |
| 4 | application_version | STRING | 67% | 329 |
| 5 | crash_count | STRING | 67% | 211 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 2 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 2 |

### application_performance_daily_summary

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 5,316 |
| 2 | computer_id | STRING | 100% | 5,359 |
| 3 | application_name | STRING | 100% | 5 |
| 4 | metric_name | STRING | 100% | 3 |
| 5 | metric_value | STRING | 100% | 3 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### battery_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,972 |
| 2 | computer_id | STRING | 100% | 10,000 |
| 3 | battery_model | STRING | 99% | 1 |
| 4 | designed_capacity_mwh | STRING | 0% | 1 |
| 5 | current_full_charge_capacity_mwh | STRING | 0% | 1 |
| 6 | capacity_remaining | STRING | 0% | 1 |
| 7 | battery_cycle_count | STRING | 0% | 1 |
| 8 | load_date | STRING | 100% | 1 |
| 9 | dataproc_processed_ts | TIMESTAMP | 100% | 2 |
| 10 | tanium_collected_ts | TIMESTAMP | 100% | 2 |
| 11 | battery_condition | STRING | 100% | 5 |

### device_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,999 |
| 2 | computer_id | STRING | 100% | 10,000 |
| 3 | device_ipv4_address | STRING | 100% | 9,262 |
| 4 | operating_system | STRING | 100% | 10 |
| 5 | os_version | STRING | 100% | 3 |
| 6 | chassis_type | STRING | 100% | 12 |
| 7 | is_virtual | STRING | 100% | 3 |
| 8 | serial_number | STRING | 100% | 9,908 |
| 9 | model | STRING | 100% | 45 |
| 10 | manufacturer | STRING | 100% | 6 |
| 11 | cpu | STRING | 100% | 13 |
| 12 | ram_gb | STRING | 100% | 75 |
| 13 | network_dns_server | STRING | 100% | 2,303 |
| 14 | network_gateway | STRING | 100% | 2,449 |
| 15 | device_last_online_ts | STRING | 100% | 1,539 |
| 16 | device_last_reboot_ts | STRING | 100% | 9,966 |
| 17 | reboot_required | STRING | 100% | 29 |
| 18 | device_uptime_days | STRING | 100% | 100 |
| 19 | disk_total_space_gb | STRING | 100% | 66 |
| 20 | disk_free_space_gb | STRING | 100% | 561 |
| 21 | disk_used_percent | STRING | 100% | 142 |
| 22 | last_logged_in_user | STRING | 100% | 9,588 |
| 23 | domain | STRING | 100% | 18 |
| 24 | os_install_date | STRING | 100% | 1,258 |
| 25 | bios_version | STRING | 100% | 222 |
| 26 | load_date | STRING | 100% | 1 |
| 27 | dataproc_processed_ts | TIMESTAMP | 100% | 2 |
| 28 | tanium_collected_ts | TIMESTAMP | 100% | 2 |
| 29 | ad_primary_user | STRING | 100% | 9,544 |
| 30 | cpu_architecture | STRING | 100% | 4 |
| 31 | custom_tags | STRING | 100% | 2,108 |
| 32 | os_release_id | STRING | 0% | 0 |
| 33 | provisioning_method | STRING | 0% | 0 |
| 34 | operating_system_build_number | STRING | 0% | 0 |
| 35 | device_first_seen_ts | STRING | 0% | 0 |
| 36 | win11_tpm_compatible | STRING | 0% | 0 |
| 37 | primary_disk_total_space_gb | STRING | 0% | 0 |
| 38 | win11_secure_boot_compatible | STRING | 0% | 0 |
| 39 | country | STRING | 0% | 0 |
| 40 | fqdn | STRING | 0% | 0 |
| 41 | os_available_ram_gb | STRING | 0% | 0 |
| 42 | device_role_type | STRING | 0% | 0 |
| 43 | provisioning_role | STRING | 0% | 0 |
| 44 | primary_disk_free_space_gb | STRING | 0% | 0 |
| 45 | win11_processor_compatible | STRING | 0% | 0 |
| 46 | bios_release_date | STRING | 0% | 0 |
| 47 | win11_memory_compatible | STRING | 0% | 0 |
| 48 | last_managed_reboot_triggered_ts | STRING | 0% | 0 |
| 49 | cpu_total_cores | STRING | 0% | 0 |
| 50 | ram_slots_unused | STRING | 0% | 0 |
| 51 | cpu_speed | STRING | 0% | 0 |
| 52 | cpu_logical_processors | STRING | 0% | 0 |
| 53 | ram_max_capacity_gb | STRING | 0% | 0 |
| 54 | ram_slots_used | STRING | 0% | 0 |
| 55 | cpu_system_type | STRING | 0% | 0 |
| 56 | action_lock_status | STRING | 0% | 0 |
| 57 | cpu_physical_processors | STRING | 0% | 0 |
| 58 | hardware_model | STRING | 0% | 0 |
| 59 | managed_by | STRING | 0% | 0 |
| 60 | tpm_ready | STRING | 0% | 0 |
| 61 | tpm_activated | STRING | 0% | 0 |
| 62 | secure_boot_certificate_status | STRING | 0% | 0 |
| 63 | tpm_enabled | STRING | 0% | 0 |
| 64 | tpm_owned | STRING | 0% | 0 |
| 65 | tpm_version | STRING | 0% | 0 |
| 66 | tpm_present | STRING | 0% | 0 |

### device_disk_latency_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,533 |
| 2 | computer_id | STRING | 100% | 9,553 |
| 3 | disk | STRING | 100% | 12 |
| 4 | metric_type | STRING | 100% | 1 |
| 5 | latency_ms | STRING | 98% | 8 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### device_driver_errors_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 10,000 |
| 2 | computer_id | STRING | 100% | 10,000 |
| 3 | driver_error_name | STRING | 100% | 22 |
| 4 | driver_id | STRING | 98% | 2 |
| 5 | config_manager_error_code | STRING | 0% | 1 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### device_drivers_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 258 |
| 2 | computer_id | STRING | 100% | 258 |
| 3 | driver_class | STRING | 83% | 35 |
| 4 | driver_name | STRING | 83% | 570 |
| 5 | driver_date | STRING | 83% | 624 |
| 6 | driver_provider | STRING | 83% | 77 |
| 7 | driver_version | STRING | 100% | 810 |
| 8 | hardware_id | STRING | 83% | 1,356 |
| 9 | driver_id | STRING | 100% | 2,574 |
| 10 | load_date | STRING | 100% | 1 |
| 11 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 12 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### device_performance_category_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,977 |
| 2 | computer_id | STRING | 100% | 9,986 |
| 3 | performance_key | STRING | 100% | 14 |
| 4 | performance_value | STRING | 93% | 18 |
| 5 | health_status | STRING | 93% | 3 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 2 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 2 |

### device_performance_daily_summary

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,946 |
| 2 | computer_id | STRING | 100% | 10,000 |
| 3 | performance_overall_score | STRING | 100% | 2 |
| 4 | load_date | STRING | 100% | 1 |
| 5 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 6 | tanium_collected_ts | TIMESTAMP | 100% | 1 |
| 7 | avg_memory_utilization | STRING | 0% | 0 |
| 8 | avg_cpu_kernel_utilization | STRING | 0% | 0 |
| 9 | avg_cpu_utilization | STRING | 0% | 0 |
| 10 | memory_pressure_sample_count | STRING | 0% | 0 |
| 11 | memory_pressure_avg | STRING | 0% | 0 |
| 12 | memory_pressure_min | STRING | 0% | 0 |
| 13 | memory_pressure_max | STRING | 0% | 0 |
| 14 | memory_pressure_lookback_hours | STRING | 0% | 0 |
| 15 | max_cpu_queue_length | STRING | 0% | 0 |
| 16 | max_cpu_kernel_utilization | STRING | 0% | 0 |
| 17 | avg_cpu_queue_length | STRING | 0% | 0 |
| 18 | avg_cpu_interrupt | STRING | 0% | 0 |
| 19 | max_cpu_interrupt | STRING | 0% | 0 |
| 20 | avg_cpu_dpc | STRING | 0% | 0 |
| 21 | max_cpu_utilization | STRING | 0% | 0 |

### device_performance_event_daily_summary

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,912 |
| 2 | computer_id | STRING | 100% | 9,966 |
| 3 | event_category | STRING | 100% | 38 |
| 4 | event_match_count | STRING | 66% | 2 |
| 5 | load_date | STRING | 100% | 1 |
| 6 | dataproc_processed_ts | TIMESTAMP | 100% | 2 |
| 7 | tanium_collected_ts | TIMESTAMP | 100% | 2 |

### dhcp_interface_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,847 |
| 2 | computer_id | STRING | 100% | 9,847 |
| 3 | interface_alias | STRING | 97% | 16 |
| 4 | ip_address | STRING | 97% | 9,616 |
| 5 | dhcp_lease_expiration_ts | STRING | 97% | 9,316 |
| 6 | dhcp_server | STRING | 100% | 783 |
| 7 | load_date | STRING | 100% | 1 |
| 8 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 9 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### event_details_daily_log

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 5,703 |
| 2 | computer_id | STRING | 100% | 5,742 |
| 3 | event_category | STRING | 86% | 45 |
| 4 | event_evidence | STRING | 85% | 6,698 |
| 5 | start_time_utc | STRING | 85% | 8,145 |
| 6 | end_time_utc | STRING | 85% | 8,144 |
| 7 | load_date | STRING | 100% | 1 |
| 8 | dataproc_processed_ts | TIMESTAMP | 100% | 2 |
| 9 | tanium_collected_ts | TIMESTAMP | 100% | 2 |

### gpu_utilization_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,648 |
| 2 | computer_id | STRING | 100% | 9,653 |
| 3 | gpu_index | STRING | 100% | 28 |
| 4 | gpu_name | STRING | 51% | 24 |
| 5 | avg_utilization | STRING | 51% | 1,275 |
| 6 | min_utilization | STRING | 51% | 460 |
| 7 | max_utilization | STRING | 51% | 1,998 |
| 8 | sample_count | STRING | 51% | 51 |
| 9 | time_period_start | STRING | 51% | 3,916 |
| 10 | time_period_end | STRING | 51% | 3,874 |
| 11 | load_date | STRING | 100% | 1 |
| 12 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 13 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### hygiene_checks_daily_summary

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 7,641 |
| 2 | computer_id | STRING | 100% | 7,697 |
| 3 | check_type | STRING | 100% | 3 |
| 4 | status | STRING | 100% | 18 |
| 5 | status_message | STRING | 95% | 4 |
| 6 | additional_data | STRING | 28% | 40 |
| 7 | load_date | STRING | 100% | 1 |
| 8 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 9 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### installed_application_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 207 |
| 2 | computer_id | STRING | 100% | 207 |
| 3 | application_name | STRING | 100% | 403 |
| 4 | application_version | STRING | 100% | 397 |
| 5 | load_date | STRING | 100% | 1 |
| 6 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 7 | tanium_collected_ts | TIMESTAMP | 100% | 1 |
| 8 | application_vendor | STRING | 0% | 0 |

### intune_mdm_certificate_status_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,991 |
| 2 | computer_id | STRING | 100% | 9,998 |
| 3 | status | STRING | 0% | 0 |
| 4 | store_location | STRING | 0% | 0 |
| 5 | store_name | STRING | 0% | 0 |
| 6 | cert_user | STRING | 0% | 0 |
| 7 | subject | STRING | 0% | 0 |
| 8 | issuer | STRING | 0% | 0 |
| 9 | thumbprint | STRING | 0% | 0 |
| 10 | not_before | STRING | 0% | 0 |
| 11 | not_after | STRING | 0% | 0 |
| 12 | days_remaining | STRING | 0% | 0 |
| 13 | has_private_key | STRING | 0% | 0 |
| 14 | load_date | STRING | 100% | 1 |
| 15 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 16 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### network_adapter_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,370 |
| 2 | computer_id | STRING | 100% | 9,590 |
| 3 | adapter_name | STRING | 100% | 140 |
| 4 | adapter_manufacturer | STRING | 73% | 30 |
| 5 | adapter_type | STRING | 73% | 4 |
| 6 | mac_address | STRING | 73% | 6,923 |
| 7 | adapter_speed | STRING | 73% | 202 |
| 8 | network_connection_id | STRING | 73% | 112 |
| 9 | load_date | STRING | 100% | 1 |
| 10 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 11 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### remediation_action_log

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | load_date | DATE | 100% | 54 |
| 2 | run_date | DATE | 100% | 33 |
| 3 | action | STRING | 100% | 5 |
| 4 | action_version | STRING | 99% | 3 |
| 5 | model_version | STRING | 100% | 1 |
| 6 | computer_id | STRING | 100% | 5,541 |
| 7 | computer_name | STRING | 100% | 5,587 |
| 8 | serial_number | STRING | 100% | 5,425 |
| 9 | os | STRING | 97% | 2 |
| 10 | target_key | STRING | 100% | 1 |
| 11 | remediation_tag | STRING | 100% | 3 |
| 12 | dispatched_ts | TIMESTAMP | 99% | 9,490 |
| 13 | completed_ts | TIMESTAMP | 99% | 9,781 |
| 14 | status | STRING | 100% | 5 |
| 15 | retry_count | INT64 | 100% | 2 |
| 16 | disk_total_gb_before | FLOAT64 | 96% | 281 |
| 17 | disk_free_gb_before | FLOAT64 | 96% | 3,325 |
| 18 | disk_total_gb_after | FLOAT64 | 96% | 281 |
| 19 | disk_free_gb_after | FLOAT64 | 96% | 3,740 |
| 20 | freed_mb | FLOAT64 | 96% | 7,008 |
| 21 | precondition_detail | STRING | 96% | 6,662 |
| 22 | error | STRING | 1% | 7 |
| 23 | user_context | STRING | 96% | 176 |
| 24 | user_profile_resolved | BOOL | 96% | 2 |
| 25 | cleanup_error_count | INT64 | 96% | 437 |
| 26 | target_results | STRING | 96% | 5,586 |
| 27 | raw_result | STRING | 100% | 9,842 |

### slowness_predictions_daily

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_id | STRING | 100% | 10,000 |
| 2 | computer_name | STRING | 85% | 8,437 |
| 3 | serial_number | STRING | 85% | 8,454 |
| 4 | domain | STRING | 85% | 8 |
| 5 | model | STRING | 100% | 1 |
| 6 | prediction_date | DATE | 100% | 1 |
| 7 | risk_level | STRING | 100% | 1 |
| 8 | risk_score | FLOAT64 | 100% | 9,872 |
| 9 | risk_reasons | STRING | 100% | 9,910 |
| 10 | first_flagged_date | DATE | 100% | 1 |
| 11 | days_in_current_state | INT64 | 100% | 1 |
| 12 | is_newly_flagged | BOOL | 100% | 1 |
| 13 | context_json | STRING | 100% | 9,999 |
| 14 | source_data_date | DATE | 100% | 1 |
| 15 | data_is_stale | BOOL | 100% | 1 |
| 16 | total_scored | INT64 | 100% | 1 |
| 17 | flag_rate | FLOAT64 | 100% | 1 |
| 18 | load_date | DATE | 100% | 1 |

### slowness_tanium_targets_daily

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | target_id | STRING | 100% | 9,054 |
| 2 | serial_number | STRING | 100% | 9,052 |
| 3 | computer_name | STRING | 100% | 9,041 |
| 4 | tag_1 | STRING | 100% | 2 |
| 5 | tag_count | INT64 | 100% | 1 |
| 6 | load_date | DATE | 100% | 2 |

### stability_predictions_daily

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_id | STRING | 100% | 10,000 |
| 2 | computer_name | STRING | 99% | 9,946 |
| 3 | serial_number | STRING | 99% | 9,944 |
| 4 | domain | STRING | 99% | 14 |
| 5 | model | STRING | 100% | 1 |
| 6 | prediction_date | DATE | 100% | 1 |
| 7 | risk_level | STRING | 100% | 1 |
| 8 | risk_score | FLOAT64 | 100% | 8 |
| 9 | risk_reasons | STRING | 100% | 124 |
| 10 | first_flagged_date | DATE | 100% | 44 |
| 11 | days_in_current_state | INT64 | 100% | 44 |
| 12 | is_newly_flagged | BOOL | 100% | 2 |
| 13 | context_json | STRING | 100% | 10,000 |
| 14 | source_data_date | DATE | 100% | 1 |
| 15 | data_is_stale | BOOL | 100% | 1 |
| 16 | total_scored | INT64 | 100% | 1 |
| 17 | flag_rate | FLOAT64 | 100% | 1 |
| 18 | load_date | DATE | 100% | 1 |

### stability_tanium_targets_daily

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | target_id | STRING | 100% | 7,913 |
| 2 | serial_number | STRING | 100% | 7,912 |
| 3 | computer_name | STRING | 100% | 7,912 |
| 4 | tag_1 | STRING | 100% | 1 |
| 5 | tag_count | INT64 | 100% | 1 |
| 6 | load_date | DATE | 100% | 2 |

### storage_predictions_daily

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_id | STRING | 100% | 10,000 |
| 2 | computer_name | STRING | 100% | 9,982 |
| 3 | serial_number | STRING | 100% | 9,976 |
| 4 | domain | STRING | 100% | 20 |
| 5 | prediction_date | DATE | 100% | 1 |
| 6 | storage_risk_level | STRING | 100% | 1 |
| 7 | overall_severity | STRING | 100% | 3 |
| 8 | storage_reasons | STRING | 100% | 2,270 |
| 9 | first_flagged_date | DATE | 100% | 12 |
| 10 | days_in_current_state | INT64 | 100% | 12 |
| 11 | is_newly_flagged | BOOL | 100% | 2 |
| 12 | flag_disk_low | BOOL | 100% | 2 |
| 13 | flag_smart_failure | BOOL | 100% | 2 |
| 14 | flag_disk_capacity_event | BOOL | 100% | 2 |
| 15 | flag_disk_latency | BOOL | 100% | 2 |
| 16 | flag_slow_boot | BOOL | 100% | 2 |
| 17 | flag_disk_decline | BOOL | 100% | 2 |
| 18 | disk_low_worsening | BOOL | 100% | 2 |
| 19 | cross_stability_signal | BOOL | 100% | 2 |
| 20 | disk_severity | STRING | 13% | 3 |
| 21 | smart_severity | STRING | 5% | 1 |
| 22 | disk_free_gb | FLOAT64 | 100% | 567 |
| 23 | disk_delta_7d | FLOAT64 | 97% | 237 |
| 24 | smart_days_in_window | INT64 | 92% | 12 |
| 25 | smart_first_seen_in_window | DATE | 5% | 12 |
| 26 | diskcap_event_count_7d | INT64 | 100% | 207 |
| 27 | disklat_event_count_7d | INT64 | 100% | 107 |
| 28 | slow_boot_count_7d | INT64 | 100% | 28 |
| 29 | disk_last_seen | DATE | 100% | 10 |
| 30 | source_data_date | DATE | 100% | 1 |
| 31 | data_is_stale | BOOL | 100% | 1 |
| 32 | load_date | DATE | 100% | 1 |

### system_events_daily_log

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_id | STRING | 100% | 9,715 |
| 2 | computer_name | STRING | 100% | 9,714 |
| 3 | time_created | STRING | 100% | 2 |
| 4 | log_name | STRING | 0% | 1 |
| 5 | level | STRING | 0% | 1 |
| 6 | source | STRING | 0% | 1 |
| 7 | message | STRING | 0% | 1 |
| 8 | event_id | STRING | 0% | 1 |
| 9 | load_date | STRING | 100% | 1 |
| 10 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 11 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### tanium_targets_daily

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | target_id | STRING | 100% | 5,859 |
| 2 | serial_number | STRING | 100% | 5,798 |
| 3 | computer_name | STRING | 100% | 5,807 |
| 4 | tag_1 | STRING | 100% | 2 |
| 5 | tag_count | INT64 | 100% | 1 |
| 6 | load_date | DATE | 100% | 6 |

### top_process_metric_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 8,366 |
| 2 | computer_id | STRING | 100% | 8,366 |
| 3 | metric_category | STRING | 100% | 1 |
| 4 | process_name | STRING | 100% | 381 |
| 5 | metric | STRING | 100% | 736 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### user_profile_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 694 |
| 2 | computer_id | STRING | 100% | 696 |
| 3 | profile_identifier | STRING | 100% | 8,404 |
| 4 | cache_size_bytes | STRING | 100% | 8,044 |
| 5 | staleness_days | STRING | 100% | 229 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

### wireless_network_daily_detail

| # | Column | Type | Fill Rate | Distinct |
|---|--------|------|-----------|----------|
| 1 | computer_name | STRING | 100% | 9,894 |
| 2 | computer_id | STRING | 100% | 10,000 |
| 3 | ssid | STRING | 100% | 80 |
| 4 | ip_address | STRING | 3% | 329 |
| 5 | signal_strength | STRING | 3% | 7 |
| 6 | load_date | STRING | 100% | 1 |
| 7 | dataproc_processed_ts | TIMESTAMP | 100% | 1 |
| 8 | tanium_collected_ts | TIMESTAMP | 100% | 1 |

