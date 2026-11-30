-- Order fact at header grain, with normalised dates and amounts.

with source as (

    select * from {{ source('lakeside_silver', 'orders') }}

),

renamed as (

    select
        order_id,
        customer_id,
        order_ts,
        cast(order_ts as date)                    as order_date,
        date_trunc('month', order_ts)             as order_month,
        lower(trim(channel))                      as channel,
        store_id,
        upper(trim(currency))                     as currency,
        cast(gross_amount as decimal(18, 2))      as gross_amount,
        cast(coalesce(discount_amount, 0) as decimal(18, 2)) as discount_amount,
        cast(net_amount as decimal(18, 2))        as net_amount,
        coalesce(item_count, 0)                   as item_count,
        lower(trim(status))                       as order_status

    from source

)

select * from renamed
