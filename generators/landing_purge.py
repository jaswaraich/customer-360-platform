"""Delete landing files older than N days from the generated CRM and orders volumes.

Only touches crm_customers and orders, only files named changes_YYYYMMDD.json or
orders_YYYYMMDD.json under YYYY/MM/DD partitions. Never touches reference.

Usage:
  landing_purge.py --catalog CAT --schema-prefix PREFIX [--retain-days 7] [--dry-run]
"""

import argparse
import datetime as dt
import os
import re
import sys

try:
    _HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # notebook execution
    _HERE = os.getcwd()
sys.path.insert(0, _HERE)

import _common as c  # noqa: E402

FILE_RE = re.compile(r"^(changes|orders)_(\d{8})\.json$")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--schema-prefix", required=True)
    ap.add_argument("--retain-days", type=int, default=7)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cutoff = c.utc_today() - dt.timedelta(days=args.retain_days)
    print(f"purging partitions older than {cutoff} (retain {args.retain_days} days) dry_run={args.dry_run}")

    deleted = 0
    kept = 0
    for folder in ("crm_customers", "orders"):
        root = c.volume_root(args.catalog, args.schema_prefix, folder)
        if not os.path.isdir(root):
            sys.exit(f"missing volume folder: {root}")
        for dirpath, _dirnames, filenames in os.walk(root):
            rel = os.path.relpath(dirpath, root)
            parts = [] if rel == "." else rel.split(os.sep)
            if len(parts) != 3 or not all(p.isdigit() for p in parts):
                continue  # only YYYY/MM/DD partitions are candidates
            part_day = dt.date(int(parts[0]), int(parts[1]), int(parts[2]))
            for name in filenames:
                m = FILE_RE.match(name)
                if not m:
                    kept += 1
                    continue
                if part_day < cutoff:
                    path = os.path.join(dirpath, name)
                    if args.dry_run:
                        print(f"would delete {path}")
                    else:
                        os.remove(path)
                    deleted += 1
                else:
                    kept += 1
            if part_day < cutoff and not args.dry_run and not os.listdir(dirpath):
                try:
                    os.rmdir(dirpath)
                except OSError:
                    pass  # volume may not support directory removal; empty dirs are harmless
    print(f"done deleted={deleted} kept={kept}")


if __name__ == "__main__":
    main()
