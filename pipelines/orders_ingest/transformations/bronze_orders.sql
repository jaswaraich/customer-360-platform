-- Order events landed as JSON. Auto Loader, incremental.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_bronze.orders
COMMENT 'Raw order events from the landing zone, ingested with Auto Loader. No business logic.'
AS
SELECT
  *,
  _metadata.file_path AS _source_file,
  current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_root}/orders/', format => 'json');
