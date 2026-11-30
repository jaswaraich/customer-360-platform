"""One-time backfill for the Lakeside Outfitters synthetic demo.

Writes, under /Volumes/<catalog>/<prefix>_landing/:
  crm_customers/YYYY/MM/DD/changes_YYYYMMDD.json   (day 1 = 50k CREATE rows, then daily changes)
  orders/YYYY/MM/DD/orders_YYYYMMDD.json           (~2M orders over the window)
  reference/stores/stores.csv                      (120 stores)
  reference/tier_policy/tier_policy.csv            (4 tiers)
  reference/_BACKFILL_DONE                         (written last)

Generator state (Delta, in <prefix>_landing):
  _generator_state        customer universe with current tier, as of the last generated day
  _generator_state_prev   state as of the day BEFORE the last generated day (daily_drop rollback)
  _generator_meta         seed, sizes, last_generated_date

Deterministic (seed 42). Rebuilds from scratch: clears crm_customers and orders first.
Runs as a serverless Python task. Parameters are required; nothing is defaulted to a catalog.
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
    ap.add_argument("--end-date", default=None,
                    help="Last day covered, YYYY-MM-DD (UTC). Default: today in UTC.")
    args = ap.parse_args()

    from pyspark.sql import SparkSession
    spark = SparkSession.builder.getOrCreate()

    cat, prefix = args.catalog, args.schema_prefix
    end = dt.date.fromisoformat(args.end_date) if args.end_date else c.utc_today()
    days = [end - dt.timedelta(days=c.BACKFILL_DAYS - 1 - i) for i in range(c.BACKFILL_DAYS)]
    print(f"backfill {days[0]} .. {days[-1]} ({len(days)} days) into {cat}.{prefix}_landing")

    c.ensure_infra(spark, cat, prefix)

    # Clean rebuild of the generated landing folders; drop the marker so waiters cannot see a stale one.
    ref = c.volume_root(cat, prefix, "reference")
    marker = f"{ref}/_BACKFILL_DONE"
    if os.path.exists(marker):
        os.remove(marker)
    for folder in ("crm_customers", "orders"):
        removed = c.clear_files(c.volume_root(cat, prefix, folder))
        print(f"cleared {removed} existing files from {folder}")

    # Reference CSVs, each in its own subfolder for Auto Loader
    os.makedirs(f"{ref}/stores", exist_ok=True)
    os.makedirs(f"{ref}/tier_policy", exist_ok=True)
    os.makedirs(f"{ref}/fx_rates", exist_ok=True)
    c.build_stores().to_csv(f"{ref}/stores/stores.csv", index=False)
    c.build_tier_policy().to_csv(f"{ref}/tier_policy/tier_policy.csv", index=False)
    c.build_fx_rates().to_csv(f"{ref}/fx_rates/fx_rates.csv", index=False)
    print("reference CSVs written")

    pool = c.store_pool()
    state = c.build_universe(end)
    prev = None
    totals = {"crm": 0, "orders": 0}
    for i, day in enumerate(days):
        rng = c.day_rng(day)
        if i == 0:
            crm = c.emit_crm(state, "CREATE", day, rng)
        else:
            if i == len(days) - 1:
                prev = state  # state before the final day, used for daily_drop rollback
            state, crm = c.apply_day_changes(state, day, rng)
        orders = c.make_orders(state, day, rng, pool)

        c.write_json_lines(crm, c.landing_file(cat, prefix, "crm_customers", "changes", day))
        c.write_json_lines(orders, c.landing_file(cat, prefix, "orders", "orders", day))
        totals["crm"] += len(crm)
        totals["orders"] += len(orders)
        if i % 10 == 0 or i == len(days) - 1:
            print(f"{day}: crm={len(crm)} orders={len(orders)} "
                  f"running crm={totals['crm']} orders={totals['orders']}")

    c.save_table(spark, cat, prefix, c.STATE_TABLE, state)
    c.save_table(spark, cat, prefix, c.PREV_TABLE, prev)
    c.save_table(spark, cat, prefix, c.META_TABLE, c.meta_frame(end))
    print(f"state tables written; last_generated_date={end}")

    with open(marker, "w", encoding="utf-8") as fh:
        fh.write(f"backfill complete {c.utc_now_iso()} window={days[0]}..{days[-1]} "
                 f"crm_rows={totals['crm']} order_rows={totals['orders']}\n")
    print(f"DONE crm_rows={totals['crm']} order_rows={totals['orders']} marker={marker}")


if __name__ == "__main__":
    main()
