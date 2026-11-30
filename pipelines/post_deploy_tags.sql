-- Unity Catalog tags and column comments for the Lakeside customer 360 datasets.
-- Run after the pipelines have created the datasets. Re-runnable (SET TAGS overwrites).
--
-- Tag policy notes (workspace governance, checked 2026-11-30):
--   owner_team allows: platform, analytics, customer_data, eng_productivity  -> customer_data
--   certified:         'true' accepted
--   sensitivity:       ungoverned, 'pii' used on email and phone
--   domain:            governed (finance, sales, supply_chain, quality, hr, operations). Not applied.
--   data_domain:      governed (only allowed value: 'train'). Not applied, since 'customer' is rejected
--                     and 'train' would mislabel the data.
-- Materialized views use ALTER MATERIALIZED VIEW for column comments and tags.

-- Table tags (streaming tables)
ALTER TABLE jwar_sandbox_west_catalog.lakeside_bronze.crm_customers      SET TAGS ('owner_team' = 'customer_data');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customer_changes   SET TAGS ('owner_team' = 'customer_data');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers          SET TAGS ('owner_team' = 'customer_data');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers_history  SET TAGS ('owner_team' = 'customer_data');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_gold.tier_change_events   SET TAGS ('owner_team' = 'customer_data', 'certified' = 'true');

-- Materialized view tags
ALTER MATERIALIZED VIEW jwar_sandbox_west_catalog.lakeside_gold.revenue_by_tier   SET TAGS ('owner_team' = 'customer_data', 'certified' = 'true');
ALTER MATERIALIZED VIEW jwar_sandbox_west_catalog.lakeside_gold.customer_segments SET TAGS ('owner_team' = 'customer_data', 'certified' = 'true');

-- PII sensitivity on email and phone
ALTER TABLE jwar_sandbox_west_catalog.lakeside_bronze.crm_customers      ALTER COLUMN email SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_bronze.crm_customers      ALTER COLUMN phone SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customer_changes   ALTER COLUMN email SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customer_changes   ALTER COLUMN phone SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers          ALTER COLUMN email SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers          ALTER COLUMN phone SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers_history  ALTER COLUMN email SET TAGS ('sensitivity' = 'pii');
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers_history  ALTER COLUMN phone SET TAGS ('sensitivity' = 'pii');

-- Column comments for customer_tier and new_tier
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customers_history ALTER COLUMN customer_tier COMMENT 'Loyalty tier as of this version (Bronze, Silver, Gold or Platinum). Versioned: a new row is written on every tier change.';
ALTER TABLE jwar_sandbox_west_catalog.lakeside_silver.customer_changes  ALTER COLUMN customer_tier COMMENT 'Loyalty tier carried by this CRM change event. Rows outside Bronze, Silver, Gold, Platinum are dropped by valid_tier.';
ALTER MATERIALIZED VIEW jwar_sandbox_west_catalog.lakeside_gold.revenue_by_tier   ALTER COLUMN customer_tier COMMENT 'Customer tier as of the order date (point-in-time join to customers_history). Unknown means no valid tier history for the customer, typically because the CRM record was dropped by the valid_tier expectation.';
ALTER MATERIALIZED VIEW jwar_sandbox_west_catalog.lakeside_gold.customer_segments ALTER COLUMN customer_tier COMMENT 'Current customer tier from silver.customers at refresh time.';
ALTER TABLE jwar_sandbox_west_catalog.lakeside_gold.tier_change_events   ALTER COLUMN new_tier COMMENT 'Tier the customer moved to in this TIER_CHANGE event.';
