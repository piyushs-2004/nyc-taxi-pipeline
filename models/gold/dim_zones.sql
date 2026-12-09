{{
    config(
        materialized='table',
        tags=['gold', 'dimension']
    )
}}

-- Gold dimension: taxi zones (conformed dimension used across facts)

select
    {{ dbt_utils.generate_surrogate_key(['location_id']) }} as zone_key,
    location_id,
    borough,
    zone_name,
    service_zone,
    current_timestamp() as last_refreshed_at
from {{ ref('stg_taxi_zones') }}
