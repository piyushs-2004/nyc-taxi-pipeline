{{
    config(
        materialized='table',
        tags=['gold', 'aggregate', 'daily']
    )
}}

-- Gold aggregate: daily revenue and volume by pickup borough

select
    f.pickup_date,
    z.borough                                   as pickup_borough,
    count(*)                                    as trip_count,
    sum(f.passenger_count)                      as total_passengers,
    round(sum(f.trip_distance_miles), 2)        as total_miles,
    round(sum(f.total_amount), 2)               as total_revenue,
    round(avg(f.total_amount), 2)               as avg_fare,
    round(avg(f.tip_pct), 4)                    as avg_tip_pct,
    round(avg(f.trip_duration_minutes), 1)      as avg_duration_min
from {{ ref('fct_trips') }} f
inner join {{ ref('dim_zones') }} z on z.zone_key = f.pickup_zone_key
group by 1, 2
