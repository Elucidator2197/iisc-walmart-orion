"""Non-secret configuration for Orion BigQuery downloads."""

QUERY_PROJECT = "wmt-ebs-ade-sandbox"
SOURCE_DATASET = "wmt-ebs-ade-prod.data_oasis_orion_raw_vw"

START_DATE = "2026-01-01"
END_DATE_EXCLUSIVE = "2026-08-01"
DEFAULT_BATCH_DAYS = 7
DEFAULT_OUTPUT_DIR = "orion_downloads_2026_01_to_07"

TABLES = [
    "device_daily_detail",
    "battery_daily_detail",
    "network_adapter_daily_detail",
    "dhcp_interface_daily_detail",
    "wireless_network_daily_detail",
    "installed_application_daily_detail",
    "device_performance_daily_summary",
    "device_performance_category_daily_detail",
    "device_performance_event_daily_summary",
    "application_crash_daily_log",
    "application_performance_daily_summary",
    "hygiene_checks_daily_summary",
    "device_driver_errors_daily_detail",
    "device_drivers_daily_detail",
    "event_details_daily_log",
    "top_process_metric_daily_detail",
    "system_events_daily_log",
]
