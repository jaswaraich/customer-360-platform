# lakeside_dbt

dbt project for Lakeside Outfitters customer analytics. Reads the silver and
bronze tables produced by the Lakeflow pipelines and builds marts into
`jwar_sandbox_west_catalog.lakeside_marts`.

## Layout

| Path | Purpose |
|------|---------|
| `models/sources.yml` | Declares `lakeside_silver`, `lakeside_bronze`, `lakeside_gold` sources |
| `models/staging/` | `stg_customers` (no direct PII), `stg_orders` |
| `models/marts/marketing/tier_summary.sql` | Monthly revenue, AOV, active customers by tier |
| `models/marts/finance/revenue_recognition.sql` | Order-level net revenue with tier discount accrual |
| `models/schema.yml` | Model docs and tests |
| `models/exposures.yml` | Downstream consumers (Finance report, Harbor Loyalty Partners feed) |

## Running locally

```bash
export DBT_DATABRICKS_HOST=<workspace host without https://>
export DBT_DATABRICKS_HTTP_PATH=/sql/1.0/warehouses/824e92b088f079e3
export DATABRICKS_TOKEN=<your token, never committed>

cd dbt
dbt deps
dbt build --profiles-dir . --target dev
```

`profiles.yml` contains no credentials. All connection values come from the
environment.

## Running as a job

`resources/_staged/dbt.job.yml` defines a serverless dbt task (`dbt deps`,
`dbt build`) against the `warehouse_id` bundle variable.

## Conventions

- Staging models are views. Marts are tables.
- Tier values are `Bronze`, `Silver`, `Gold`, `Platinum`. These are enforced by
  `accepted_values` tests in `models/schema.yml`.
- Cancelled orders are excluded from revenue, AOV and accrual.
- Orders are in USD, EUR and CAD and there is no FX rate table, so
  `tier_summary` carries `currency` in its grain. Revenue is never summed across currencies.
- About 1.9% of orders (38,510 at the last build) reference a `customer_id` missing from
  silver customers. `stg_orders.customer_id` has a relationships test at `warn` severity so the
  gap is visible. Marts drop these orders through the inner join to customers.
- `_pending_pr/` holds models that are not yet merged. It is outside `models/`
  and must never be added to the model path on `main`.
