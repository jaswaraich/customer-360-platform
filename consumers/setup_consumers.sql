-- Consumer-side objects for the Lakeside Outfitters demo: partner feed view, ops log tables, grants.
-- Run once as the catalog owner (jaspreet.waraich). Re-runnable: CREATE OR REPLACE / IF NOT EXISTS / GRANT are idempotent.
-- Service principals (application ids):
--   lakeside-finance-reporting  b1983006-ee47-4320-9b98-606b94aab5d4
--   lakeside-sales-analyst      b28cbb23-7884-4618-824d-89ca762d8f5a
--   harbor-partner-sync         2b0c1382-7b97-45a2-b9fa-ffb4529bad53

-- ---------- objects ----------

CREATE OR REPLACE VIEW jwar_sandbox_west_catalog.lakeside_gold.harbor_partner_feed
COMMENT 'Partner feed for Harbor Loyalty Partners (Partner Data Sharing Agreement, Schedule B). Pulled monthly by harbor-partner-sync.'
AS SELECT customer_id, customer_tier, region, net_revenue_90d, orders_90d
FROM jwar_sandbox_west_catalog.lakeside_gold.customer_segments;

CREATE TABLE IF NOT EXISTS jwar_sandbox_west_catalog.lakeside_ops.harbor_pull_log (
  pulled_at TIMESTAMP COMMENT 'When the monthly partner pull ran',
  row_count BIGINT COMMENT 'Rows returned by lakeside_gold.harbor_partner_feed',
  source_object STRING COMMENT 'Object that was read',
  pulled_by STRING COMMENT 'Identity that ran the pull (job run_as)'
) COMMENT 'Audit log of Harbor partner feed pulls. Written by job harbor_partner_monthly_pull.';

CREATE TABLE IF NOT EXISTS jwar_sandbox_west_catalog.lakeside_ops.finance_daily_extract (
  extract_date DATE COMMENT 'Business date the figures describe (yesterday at run time)',
  source_object STRING COMMENT 'lakeside_marts.revenue_recognition or lakeside_gold.revenue_by_tier',
  customer_tier STRING,
  order_count BIGINT,
  net_revenue DECIMAL(24,2) COMMENT 'Net revenue for the day and tier (after accrual for revenue_recognition)',
  loaded_at TIMESTAMP
) COMMENT 'Daily revenue-by-tier extract for Finance. Written by job finance_revenue_extract.';

CREATE TABLE IF NOT EXISTS jwar_sandbox_west_catalog.lakeside_ops.genie_question_log (
  asked_at TIMESTAMP,
  space_id STRING COMMENT 'Genie space the question was sent to',
  question STRING,
  status STRING COMMENT 'Genie message status (COMPLETED, FAILED, ...)',
  conversation_id STRING,
  message_id STRING,
  answer_excerpt STRING COMMENT 'First 500 characters of the Genie text answer, if any',
  error STRING,
  asked_by STRING COMMENT 'Identity that ran the job (run_as)'
) COMMENT 'Genie question log for the Lakeside Sales Analytics space. Written by job genie_sales_questions.';

-- ---------- grants: lakeside-finance-reporting ----------

GRANT USE CATALOG ON CATALOG jwar_sandbox_west_catalog TO `b1983006-ee47-4320-9b98-606b94aab5d4`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_marts TO `b1983006-ee47-4320-9b98-606b94aab5d4`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_gold TO `b1983006-ee47-4320-9b98-606b94aab5d4`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_ops TO `b1983006-ee47-4320-9b98-606b94aab5d4`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_marts.revenue_recognition TO `b1983006-ee47-4320-9b98-606b94aab5d4`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_gold.revenue_by_tier TO `b1983006-ee47-4320-9b98-606b94aab5d4`;
GRANT SELECT, MODIFY ON TABLE jwar_sandbox_west_catalog.lakeside_ops.finance_daily_extract TO `b1983006-ee47-4320-9b98-606b94aab5d4`;

-- ---------- grants: lakeside-sales-analyst ----------

GRANT USE CATALOG ON CATALOG jwar_sandbox_west_catalog TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_gold TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_marts TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_ops TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_gold.revenue_by_tier TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_gold.customer_segments TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_marts.tier_summary TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_marts.revenue_recognition TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;
GRANT SELECT, MODIFY ON TABLE jwar_sandbox_west_catalog.lakeside_ops.genie_question_log TO `b28cbb23-7884-4618-824d-89ca762d8f5a`;

-- ---------- grants: harbor-partner-sync ----------

GRANT USE CATALOG ON CATALOG jwar_sandbox_west_catalog TO `2b0c1382-7b97-45a2-b9fa-ffb4529bad53`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_gold TO `2b0c1382-7b97-45a2-b9fa-ffb4529bad53`;
GRANT USE SCHEMA ON SCHEMA jwar_sandbox_west_catalog.lakeside_ops TO `2b0c1382-7b97-45a2-b9fa-ffb4529bad53`;
GRANT SELECT ON TABLE jwar_sandbox_west_catalog.lakeside_gold.harbor_partner_feed TO `2b0c1382-7b97-45a2-b9fa-ffb4529bad53`;
GRANT SELECT, MODIFY ON TABLE jwar_sandbox_west_catalog.lakeside_ops.harbor_pull_log TO `2b0c1382-7b97-45a2-b9fa-ffb4529bad53`;
