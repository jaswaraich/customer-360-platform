-- Raw CRM change events landed as JSON by date-partitioned folders.
-- Auto Loader tracks processed files, so each run only reads new arrivals.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_bronze.crm_customers
COMMENT 'Raw CRM customer change events from the landing zone, ingested with Auto Loader. No business logic.'
AS
SELECT
  *,
  _metadata.file_path AS _source_file,
  current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_root}/crm_customers/', format => 'json');
