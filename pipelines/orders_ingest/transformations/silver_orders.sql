-- Typed order facts with data quality expectations (warn only: rows are kept and counted).
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_silver.orders (
  CONSTRAINT net_amount_non_negative EXPECT (net_amount >= 0),
  CONSTRAINT customer_id_present     EXPECT (customer_id IS NOT NULL)
)
COMMENT 'Typed order facts. Append-only, one row per order event.'
AS
SELECT
  order_id,
  customer_id,
  CAST(order_ts AS TIMESTAMP)          AS order_ts,
  channel,
  store_id,
  currency,
  CAST(gross_amount AS DECIMAL(12, 2))    AS gross_amount,
  CAST(discount_amount AS DECIMAL(12, 2)) AS discount_amount,
  CAST(net_amount AS DECIMAL(12, 2))      AS net_amount,
  CAST(item_count AS INT)              AS item_count,
  status,
  _source_file
FROM STREAM(${uc_catalog}.lakeside_bronze.orders);
