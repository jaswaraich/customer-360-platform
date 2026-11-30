-- Append-only, typed CRM change feed. Every change event is kept here.
-- Downstream tables (SCD1, SCD2, tier change events) are built from this feed.
CREATE OR REFRESH STREAMING TABLE ${uc_catalog}.lakeside_silver.customer_changes (
  CONSTRAINT valid_tier    EXPECT (customer_tier IN ('Bronze', 'Silver', 'Gold', 'Platinum')) ON VIOLATION DROP ROW,
  CONSTRAINT tier_present  EXPECT (customer_tier IS NOT NULL),
  CONSTRAINT valid_email   EXPECT (email LIKE '%@%.%')
)
COMMENT 'Append-only CRM change feed. Typed and validated. Source for customers (SCD1), customers_history (SCD2) and tier_change_events.'
AS
SELECT
  customer_id,
  email,
  first_name,
  last_name,
  phone,
  CAST(signup_date AS DATE)          AS signup_date,
  region,
  country,
  customer_tier,
  CAST(loyalty_points AS INT)        AS loyalty_points,
  CAST(marketing_opt_in AS BOOLEAN)  AS marketing_opt_in,
  change_type,
  CAST(updated_at AS TIMESTAMP)      AS updated_at,
  _source_file,
  _ingested_at
FROM STREAM(${uc_catalog}.lakeside_bronze.crm_customers);
