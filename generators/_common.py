"""Shared deterministic generators for the Lakeside Outfitters synthetic demo.

Everything here is fictional. Emails use @example.com only.

Used by:
  backfill.py   one-time rebuild of 90 days + reference CSVs + generator state
  daily_drop.py one day (or catch-up days) of CRM changes and orders, idempotent per date

Determinism: every day uses np.random.default_rng([SEED, 2, ordinal(day)]), so a day
regenerated from the same starting state produces identical output.
"""

import datetime as dt
import os
import uuid

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 50_000
BACKFILL_DAYS = 90
ORDERS_TOTAL = 2_000_000
DAILY_TIER_CHANGES = 150
DAILY_DELETES = 20
DAILY_PROFILE_UPDATES = 830
INVALID_TIER_RATE = 0.004
NULL_TIER_RATE = 0.002
INVALID_TIER_VALUES = ["Gld", "platinum", "VIP"]

TIERS = ["Bronze", "Silver", "Gold", "Platinum"]
TIER_P = [0.55, 0.28, 0.13, 0.04]
TIER_DISCOUNT = {"Bronze": 0.00, "Silver": 0.05, "Gold": 0.10, "Platinum": 0.15}
TIER_POINTS_MULT = {"Bronze": 1.0, "Silver": 1.25, "Gold": 1.5, "Platinum": 2.0}
TIER_POINTS_MEDIAN = {"Bronze": 300, "Silver": 1200, "Gold": 4000, "Platinum": 12000}
TIER_ORDER_WEIGHT = {"Bronze": 1.0, "Silver": 1.0, "Gold": 3.0, "Platinum": 3.0}
TIER_POLICY_EFFECTIVE = "2025-01-01"
# Fixed reporting rates to USD (finance plan rates for FY2026).
FX_TO_USD = {"USD": 1.00, "CAD": 0.73, "EUR": 1.08}
# Relative selection weight for TIER_CHANGE by current tier. Solved so that the
# population mix is a fixed point of "pick by weight, then redraw from TIER_P excluding
# the current tier"; without it Bronze drains over the 90-day window.
TIER_CHANGE_SELECT_WEIGHT = {"Bronze": 0.15, "Silver": 0.24, "Gold": 0.29, "Platinum": 0.32}

REGIONS = ["NA-East", "NA-West", "NA-Central", "EU", "APAC"]
REGION_P = [0.30, 0.22, 0.15, 0.21, 0.12]
REGION_COUNTRY = {
    "NA-East": (["US", "CA"], [0.85, 0.15]),
    "NA-West": (["US"], [1.0]),
    "NA-Central": (["US", "CA"], [0.92, 0.08]),
    "EU": (["DE", "FR", "NL", "IE", "ES"], [0.35, 0.25, 0.15, 0.13, 0.12]),
    "APAC": (["AU", "JP", "SG"], [0.50, 0.30, 0.20]),
}
COUNTRY_CALLING_CODE = {
    "US": "1", "CA": "1", "DE": "49", "FR": "33", "NL": "31",
    "IE": "353", "ES": "34", "AU": "61", "JP": "81", "SG": "65",
}
STORE_COUNTS = {"NA-East": 30, "NA-West": 30, "NA-Central": 20, "EU": 25, "APAC": 15}
STORE_CITIES = {
    "NA-East": ["Boston", "New York", "Philadelphia", "Atlanta", "Charlotte",
                "Miami", "Baltimore", "Pittsburgh", "Richmond", "Buffalo"],
    "NA-West": ["Seattle", "Portland", "San Francisco", "Los Angeles", "San Diego",
                "Sacramento", "Phoenix", "Las Vegas"],
    "NA-Central": ["Chicago", "Dallas", "Houston", "Minneapolis", "Kansas City",
                   "St. Louis", "Denver", "Nashville"],
    "EU": ["Berlin", "Paris", "Amsterdam", "Dublin", "Madrid", "Munich", "Lyon", "Rotterdam"],
    "APAC": ["Sydney", "Tokyo", "Singapore", "Melbourne", "Osaka", "Brisbane"],
}
STORE_SUFFIXES = ["Downtown", "Mall", "Outlet", "Central", "Park"]

CHANNELS = ["web", "store", "app"]
CHANNEL_P = [0.55, 0.30, 0.15]
STATUSES = ["COMPLETED", "RETURNED", "CANCELLED"]
STATUS_P = [0.92, 0.06, 0.02]
ITEM_COUNTS = [1, 2, 3, 4, 5, 6, 7, 8]
ITEM_COUNT_P = [0.38, 0.24, 0.14, 0.09, 0.06, 0.04, 0.03, 0.02]
# Monday=0 ... Sunday=6 (datetime.weekday())
WEEKDAY_MULT = [0.90, 0.92, 0.95, 1.00, 1.12, 1.30, 1.18]
HOUR_WEIGHTS = [1.0, 0.5, 0.4, 0.3, 0.3, 0.4, 0.8, 1.2, 1.8, 2.2, 2.6, 3.0,
                3.2, 3.0, 2.8, 2.7, 2.8, 3.0, 3.4, 3.6, 3.2, 2.4, 1.8, 1.2]
HOUR_P = np.array(HOUR_WEIGHTS) / sum(HOUR_WEIGHTS)

FIRST_NAMES = [
    "Ava", "Liam", "Noah", "Mia", "Ethan", "Zoe", "Lucas", "Priya", "Mateo", "Hana",
    "Omar", "Sofia", "Jonah", "Lena", "Kai", "Amara", "Diego", "Ingrid", "Ravi", "Chloe",
    "Mason", "Yuki", "Elif", "Tomas", "Nadia", "Felix", "Aisha", "Oliver", "Leah", "Samuel",
    "Maya", "Hugo", "Ines", "Arjun", "Clara", "Theo", "Freya", "Kenji", "Rosa", "Ezra", "Juno",
]
LAST_NAMES = [
    "Carter", "Nguyen", "Patel", "Rossi", "Kim", "Okafor", "Schmidt", "Martin", "Silva",
    "Tanaka", "Haddad", "Brooks", "Larsen", "Moreau", "Quinn", "Alvarez", "Novak", "Chen",
    "Fischer", "Reyes", "Dubois", "Ahmed", "Walsh", "Ito", "Kowalski", "Mendes", "Bauer",
    "Lindqvist", "Park", "Sato",
]

CRM_COLUMNS = [
    "customer_id", "email", "first_name", "last_name", "phone", "signup_date",
    "region", "country", "customer_tier", "loyalty_points", "marketing_opt_in",
    "change_type", "updated_at",
]
ORDER_COLUMNS = [
    "order_id", "customer_id", "order_ts", "channel", "store_id", "currency",
    "gross_amount", "discount_amount", "net_amount", "item_count", "status",
]

STATE_TABLE = "_generator_state"
PREV_TABLE = "_generator_state_prev"
META_TABLE = "_generator_meta"


# ---------------------------------------------------------------- paths and infra

def utc_today():
    return dt.datetime.now(dt.timezone.utc).date()


def utc_now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def volume_root(catalog, prefix, volume):
    return f"/Volumes/{catalog}/{prefix}_landing/{volume}"


def landing_file(catalog, prefix, folder, stem, day):
    """crm_customers/YYYY/MM/DD/changes_YYYYMMDD.json  or  orders/YYYY/MM/DD/orders_YYYYMMDD.json"""
    return (f"{volume_root(catalog, prefix, folder)}/{day:%Y}/{day:%m}/{day:%d}/"
            f"{stem}_{day:%Y%m%d}.json")


def ensure_infra(spark, catalog, prefix):
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{prefix}_landing")
    for vol in ("crm_customers", "orders", "reference"):
        spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalog}.{prefix}_landing.{vol}")


def save_table(spark, catalog, prefix, name, pdf):
    (spark.createDataFrame(pdf)
        .write.mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(f"{catalog}.{prefix}_landing.{name}"))


def load_table(spark, catalog, prefix, name):
    return spark.table(f"{catalog}.{prefix}_landing.{name}").toPandas().reset_index(drop=True)


def meta_frame(last_generated):
    return pd.DataFrame([{
        "seed": SEED,
        "n_customers": N_CUSTOMERS,
        "backfill_days": BACKFILL_DAYS,
        "last_generated_date": last_generated.isoformat(),
        "updated_at_utc": utc_now_iso(),
    }])


def clear_files(root):
    """Delete every file under root, keeping root itself (a volume root cannot be removed).
    Empty subdirectories are removed where the volume allows it."""
    if not os.path.isdir(root):
        os.makedirs(root, exist_ok=True)
        return 0
    removed = 0
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for name in filenames:
            os.remove(os.path.join(dirpath, name))
            removed += 1
        if dirpath != root:
            try:
                os.rmdir(dirpath)
            except OSError:
                pass
    return removed


def write_json_lines(df, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(df.to_json(orient="records", lines=True, force_ascii=True))


# ---------------------------------------------------------------- randomness

def _rng(*tags):
    return np.random.default_rng([SEED, *tags])


def day_rng(day):
    return _rng(2, day.toordinal())


# ---------------------------------------------------------------- reference data

def build_stores():
    rng = _rng(3)
    rows = []
    n = 0
    for region in REGIONS:
        cities = STORE_CITIES[region]
        for k in range(STORE_COUNTS[region]):
            n += 1
            city = cities[k % len(cities)]
            suffix = STORE_SUFFIXES[(k // len(cities)) % len(STORE_SUFFIXES)]
            opened = dt.date(2005, 1, 1) + dt.timedelta(days=int(rng.integers(0, 7500)))
            rows.append({
                "store_id": f"S{n:03d}",
                "store_name": f"Lakeside {city} {suffix}",
                "region": region,
                "opened_date": opened.isoformat(),
            })
    return pd.DataFrame(rows, columns=["store_id", "store_name", "region", "opened_date"])


def build_tier_policy():
    return pd.DataFrame([{
        "customer_tier": t,
        "discount_rate": TIER_DISCOUNT[t],
        "points_multiplier": TIER_POINTS_MULT[t],
        "effective_from": TIER_POLICY_EFFECTIVE,
    } for t in TIERS])


def build_fx_rates():
    return pd.DataFrame([{
        "currency": cur,
        "usd_rate": rate,
        "effective_from": TIER_POLICY_EFFECTIVE,
    } for cur, rate in FX_TO_USD.items()])


def store_pool():
    stores = build_stores()
    pool = {}
    for region in REGIONS:
        ids = stores.loc[stores["region"] == region, "store_id"].to_numpy(dtype=object)
        ranks = np.arange(1, len(ids) + 1, dtype=float)
        w = 1.0 / ranks ** 0.8  # Zipf-like skew: a few stores take most store orders
        pool[region] = (ids, w / w.sum())
    return pool


# ---------------------------------------------------------------- customer universe

def _phones(country, rng):
    n = len(country)
    a = rng.integers(100, 1000, size=n)
    b = rng.integers(1000, 10000, size=n)
    return np.array([f"+{COUNTRY_CALLING_CODE[c]}-555-{x}-{y}"
                     for c, x, y in zip(country, a, b)], dtype=object)


def build_universe(end_date):
    """50,000 customers. State columns mirror what the daily job needs."""
    rng = _rng(1)
    n = N_CUSTOMERS
    cust_num = np.arange(1, n + 1, dtype=np.int64)

    region = rng.choice(REGIONS, size=n, p=REGION_P).astype(object)
    country = np.empty(n, dtype=object)
    for r in REGIONS:
        m = region == r
        opts, p = REGION_COUNTRY[r]
        country[m] = rng.choice(opts, size=int(m.sum()), p=p)

    # Skewed toward recent signups: beta(1, 2.5) over the last 6 years (2190 days)
    days_ago = np.floor(2190 * rng.beta(1.0, 2.5, size=n)).astype(np.int64)
    signup = (pd.Timestamp(end_date) - pd.to_timedelta(days_ago, unit="D")).strftime("%Y-%m-%d")

    first = rng.choice(FIRST_NAMES, size=n).astype(object)
    last = rng.choice(LAST_NAMES, size=n).astype(object)
    customer_id = np.array([f"C{i:07d}" for i in cust_num], dtype=object)
    email = np.array([f"{f.lower()}.{l.lower()}.{i}@example.com"
                      for f, l, i in zip(first, last, cust_num)], dtype=object)

    tier = rng.choice(TIERS, size=n, p=TIER_P).astype(object)
    median = np.array([TIER_POINTS_MEDIAN[t] for t in tier], dtype=float)
    points = np.round(median * rng.lognormal(0.0, 0.6, size=n)).astype(np.int64)
    opt_in = rng.random(n) < 0.70
    phone = _phones(country, rng)

    heavy = np.zeros(n, dtype=bool)
    heavy[rng.permutation(n)[: int(round(0.30 * n))]] = True  # 30% of customers drive 85% of orders

    return pd.DataFrame({
        "cust_num": cust_num,
        "customer_id": customer_id,
        "email": email,
        "first_name": first,
        "last_name": last,
        "phone": phone,
        "signup_date": np.asarray(signup, dtype=object),
        "region": region,
        "country": country,
        "customer_tier": tier,
        "loyalty_points": points,
        "marketing_opt_in": opt_in,
        "heavy": heavy,
        "active": np.ones(n, dtype=bool),
    })


# ---------------------------------------------------------------- CRM rows

def _ts(day, rng, n):
    secs = rng.integers(0, 86400, size=n)
    ts = pd.Timestamp(day) + pd.to_timedelta(secs, unit="s")
    return np.asarray(ts.strftime("%Y-%m-%dT%H:%M:%SZ"), dtype=object)


def _inject_tier_defects(tiers, rng):
    """Planted defects: 0.4% invalid tier strings, 0.2% null tier. State keeps the true tier."""
    out = np.array(tiers, dtype=object)
    u = rng.random(len(out))
    bad = u < INVALID_TIER_RATE
    nul = (u >= INVALID_TIER_RATE) & (u < INVALID_TIER_RATE + NULL_TIER_RATE)
    out[bad] = np.asarray(rng.choice(INVALID_TIER_VALUES, size=int(bad.sum())), dtype=object)
    out[nul] = None
    return out


def emit_crm(rows, change_type, day, rng):
    n = len(rows)
    return pd.DataFrame({
        "customer_id": rows["customer_id"].to_numpy(dtype=object),
        "email": rows["email"].to_numpy(dtype=object),
        "first_name": rows["first_name"].to_numpy(dtype=object),
        "last_name": rows["last_name"].to_numpy(dtype=object),
        "phone": rows["phone"].to_numpy(dtype=object),
        "signup_date": rows["signup_date"].to_numpy(dtype=object),
        "region": rows["region"].to_numpy(dtype=object),
        "country": rows["country"].to_numpy(dtype=object),
        "customer_tier": _inject_tier_defects(rows["customer_tier"].to_numpy(dtype=object), rng),
        "loyalty_points": rows["loyalty_points"].to_numpy(dtype=np.int64),
        "marketing_opt_in": rows["marketing_opt_in"].to_numpy(dtype=bool),
        "change_type": np.full(n, change_type, dtype=object),
        "updated_at": _ts(day, rng, n),
    }, columns=CRM_COLUMNS)


def apply_day_changes(state, day, rng):
    """Returns (new_state, crm_rows) for one day. Input state is not mutated."""
    state = state.copy()
    active_idx = np.flatnonzero(state["active"].to_numpy())
    n_tier = int(rng.poisson(DAILY_TIER_CHANGES))
    n_del = int(rng.poisson(DAILY_DELETES))
    n_prof = int(rng.poisson(DAILY_PROFILE_UPDATES))

    # TIER_CHANGE candidates are weighted by current tier (solved so the population mix
    # stays at TIER_P: Bronze is picked least, Platinum most). The new tier is then drawn
    # from TIER_P excluding the current tier.
    tier_now = state["customer_tier"].to_numpy(dtype=object)[active_idx]
    pw = np.array([TIER_CHANGE_SELECT_WEIGHT[t] for t in tier_now], dtype=float)
    tier_idx = rng.choice(active_idx, size=n_tier, replace=False, p=pw / pw.sum())
    rest = np.setdiff1d(active_idx, tier_idx, assume_unique=True)
    others = rng.choice(rest, size=n_del + n_prof, replace=False)
    del_idx = others[:n_del]
    prof_idx = others[n_del:]

    pos = np.array([TIERS.index(t) for t in state.loc[tier_idx, "customer_tier"]], dtype=np.int64)
    new_pos = rng.choice(len(TIERS), size=n_tier, p=TIER_P)
    while True:
        same = new_pos == pos
        if not same.any():
            break
        new_pos[same] = rng.choice(len(TIERS), size=int(same.sum()), p=TIER_P)
    new_tier = np.array(TIERS, dtype=object)[new_pos]
    state.loc[tier_idx, "customer_tier"] = new_tier

    # DELETE: customer leaves the active pool (no more orders)
    state.loc[del_idx, "active"] = False

    # PROFILE_UPDATE: loyalty points accrue; one of marketing toggle / phone / last name changes
    n_p = len(prof_idx)
    tiers_p = state.loc[prof_idx, "customer_tier"].to_numpy(dtype=object)
    mult = np.array([TIER_POINTS_MULT[t] for t in tiers_p], dtype=float)
    earned = np.round(rng.poisson(12, size=n_p) * mult).astype(np.int64)
    state.loc[prof_idx, "loyalty_points"] = state.loc[prof_idx, "loyalty_points"].to_numpy() + earned
    kind = rng.random(n_p)
    mk = prof_idx[kind < 0.35]
    ph = prof_idx[(kind >= 0.35) & (kind < 0.70)]
    ln = prof_idx[kind >= 0.70]
    state.loc[mk, "marketing_opt_in"] = ~state.loc[mk, "marketing_opt_in"].to_numpy(dtype=bool)
    if len(ph):
        state.loc[ph, "phone"] = _phones(state.loc[ph, "country"].to_numpy(dtype=object), rng)
    if len(ln):
        state.loc[ln, "last_name"] = np.asarray(
            rng.choice(LAST_NAMES, size=len(ln)), dtype=object)

    crm = pd.concat([
        emit_crm(state.loc[tier_idx], "TIER_CHANGE", day, rng),
        emit_crm(state.loc[del_idx], "DELETE", day, rng),
        emit_crm(state.loc[prof_idx], "PROFILE_UPDATE", day, rng),
    ], ignore_index=True)
    crm = crm.sort_values("updated_at", kind="stable").reset_index(drop=True)
    return state.reset_index(drop=True), crm


# ---------------------------------------------------------------- orders

def make_orders(state, day, rng, pool=None):
    """Orders for one day, driven by the state's current tiers (discount and order weight)."""
    pool = pool or store_pool()
    w_day = WEEKDAY_MULT[day.weekday()] / (sum(WEEKDAY_MULT) / 7.0)
    n = int(round(ORDERS_TOTAL / BACKFILL_DAYS * w_day))

    active = state["active"].to_numpy(dtype=bool)
    tiers_all = state["customer_tier"].to_numpy(dtype=object)
    mult = np.array([TIER_ORDER_WEIGHT[t] for t in tiers_all], dtype=float)
    base = active * mult
    heavy = state["heavy"].to_numpy(dtype=bool)
    p_h = base * heavy
    p_l = base * (~heavy)
    n_h = int(rng.binomial(n, 0.85))  # 85% of orders from the heavy 30%
    idx_h = rng.choice(len(state), size=n_h, p=p_h / p_h.sum())
    idx_l = rng.choice(len(state), size=n - n_h, p=p_l / p_l.sum())
    cust = np.concatenate([idx_h, idx_l])
    rng.shuffle(cust)

    tier = tiers_all[cust]
    region = state["region"].to_numpy(dtype=object)[cust]
    country = state["country"].to_numpy(dtype=object)[cust]
    customer_id = state["customer_id"].to_numpy(dtype=object)[cust]

    hours = rng.choice(24, size=n, p=HOUR_P)
    secs = hours * 3600 + rng.integers(0, 3600, size=n)
    order_ts = np.asarray(
        (pd.Timestamp(day) + pd.to_timedelta(secs, unit="s")).strftime("%Y-%m-%dT%H:%M:%SZ"),
        dtype=object)

    channel = np.asarray(rng.choice(CHANNELS, size=n, p=CHANNEL_P), dtype=object)
    store_id = np.full(n, None, dtype=object)
    is_store = channel == "store"
    for r in REGIONS:
        m = is_store & (region == r)
        k = int(m.sum())
        if k:
            ids, p = pool[r]
            store_id[m] = np.asarray(rng.choice(ids, size=k, p=p), dtype=object)

    currency = np.where(country == "CA", "CAD", np.where(region == "EU", "EUR", "USD")).astype(object)

    item_count = rng.choice(ITEM_COUNTS, size=n, p=ITEM_COUNT_P).astype(np.int64)
    unit_price = rng.lognormal(np.log(28.0), 0.55, size=n)
    gross = np.round(item_count * unit_price, 2)
    rate = np.array([TIER_DISCOUNT[t] for t in tier], dtype=float)
    discount = np.round(gross * rate, 2)
    net = np.round(gross - discount, 2)
    status = np.asarray(rng.choice(STATUSES, size=n, p=STATUS_P), dtype=object)

    raw = rng.bytes(16 * n)
    order_id = np.array([str(uuid.UUID(bytes=raw[i:i + 16], version=4))
                         for i in range(0, 16 * n, 16)], dtype=object)

    return pd.DataFrame({
        "order_id": order_id,
        "customer_id": customer_id,
        "order_ts": order_ts,
        "channel": channel,
        "store_id": store_id,
        "currency": currency,
        "gross_amount": gross,
        "discount_amount": discount,
        "net_amount": net,
        "item_count": item_count,
        "status": status,
    }, columns=ORDER_COLUMNS)
