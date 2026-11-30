-- Monthly performance by loyalty tier: revenue, average order value and
-- active customers. Grain: one row per order_month x customer_tier x currency.
-- Orders are not FX-converted (no rate table exists), so currency is part of
-- the grain and revenue is never summed across currencies.
-- Cancelled orders are excluded from revenue and AOV.

with orders as (

    select * from {{ ref('stg_orders') }}

),

customers as (

    select customer_id, customer_tier from {{ ref('stg_customers') }}

),

order_facts as (

    select
        o.order_month,
        c.customer_tier,
        o.currency,
        o.customer_id,
        o.order_id,
        o.net_amount
    from orders o
    inner join customers c
        on o.customer_id = c.customer_id
    where o.order_status <> 'cancelled'

),

summarised as (

    select
        order_month,
        customer_tier,
        currency,
        count(distinct order_id)                  as order_count,
        count(distinct customer_id)               as active_customers,
        sum(net_amount)                           as net_revenue,
        round(sum(net_amount) / nullif(count(distinct order_id), 0), 2) as average_order_value

    from order_facts
    group by order_month, customer_tier, currency

)

select * from summarised
