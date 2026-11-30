-- Monthly Harbor Loyalty Partners pull (Partner Data Sharing Agreement, Schedule B).
-- Runs as harbor-partner-sync. Reads the full partner feed view and records the row count.
INSERT INTO jwar_sandbox_west_catalog.lakeside_ops.harbor_pull_log
SELECT
  current_timestamp() AS pulled_at,
  COUNT(*) AS row_count,
  'lakeside_gold.harbor_partner_feed' AS source_object,
  current_user() AS pulled_by
FROM jwar_sandbox_west_catalog.lakeside_gold.harbor_partner_feed;
