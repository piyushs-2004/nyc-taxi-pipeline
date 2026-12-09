{{
    config(
        materialized='table',
        tags=['silver', 'reference']
    )
}}

-- Silver layer: cleaned taxi zone reference (from seed)

select
    cast(LocationID as integer)     as location_id,
    trim(Borough)                   as borough,
    trim(Zone)                      as zone_name,
    trim(service_zone)              as service_zone
from {{ ref('taxi_zone_lookup') }}
where LocationID is not null
