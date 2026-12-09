-- Custom test: trip duration must be between 1 minute and 12 hours
-- Guards against GPS or ingestion anomalies

select
    trip_natural_key,
    pickup_ts,
    dropoff_ts,
    trip_duration_minutes
from {{ ref('stg_taxi_trips') }}
where trip_duration_minutes not between 1 and 720
