-- Custom test: no negative or zero fares should ever land in Silver
-- Fails if any rows are returned

select
    trip_natural_key,
    pickup_ts,
    fare_amount,
    total_amount
from {{ ref('stg_taxi_trips') }}
where fare_amount <= 0
   or total_amount <= 0
