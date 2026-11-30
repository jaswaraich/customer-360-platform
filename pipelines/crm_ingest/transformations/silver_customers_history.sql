-- Customer history (SCD Type 2). A new version is written whenever customer_tier or region changes.
-- Other attribute changes update the current version in place.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_silver.customers_history
COMMENT 'Customer history (SCD Type 2), versioned on customer_tier and region. Use __START_AT / __END_AT for point-in-time joins.';

CREATE FLOW customers_scd2 AS AUTO CDC INTO ${uc_catalog}.lakeside_silver.customers_history
FROM STREAM(${uc_catalog}.lakeside_silver.customer_changes)
KEYS (customer_id)
APPLY AS DELETE WHEN change_type = 'DELETE'
SEQUENCE BY updated_at
COLUMNS * EXCEPT (change_type, _source_file, _ingested_at)
STORED AS SCD TYPE 2
TRACK HISTORY ON customer_tier, region;
