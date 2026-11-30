-- Loyalty tier policy reference data (CSV). Auto Loader, incremental.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_bronze.tier_policy
COMMENT 'Loyalty tier policy reference data from the landing zone (CSV), ingested with Auto Loader.'
AS
SELECT
  *,
  _metadata.file_path AS _source_file,
  current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_root}/reference/tier_policy/', format => 'csv', header => 'true');
