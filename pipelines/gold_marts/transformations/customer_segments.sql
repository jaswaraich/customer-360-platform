-- Customer-level 90-day value, for partner sharing. Only customers who opted in to marketing.
-- Deliberately contains no direct identifiers (no email, phone or name).
CREATE OR REFRESH MATERIALIZED VIEW ${uc_catalog}.lakeside_gold.customer_segments
COMMENT 'Customer-level 90-day revenue and order count with tier and region. Opted-in customers only. Source for the partner Delta Share. No direct identifiers.'
AS
SELECT
  c.customer_id                                   AS customer_id,
  c.customer_tier                                 AS customer_tier,
  c.region                                        AS region,
  COUNT(DISTINCT o.order_id)                      AS orders_90d,
  COALESCE(SUM(o.net_amount), 0)                  AS net_revenue_90d
FROM ${uc_catalog}.lakeside_silver.customers AS c
LEFT JOIN ${uc_catalog}.lakeside_silver.orders AS o
  ON o.customer_id = c.customer_id
 AND o.order_ts >= current_timestamp() - INTERVAL 90 DAYS
WHERE c.marketing_opt_in = true
GROUP BY ALL;
