-- Store reference data (CSV). Auto Loader picks up new or replaced files in the folder.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_bronze.stores
COMMENT 'Store reference data from the landing zone (CSV), ingested with Auto Loader.'
AS
SELECT
  *,
  _metadata.file_path AS _source_file,
  current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_root}/reference/stores/', format => 'csv', header => 'true');
