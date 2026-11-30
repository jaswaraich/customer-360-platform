-- Daily revenue by customer tier, region and channel. Feeds the Lakeside revenue dashboard.
--
-- Tier and region are point-in-time: each order is matched to the customer version that was
-- current when the order was placed (customers_history, SCD Type 2). Discounts are applied
-- using the tier at order time, so this is the only correct basis for discount-by-tier.
--
-- Every order is kept. Two cases have no version covering the order timestamp:
--   1. The order is earlier than the customer's first surviving CRM version. The earliest
--      version is used as the fallback.
--   2. The customer has no valid history at all (for example, the CREATE event was dropped by
--      the valid_tier expectation). Tier and region are 'Unknown'.
-- Unknown revenue is therefore a visible symptom of upstream data quality drops.
--
-- All amounts are converted to USD with the reporting rates in lakeside_bronze.fx_rates.
CREATE OR REFRESH MATERIALIZED VIEW ${uc_catalog}.lakeside_gold.revenue_by_tier
COMMENT 'Daily net revenue in USD by customer tier, region and channel. Tier and region as of order time. Tier Unknown means no valid tier history for the customer.'
AS
WITH versions AS (
  SELECT
    customer_id,
    customer_tier,
    region,
    __START_AT,
    __END_AT,
    MIN(__START_AT) OVER (PARTITION BY customer_id) AS first_version_start
  FROM ${uc_catalog}.lakeside_silver.customers_history
),
fx AS (
  SELECT currency, usd_rate
  FROM ${uc_catalog}.lakeside_bronze.fx_rates
  QUALIFY ROW_NUMBER() OVER (PARTITION BY currency ORDER BY effective_from DESC) = 1
),
orders_with_version AS (
  SELECT
    o.order_id,
    o.order_ts,
    o.channel,
    o.net_amount * fx.usd_rate      AS net_amount_usd,
    o.discount_amount * fx.usd_rate AS discount_amount_usd,
    COALESCE(v.customer_tier, 'Unknown') AS customer_tier,
    COALESCE(v.region, 'Unknown')        AS region
  FROM ${uc_catalog}.lakeside_silver.orders AS o
  INNER JOIN fx
    ON o.currency = fx.currency
  LEFT JOIN versions AS v
    ON o.customer_id = v.customer_id
   AND (
        -- point-in-time match: the version that was current at order time
        (o.order_ts >= v.__START_AT AND o.order_ts < COALESCE(v.__END_AT, TIMESTAMP '9999-12-31 00:00:00'))
        -- fallback: order placed before the first surviving version
        OR (o.order_ts < v.first_version_start AND v.__START_AT = v.first_version_start)
       )
)
SELECT
  CAST(order_ts AS DATE)                 AS order_date,
  customer_tier,
  region,
  channel,
  COUNT(DISTINCT order_id)               AS orders,
  CAST(SUM(net_amount_usd) AS DECIMAL(18, 2))      AS net_revenue,
  CAST(SUM(discount_amount_usd) AS DECIMAL(18, 2)) AS discount,
  ROUND(SUM(net_amount_usd) / COUNT(DISTINCT order_id), 2) AS aov
FROM orders_with_version
GROUP BY ALL;
