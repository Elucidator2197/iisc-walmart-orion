# Duplicates (nothing was deleted or changed)

## A. Byte-identical files (safe candidates to delete: keep the first path of each group)

- 46 groups of identical files; 46 extra copies; 402 MB. Full list: `DUPLICATE_FILES.csv`.

## B. ServiceNow tickets (full data)

| source | rows | distinct ticket numbers | numbers repeated | surplus rows | repeats whose copies are identical | repeats with different sys_updated_on |
|---|---:|---:|---:|---:|---:|---:|
| store_tickets | 3,954,917 | 3,954,917 | 0 | 0 | 0 | 0 |
| store_by_folder | 3,954,917 | 3,954,917 | 0 | 0 | 0 | 0 |
| raw_snow | 4,481,277 | 3,954,917 | 388,247 | 526,360 | 234,423 | 136,473 |
| incoming_ext | 28,995 | 28,995 | 0 | 0 | 0 | 0 |
| incoming_refresh | 46,931 | 46,931 | 0 | 0 | 0 | 0 |
| incoming_completeness | 16,728 | 16,728 | 0 | 0 | 0 | 0 |
| archive_tickets | 2,109,256 | 2,109,256 | 0 | 0 | 0 | 0 |
| ticket_links | 3,954,917 | 3,954,917 | 0 | 0 | 0 | 0 |

Overlap between ticket sources (latest version per ticket number):

| A | B | numbers in A | numbers in B | shared | only in A | only in B | shared with same sys_updated_on | shared with identical common columns |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| store_tickets | store_by_folder | 3,954,917 | 3,954,917 | 3,954,917 | 0 | 0 | 3,954,917 | 3,954,917 |
| store_tickets | raw_snow | 3,954,917 | 3,954,917 | 3,954,917 | 0 | 0 | 3,953,086 | 3,950,362 |
| store_tickets | incoming_ext | 3,954,917 | 28,995 | 28,995 | 3,925,922 | 0 | 26,286 | 26,199 |
| store_tickets | incoming_refresh | 3,954,917 | 46,931 | 46,931 | 3,907,986 | 0 | 46,931 | 46,931 |
| store_tickets | incoming_completeness | 3,954,917 | 16,728 | 16,728 | 3,938,189 | 0 | 16,728 | 16,728 |
| store_tickets | archive_tickets | 3,954,917 | 2,109,256 | 2,109,256 | 1,845,661 | 0 | 2,106,546 | 2,106,459 |
| store_tickets | ticket_links | 3,954,917 | 3,954,917 | 3,954,917 | 0 | 0 | 0 | 0 |
| store_by_folder | raw_snow | 3,954,917 | 3,954,917 | 3,954,917 | 0 | 0 | 3,953,086 | 3,950,362 |
| store_by_folder | incoming_ext | 3,954,917 | 28,995 | 28,995 | 3,925,922 | 0 | 26,286 | 26,199 |
| store_by_folder | incoming_refresh | 3,954,917 | 46,931 | 46,931 | 3,907,986 | 0 | 46,931 | 46,931 |
| store_by_folder | incoming_completeness | 3,954,917 | 16,728 | 16,728 | 3,938,189 | 0 | 16,728 | 16,728 |
| store_by_folder | archive_tickets | 3,954,917 | 2,109,256 | 2,109,256 | 1,845,661 | 0 | 2,106,546 | 2,106,459 |
| store_by_folder | ticket_links | 3,954,917 | 3,954,917 | 3,954,917 | 0 | 0 | 0 | 0 |
| raw_snow | incoming_ext | 3,954,917 | 28,995 | 28,995 | 3,925,922 | 0 | 26,286 | 26,286 |
| raw_snow | incoming_refresh | 3,954,917 | 46,931 | 46,931 | 3,907,986 | 0 | 46,931 | 46,392 |
| raw_snow | incoming_completeness | 3,954,917 | 16,728 | 16,728 | 3,938,189 | 0 | 16,728 | 16,728 |
| raw_snow | archive_tickets | 3,954,917 | 2,109,256 | 2,109,256 | 1,845,661 | 0 | 2,104,715 | 2,102,078 |
| raw_snow | ticket_links | 3,954,917 | 3,954,917 | 3,954,917 | 0 | 0 | 0 | 0 |
| incoming_ext | incoming_refresh | 28,995 | 46,931 | 0 | 28,995 | 46,931 | 0 | 0 |
| incoming_ext | incoming_completeness | 28,995 | 16,728 | 0 | 28,995 | 16,728 | 0 | 0 |
| incoming_ext | archive_tickets | 28,995 | 2,109,256 | 28,995 | 0 | 2,080,261 | 28,995 | 28,995 |
| incoming_ext | ticket_links | 28,995 | 3,954,917 | 28,995 | 0 | 3,925,922 | 0 | 0 |
| incoming_refresh | incoming_completeness | 46,931 | 16,728 | 0 | 46,931 | 16,728 | 0 | 0 |
| incoming_refresh | archive_tickets | 46,931 | 2,109,256 | 46,929 | 2 | 2,062,327 | 46,929 | 46,929 |
| incoming_refresh | ticket_links | 46,931 | 3,954,917 | 46,931 | 0 | 3,907,986 | 0 | 0 |
| incoming_completeness | archive_tickets | 16,728 | 2,109,256 | 16,728 | 0 | 2,092,528 | 16,728 | 16,728 |
| incoming_completeness | ticket_links | 16,728 | 3,954,917 | 16,728 | 0 | 3,938,189 | 0 | 0 |
| archive_tickets | ticket_links | 2,109,256 | 3,954,917 | 2,109,256 | 0 | 1,845,661 | 0 | 0 |

## C. Orion tables (sample-based; counts x 20 estimate the full table)

| source | rows (full) | profiled rows | exact duplicate rows in profiled rows | key tested | keys repeated | surplus rows | identical copies | conflicting values | across pull names |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| archive__artifacts.parquet_v10 | 37,024,977 | 37,024,977 | 1,740,061 | host + day (day) | 839,983 | 36,033,477 | 494 | 839,489 | 0 |
| archive__artifacts.parquet_v6 | 6,174,676 | 6,174,676 | 0 | host + first_day (day) | 498,799 | 5,522,098 | 0 | 498,799 | 0 |
| archive__data_old__daily__extra__application_performance_dai | 89,923,818 | 89,923,818 | 0 | computer_name + load_date (day) | 2,041,224 | 87,761,545 | 0 | 2,041,224 | 0 |
| archive__data_old__daily__extra__battery_daily_detail.parque | 2,198,504 | 2,198,504 | 0 | computer_name + load_date (day) | 2,521 | 36,253 | 0 | 2,521 | 0 |
| archive__data_old__daily__extra__device_daily_detail.parquet | 5,343,521 | 5,343,521 | 0 | network_dns_server + load_date (day) | 66,921 | 355,193 | 0 | 66,921 | 0 |
| archive__data_old__daily__extra__device_driver_errors_daily_ | 2,049,463 | 2,049,463 | 0 | computer_name + load_date (day) | 285,327 | 347,765 | 0 | 285,327 | 0 |
| archive__data_old__daily__extra__device_drivers_daily_detail | 9,567,684 | 9,567,684 | 0 | host + first_seen (day) | 270,583 | 9,173,946 | 0 | 270,583 | 0 |
| archive__data_old__daily__extra__device_performance_category | 27,711,724 | 27,711,724 | 0 | computer_name + load_date (day) | 1,150,657 | 26,517,731 | 0 | 1,150,657 | 0 |
| archive__data_old__daily__extra__dhcp_interface_daily_detail | 1,895,221 | 1,895,221 | 0 | ip_address + load_date (day) | 11,579 | 30,833 | 0 | 11,579 | 0 |
| archive__data_old__daily__extra__event_details_daily_log.par | 82,087,563 | 4,313,082 | 0 | end_time_utc + day (day) | 664,374 | 1,373,343 | 0 | 664,374 | 0 |
| archive__data_old__daily__extra__hygiene_checks_daily_summar | 5,050,389 | 5,050,389 | 0 | computer_name + load_date (day) | 1,671,220 | 3,348,727 | 0 | 1,671,220 | 0 |
| archive__data_old__daily__extra__installed_application_daily | 53,777,622 | 53,777,622 | 0 | pc_key + first_seen (day) | 991,244 | 52,542,362 | 0 | 991,244 | 0 |
| archive__data_old__daily__extra__network_adapter_daily_detai | 8,317,030 | 8,317,030 | 0 | computer_name + load_date (day) | 1,813,116 | 6,154,721 | 0 | 1,813,116 | 0 |
| archive__data_old__daily__extra__system_events_daily_log.par | 247,222,745 | 12,527,167 | 0 | time_created + first_load_date (day) | 3,223,218 | 7,215,314 | 0 | 3,223,218 | 0 |
| archive__data_old__daily__extra__top_process_metric_daily_de | 10,558,813 | 10,558,813 | 0 | computer_name + load_date (day) | 2,077,768 | 8,396,462 | 0 | 2,077,768 | 0 |
| archive__data_old__daily__extra__wireless_network_daily_deta | 1,701,827 | 1,701,827 | 0 | computer_name + load_date (day) | 112 | 112 | 0 | 112 | 0 |
| archive__data_old__fleet.parquet | 388,628 | 388,628 | 0 | host + day (day) | 1,241 | 1,309 | 0 | 1,241 | 0 |
| archive__demo__monthly_pull__controls.jsonl_v4 | 13,116 | 13,116 | 0 | computer_name + load_date (day) | 4,344 | 5,871 | 0 | 4,344 | 0 |
| archive__demo__monthly_pull__orion_week_demo.jsonl_v4 | 13,938 | 13,938 | 0 | computer_name + load_date (day) | 4,646 | 6,549 | 0 | 4,646 | 0 |
| incoming__fleet_names__apps_snapshots.parquet | 146,612,119 | 7,356,825 | 0 | host + snap_date (day) | 52,123 | 7,304,702 | 0 | 52,123 | 0 |
| incoming__fleet_names__drivers_snapshots.parquet | 30,907,876 | 30,907,876 | 0 | host + snap_date (day) | 799,724 | 30,011,139 | 0 | 799,724 | 0 |
| raw__orion___pulls__D__pc_lists__resolved_machines.csv | 9,120 | 9,120 | 0 | exact + last_day (day) | 126 | 903 | 0 | 126 | 0 |
| raw__orion__application_crash_daily_log.jsonl_gz | 36,214,023 | 36,214,023 | 3,340,823 | computer_id + load_date (day) | 48,765 | 74,686 | 11,097 | 37,668 | 0 |
| raw__orion__application_performance_daily_summary.jsonl_gz | 270,497,801 | 13,488,735 | 806,776 | computer_name + dataproc_processed_ts (day) | 4,963 | 200,208 | 34 | 4,929 | 0 |
| raw__orion__battery_daily_detail.jsonl_gz | 31,847,977 | 1,590,703 | 96,816 | computer_name + dataproc_processed_ts (day) | 122 | 122 | 122 | 0 | 0 |
| raw__orion__core_readings_daily.jsonl_gz | 97,213,297 | 4,878,548 | 2,011 | computer_name + load_date (day) | 2,011 | 2,011 | 2,011 | 0 | 2,011 |
| raw__orion__device_daily_detail.jsonl_gz | 35,486,450 | 1,771,609 | 143,057 | serial_number + dataproc_processed_ts (day) | 124 | 124 | 122 | 2 | 0 |
| raw__orion__device_drivers_daily_detail.jsonl_gz | 39,692,953 | 176,776 | 4,189 |  |  |  |  |  |  |
| raw__orion__device_performance_category_daily_detail.jsonl_g | 30,488,009 | 30,488,009 | 1,869,549 | computer_id + load_date (day) | 38,083 | 1,193,738 | 378 | 37,705 | 0 |
| raw__orion__device_user_all_weekly.jsonl_gz | 19,642,113 | 19,642,113 | 0 | computer_name + wk (day) | 2,684,454 | 6,443,068 | 0 | 2,684,454 | 0 |
| raw__orion__device_user_weekly.jsonl_gz | 8,913,857 | 8,913,857 | 1,100 | computer_name + wk (day) | 330,064 | 330,064 | 1,100 | 328,964 | 330,064 |
| raw__orion__dhcp_interface_daily_detail.jsonl_gz | 30,707,867 | 30,707,867 | 1,570,470 | ip_address + dataproc_processed_ts (day) | 4,915 | 6,299 | 2,734 | 2,181 | 0 |
| raw__orion__driver_class_daily.jsonl_gz | 16,411,709 | 16,411,709 | 0 | computer_name + day (day) | 2,028,305 | 10,919,747 | 0 | 2,028,305 | 0 |
| raw__orion__event_details_daily_log.jsonl_gz | 395,744,992 | 19,970,070 | 4,019,800 | start_time_utc + dataproc_processed_ts (day) | 33,416 | 108,565 | 4,781 | 28,635 | 0 |
| raw__orion__hygiene_checks_daily_summary.jsonl_gz | 84,119,153 | 4,219,869 | 231,482 | computer_name + dataproc_processed_ts (day) | 3,945 | 8,157 | 0 | 3,945 | 0 |
| raw__orion__installed_application_daily_detail.jsonl_gz | 110,625,433 | 832,737 | 14,489 |  |  |  |  |  |  |
| raw__orion__network_adapter_daily_detail.jsonl_gz | 123,181,289 | 6,192,151 | 347,204 | mac_address + dataproc_processed_ts (day) | 739 | 1,238 | 323 | 416 | 0 |
| raw__orion__remediation_actions.jsonl_gz | 32,460 | 32,460 | 0 | computer_name + day (day) | 1,950 | 2,031 | 0 | 1,950 | 0 |
| raw__orion__slowness_predictions.jsonl_gz | 2,386,344 | 2,386,344 | 0 | computer_name + day (day) | 839 | 2,610 | 0 | 839 | 0 |
| raw__orion__slowness_tanium_targets.jsonl_gz | 391,078 | 391,078 | 45 | computer_name + day (day) | 331 | 1,026 | 45 | 286 | 0 |
| raw__orion__stability_predictions.jsonl_gz | 1,194,036 | 1,194,036 | 0 | computer_name + day (day) | 508 | 522 | 0 | 508 | 0 |
| raw__orion__stability_tanium_targets.jsonl_gz | 271,029 | 271,029 | 0 | computer_name + day (day) | 34 | 34 | 0 | 34 | 0 |
| raw__orion__storage_predictions.jsonl_gz | 3,868,387 | 3,868,387 | 0 | computer_name + day (day) | 45,100 | 78,965 | 0 | 45,100 | 0 |
| raw__orion__system_events_daily_log.jsonl_gz | 308,610,349 | 14,407,114 | 145,785 |  |  |  |  |  |  |
| raw__orion__tanium_targets.jsonl_gz | 142,873 | 142,873 | 6 | computer_name + day (day) | 57 | 99 | 6 | 51 | 0 |
| raw__orion__top_process_metric_daily_detail.jsonl_gz | 154,230,499 | 7,709,566 | 429,585 | computer_name + dataproc_processed_ts (day) | 5,015 | 20,383 | 34 | 4,981 | 0 |
| raw__orion__wireless_network_daily_detail.jsonl_gz | 28,040,519 | 28,040,519 | 1,922,515 | computer_id + load_date (day) | 2,658 | 2,718 | 2,658 | 0 | 0 |
| raw__phase1__temporal_dataset.csv | 12,427 | 12,427 | 2 |  |  |  |  |  |  |
| raw__snow__incidents.jsonl_gz | 4,481,277 | 4,481,277 | 356,026 | number + opened_at (day) | 388,247 | 526,360 | 234,423 | 153,824 | 387,255 |
| store__fleet__extra__d3_drivers__driver_class_daily.parquet | 16,411,709 | 16,411,709 | 0 | pc_key + date (day) | 2,028,305 | 10,919,747 | 0 | 2,028,305 | 0 |
| store__fleet__extra__d3_predictions__slowness_predictions.pa | 2,386,344 | 2,386,344 | 0 | pc_key + date (day) | 665 | 2,144 | 0 | 665 | 0 |
| store__fleet__extra__d3_remediation__remediation_actions.par | 32,460 | 32,460 | 0 | computer_id + date (day) | 1,817 | 1,888 | 0 | 1,817 | 0 |
| store__fleet__extra__d3_targets__slowness_tanium_targets.par | 391,078 | 391,078 | 45 | serial + date (day) | 97 | 116 | 45 | 52 | 0 |
| store__fleet__extra__d3_targets__stability_tanium_targets.pa | 271,029 | 271,029 | 0 | pc_key + date (day) | 34 | 34 | 0 | 34 | 0 |
| store__fleet__extra__d3_targets__tanium_targets.parquet | 142,873 | 142,873 | 6 | serial + date (day) | 46 | 62 | 6 | 40 | 0 |
| store__fleet__extra__d3_users_all__device_user_all_weekly.pa | 19,642,113 | 19,642,113 | 0 | pc_key + week (day) | 2,684,454 | 6,443,068 | 0 | 2,684,454 | 0 |
| store__fleet__profile_history.parquet | 402,226 | 402,226 | 0 | host + day (day) | 1,243 | 1,311 | 0 | 1,243 | 0 |

Sources not listed have no exact duplicate rows and no repeated key among the profiled rows.