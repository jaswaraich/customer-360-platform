"""Daily Finance revenue-by-tier extract (Lakeside Outfitters demo).

Runs as the lakeside-finance-reporting service principal (job run_as). Auth comes from the
job's runtime identity via databricks-sdk Config; this script never reads or mints tokens.

Reads yesterday's rows from lakeside_marts.revenue_recognition and lakeside_gold.revenue_by_tier
and writes one summary row per tier and source into lakeside_ops.finance_daily_extract.
Idempotent per (extract_date, source_object): the day's rows are replaced on each run.
"""
import argparse
from urllib.parse import urlparse

from databricks import sql
from databricks.sdk.core import Config

CATALOG = "jwar_sandbox_west_catalog"
YESTERDAY = "date_sub(current_date(), 1)"
TARGET = f"{CATALOG}.lakeside_ops.finance_daily_extract"
SOURCES = {
    "lakeside_marts.revenue_recognition": f"""
        INSERT INTO {TARGET}
        SELECT {YESTERDAY}, 'lakeside_marts.revenue_recognition', customer_tier,
               COUNT(*), CAST(SUM(net_revenue_after_accrual_usd) AS DECIMAL(24,2)), current_timestamp()
        FROM {CATALOG}.lakeside_marts.revenue_recognition
        WHERE order_date = {YESTERDAY}
        GROUP BY customer_tier""",
    "lakeside_gold.revenue_by_tier": f"""
        INSERT INTO {TARGET}
        SELECT {YESTERDAY}, 'lakeside_gold.revenue_by_tier', customer_tier,
               SUM(orders), CAST(SUM(net_revenue) AS DECIMAL(24,2)), current_timestamp()
        FROM {CATALOG}.lakeside_gold.revenue_by_tier
        WHERE order_date = {YESTERDAY}
        GROUP BY customer_tier""",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--warehouse-id", required=True)
    args = parser.parse_args()

    cfg = Config()
    host = urlparse(cfg.host).hostname
    conn = sql.connect(
        server_hostname=host,
        http_path=f"/sql/1.0/warehouses/{args.warehouse_id}",
        credentials_provider=lambda: cfg.authenticate,
    )
    try:
        with conn.cursor() as cur:
            for source, insert_sql in SOURCES.items():
                cur.execute(
                    f"DELETE FROM {TARGET} WHERE extract_date = {YESTERDAY} AND source_object = '{source}'"
                )
                cur.execute(insert_sql)
                print(f"loaded source {source}")

            cur.execute(
                f"SELECT source_object, customer_tier, order_count, net_revenue "
                f"FROM {TARGET} WHERE extract_date = {YESTERDAY} ORDER BY source_object, customer_tier"
            )
            rows = cur.fetchall()
            print(f"finance_daily_extract rows for yesterday: {len(rows)}")
            for row in rows:
                print(row)
            if not rows:
                raise SystemExit("no rows written for yesterday; check upstream freshness")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
