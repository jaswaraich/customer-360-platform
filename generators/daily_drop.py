"""Daily drop: one day of CRM changes and orders for the Lakeside Outfitters demo.

Usage:
  daily_drop.py --catalog CAT --schema-prefix PREFIX [--date YYYY-MM-DD]

--date defaults to today (UTC).

Idempotency rules (tracked by _generator_meta.last_generated_date):
  date == last generated day : roll state back to _generator_state_prev and regenerate that
                               day. Output file is overwritten and state ends up identical.
  date  > last generated day : generate every missing day up to date (catch-up), then advance.
  date  < last generated day : refused. Earlier days cannot be regenerated without a full backfill.
"""

import argparse
import datetime as dt
import os
import sys

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # notebook execution
    _HERE = os.getcwd()
sys.path.insert(0, _HERE)

import _common as c  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--schema-prefix", required=True)
    ap.add_argument("--date", default=None, help="YYYY-MM-DD (UTC). Default: today in UTC.")
    args = ap.parse_args()

    from pyspark.sql import SparkSession
    spark = SparkSession.builder.getOrCreate()

    cat, prefix = args.catalog, args.schema_prefix
    target = dt.date.fromisoformat(args.date) if args.date else c.utc_today()

    c.ensure_infra(spark, cat, prefix)
    meta = c.load_table(spark, cat, prefix, c.META_TABLE).iloc[0]
    last = dt.date.fromisoformat(str(meta["last_generated_date"]))

    if target < last:
        sys.exit(f"refusing: {target} is earlier than last generated day {last}. "
                 f"Only {last} (re-run) or later dates are supported; run backfill to rebuild.")

    if target == last:
        print(f"re-running {target} (idempotent): rolling state back to before {last}")
        state = c.load_table(spark, cat, prefix, c.PREV_TABLE)
        days = [target]
    else:
        state = c.load_table(spark, cat, prefix, c.STATE_TABLE)
        days = [last + dt.timedelta(days=k) for k in range(1, (target - last).days + 1)]
        print(f"generating {len(days)} day(s): {days[0]} .. {days[-1]}")

    pool = c.store_pool()
    prev = state
    for day in days:
        rng = c.day_rng(day)
        prev = state
        state, crm = c.apply_day_changes(state, day, rng)
        orders = c.make_orders(state, day, rng, pool)
        crm_path = c.landing_file(cat, prefix, "crm_customers", "changes", day)
        ord_path = c.landing_file(cat, prefix, "orders", "orders", day)
        c.write_json_lines(crm, crm_path)
        c.write_json_lines(orders, ord_path)
        print(f"{day}: crm_rows={len(crm)} order_rows={len(orders)} -> {crm_path} , {ord_path}")

    c.save_table(spark, cat, prefix, c.PREV_TABLE, prev)
    c.save_table(spark, cat, prefix, c.STATE_TABLE, state)
    c.save_table(spark, cat, prefix, c.META_TABLE, c.meta_frame(target))
    print(f"DONE last_generated_date={target}")


if __name__ == "__main__":
    main()
