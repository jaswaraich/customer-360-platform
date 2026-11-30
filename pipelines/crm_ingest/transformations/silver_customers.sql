-- Current-state customer profile (SCD Type 1): one row per customer, latest change wins.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_silver.customers (
  customer_id       STRING    COMMENT 'Stable customer identifier from CRM.',
  email             STRING    COMMENT 'Contact email. PII.',
  first_name        STRING,
  last_name         STRING,
  phone             STRING    COMMENT 'Contact phone. PII.',
  signup_date       DATE,
  region            STRING    COMMENT 'Sales region.',
  country           STRING,
  customer_tier     STRING    COMMENT 'Current loyalty tier: Bronze, Silver, Gold or Platinum. Enforced upstream by the valid_tier expectation on customer_changes.',
  loyalty_points    INT,
  marketing_opt_in  BOOLEAN   COMMENT 'Customer consent for marketing contact.',
  updated_at        TIMESTAMP COMMENT 'Source timestamp of the latest applied change.'
)
COMMENT 'Current customer profile (SCD Type 1). One row per customer, built from customer_changes.';

CREATE FLOW customers_scd1 AS AUTO CDC INTO ${uc_catalog}.lakeside_silver.customers
FROM STREAM(${uc_catalog}.lakeside_silver.customer_changes)
KEYS (customer_id)
APPLY AS DELETE WHEN change_type = 'DELETE'
SEQUENCE BY updated_at
COLUMNS * EXCEPT (change_type, _source_file, _ingested_at)
STORED AS SCD TYPE 1;
