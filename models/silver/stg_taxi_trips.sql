{{
    config(
        materialized='incremental',
        unique_key='trip_natural_key',
        incremental_strategy='merge',
        merge_exclude_columns=['ingested_at'],
        tags=['silver', 'daily']
    )
}}

-- Silver layer: cleaned, deduplicated, business-rule-filtered trips

with source as (
    select *
    from {{ ref('bronze_yellow_taxi') }}

    {% if is_incremental() %}
        where ingested_at > (select coalesce(max(ingested_at), '1900-01-01'::timestamp) from {{ this }})
    {% endif %}
),

cleaned as (
    select
        trip_natural_key,
        vendor_id,
        pickup_ts,
        dropoff_ts,
        datediff('minute', pickup_ts, dropoff_ts)   as trip_duration_minutes,
        passenger_count,
        trip_distance_miles,
        pickup_location_id,
        dropoff_location_id,
        fare_amount,
        tip_amount,
        total_amount,
        case payment_type_code
            when 1 then 'Credit Card'
            when 2 then 'Cash'
            when 3 then 'No Charge'
            when 4 then 'Dispute'
            when 5 then 'Unknown'
            when 6 then 'Voided'
            else 'Other'
        end                                          as payment_method,
        ingested_at
    from source
),

filtered as (
    select *
    from cleaned
    where fare_amount > 0
      and total_amount > 0
      and trip_distance_miles > 0
      and trip_distance_miles < 200          -- discard GPS glitches
      and trip_duration_minutes between 1 and 720   -- 1 min to 12 hrs
      and passenger_count between 1 and 6
)

select *
from filtered
