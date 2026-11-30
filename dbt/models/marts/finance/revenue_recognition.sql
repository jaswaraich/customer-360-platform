-- Order-level net revenue with the tier-based discount accrual.
-- The accrual uses the tier_policy row that was effective on the order date
-- (latest effective_from on or before order_date). Grain: one row per order.
-- Amounts are kept in order currency and converted to USD with lakeside_bronze.fx_rates.

with orders as (

    select * from {{ ref('stg_orders') }}

),

customers as (

    select customer_id, customer_tier from {{ ref('stg_customers') }}

),

policy as (

    select
        customer_tier,
        discount_rate,
        points_multiplier,
        effective_from
    from {{ source('lakeside_bronze', 'tier_policy') }}

),

fx as (

    select currency, usd_rate
    from {{ source('lakeside_bronze', 'fx_rates') }}
    qualify row_number() over (partition by currency order by effective_from desc) = 1

),

order_with_tier as (

    select
        o.order_id,
        o.customer_id,
        c.customer_tier,
        o.order_date,
        o.order_month,
        o.currency,
        o.gross_amount,
        o.discount_amount,
        o.net_amount,
        fx.usd_rate
    from orders o
    inner join customers c
        on o.customer_id = c.customer_id
    inner join fx
        on o.currency = fx.currency
    where o.order_status <> 'cancelled'

),

with_policy as (

    select
        t.*,
        p.discount_rate,
        p.points_multiplier,
        p.effective_from
    from order_with_tier t
    left join policy p
        on t.customer_tier = p.customer_tier
       and p.effective_from <= t.order_date
    qualify row_number() over (
        partition by t.order_id
        order by p.effective_from desc
    ) = 1

),

accrued as (

    select
        order_id,
        customer_id,
        customer_tier,
        order_date,
        order_month,
        currency,
        gross_amount,
        discount_amount,
        net_amount,
        coalesce(discount_rate, 0)                                  as tier_discount_rate,
        round(net_amount * coalesce(discount_rate, 0), 2)           as tier_discount_accrual,
        round(net_amount - net_amount * coalesce(discount_rate, 0), 2) as net_revenue_after_accrual,
        coalesce(points_multiplier, 1)                              as points_multiplier,
        usd_rate                                                    as fx_rate_to_usd,
        round(net_amount * usd_rate, 2)                             as net_amount_usd,
        round((net_amount - net_amount * coalesce(discount_rate, 0)) * usd_rate, 2) as net_revenue_after_accrual_usd

    from with_policy

)

select * from accrued
