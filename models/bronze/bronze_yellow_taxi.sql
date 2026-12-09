{{
    config(
        materialized='table',
        tags=['bronze', 'daily']
    )
}}

-- Bronze layer: minimal transformation on raw source
-- Purpose: typed columns, light cleansing, add ingestion metadata

select
    cast(VendorID as integer)                           as vendor_id,
    cast(tpep_pickup_datetime as timestamp_ntz)         as pickup_ts,
    cast(tpep_dropoff_datetime as timestamp_ntz)        as dropoff_ts,
    cast(passenger_count as integer)                    as passenger_count,
    cast(trip_distance as decimal(10,2))                as trip_distance_miles,
    cast(PULocationID as integer)                       as pickup_location_id,
    cast(DOLocationID as integer)                       as dropoff_location_id,
    cast(fare_amount as decimal(10,2))                  as fare_amount,
    cast(tip_amount as decimal(10,2))                   as tip_amount,
    cast(total_amount as decimal(10,2))                 as total_amount,
    cast(payment_type as integer)                       as payment_type_code,
    _ingested_at                                        as ingested_at,

    -- Natural-key surrogate for deduplication in Silver
    {{ dbt_utils.generate_surrogate_key([
        'VendorID',
        'tpep_pickup_datetime',
        'tpep_dropoff_datetime',
        'PULocationID',
        'DOLocationID',
        'total_amount'
    ]) }} as trip_natural_key

from {{ source('raw', 'yellow_tripdata') }}
