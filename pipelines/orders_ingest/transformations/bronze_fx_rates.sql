-- Reporting FX rates to USD (CSV). Auto Loader, incremental.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_bronze.fx_rates
COMMENT 'Fixed reporting FX rates to USD from the landing zone (CSV). One row per currency and effective date.'
AS
SELECT
  currency,
  CAST(usd_rate AS DECIMAL(10, 6)) AS usd_rate,
  CAST(effective_from AS DATE)     AS effective_from,
  _metadata.file_path              AS _source_file,
  current_timestamp()              AS _ingested_at
FROM STREAM read_files('${landing_root}/reference/fx_rates/', format => 'csv', header => 'true');
