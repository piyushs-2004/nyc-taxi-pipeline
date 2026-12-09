{{
    config(
        materialized='incremental',
        unique_key='trip_key',
        incremental_strategy='merge',
        cluster_by=['pickup_date'],
        tags=['gold', 'fact', 'daily']
    )
}}

-- Gold fact: enriched trip facts with FKs to conformed dimensions

with trips as (
    select *
    from {{ ref('stg_taxi_trips') }}

    {% if is_incremental() %}
        where ingested_at > (select coalesce(max(ingested_at), '1900-01-01'::timestamp) from {{ this }})
    {% endif %}
),

enriched as (
    select
        t.trip_natural_key                                  as trip_key,

        -- Date FK
        {{ dbt_utils.generate_surrogate_key(['cast(t.pickup_ts as date)']) }} as pickup_date_key,
        cast(t.pickup_ts as date)                            as pickup_date,

        -- Zone FKs
        pu.zone_key                                          as pickup_zone_key,
        do_zone.zone_key                                     as dropoff_zone_key,

        -- Degenerate attributes
        t.vendor_id,
        t.payment_method,

        -- Timestamps
        t.pickup_ts,
        t.dropoff_ts,

        -- Measures
        t.passenger_count,
        t.trip_distance_miles,
        t.trip_duration_minutes,
        t.fare_amount,
        t.tip_amount,
        t.total_amount,
        round(t.tip_amount / nullif(t.fare_amount, 0), 4)    as tip_pct,
        round(t.total_amount / nullif(t.trip_distance_miles, 0), 2) as revenue_per_mile,

        t.ingested_at
    from trips t
    left join {{ ref('dim_zones') }} pu       on pu.location_id = t.pickup_location_id
    left join {{ ref('dim_zones') }} do_zone  on do_zone.location_id = t.dropoff_location_id
)

select * from enriched
