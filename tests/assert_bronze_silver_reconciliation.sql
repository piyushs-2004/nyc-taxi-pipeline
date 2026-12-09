-- Reconciliation test: Silver row count must be within 15% of Bronze
-- (some filtering is expected due to business-rule exclusions, but not drastic)
-- Fails if the delta is outside the expected band

with bronze_count as (
    select count(*) as n_bronze from {{ ref('bronze_yellow_taxi') }}
),
silver_count as (
    select count(*) as n_silver from {{ ref('stg_taxi_trips') }}
),
check_row as (
    select
        b.n_bronze,
        s.n_silver,
        (b.n_bronze - s.n_silver) * 1.0 / nullif(b.n_bronze, 0) as filter_ratio
    from bronze_count b
    cross join silver_count s
)
select *
from check_row
where filter_ratio > 0.15
   or filter_ratio < 0
