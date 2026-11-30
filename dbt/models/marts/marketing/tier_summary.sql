-- Monthly performance by loyalty tier: revenue, average order value and
-- active customers. Grain: one row per order_month x customer_tier.
-- Revenue and AOV are in USD, converted with lakeside_bronze.fx_rates.
-- Cancelled orders are excluded from revenue and AOV.

with orders as (

    select * from {{ ref('stg_orders') }}

),

customers as (

    select customer_id, customer_tier from {{ ref('stg_customers') }}

),

fx as (

    select currency, usd_rate
    from {{ source('lakeside_bronze', 'fx_rates') }}
    qualify row_number() over (partition by currency order by effective_from desc) = 1

),

order_facts as (

    select
        o.order_month,
        c.customer_tier,
        o.customer_id,
        o.order_id,
        o.net_amount * fx.usd_rate as net_amount_usd
    from orders o
    inner join customers c
        on o.customer_id = c.customer_id
    inner join fx
        on o.currency = fx.currency
    where o.order_status <> 'cancelled'

),

summarised as (

    select
        order_month,
        customer_tier,
        count(distinct order_id)                  as order_count,
        count(distinct customer_id)               as active_customers,
        cast(sum(net_amount_usd) as decimal(18, 2)) as net_revenue,
        round(sum(net_amount_usd) / nullif(count(distinct order_id), 0), 2) as average_order_value

    from order_facts
    group by order_month, customer_tier

)

select * from summarised
