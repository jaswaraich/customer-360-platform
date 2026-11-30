-- Customer dimension. Direct identifiers (email, phone, names) are deliberately
-- not carried into marts; only the attributes analysts need are exposed here.

with source as (

    select * from {{ source('lakeside_silver', 'customers') }}

),

renamed as (

    select
        customer_id,
        signup_date,
        upper(trim(region))      as region,
        upper(trim(country))     as country,
        trim(customer_tier)      as customer_tier,
        coalesce(loyalty_points, 0) as loyalty_points,
        coalesce(marketing_opt_in, false) as marketing_opt_in,
        updated_at

    from source

)

select * from renamed
