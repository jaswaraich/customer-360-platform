-- Tier change events as they arrive, one row per TIER_CHANGE event in the CRM feed.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_gold.tier_change_events
COMMENT 'One row per customer tier change, streamed from the CRM change feed. Append-only.'
AS
SELECT
  customer_id,
  customer_tier AS new_tier,
  region,
  updated_at    AS changed_at,
  _source_file
FROM STREAM(${uc_catalog}.lakeside_silver.customer_changes)
WHERE change_type = 'TIER_CHANGE';
