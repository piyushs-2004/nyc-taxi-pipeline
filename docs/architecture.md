# Architecture notes

## Design choices

### Why Medallion?
The Bronze / Silver / Gold layering gives each stage a clear contract:

- **Bronze** is a faithful typed copy of the source. If an upstream vendor sends bad data, we can replay transformations without re-downloading.
- **Silver** is where business rules live. Dedup, filtering, standardization, and FK validation all happen here.
- **Gold** is read-optimized for BI and downstream consumers. Facts and conformed dimensions, plus pre-aggregated marts for common questions.

Separating these makes incident recovery much faster — a bad model change in Gold can be rebuilt without re-ingesting.

### Why incremental?
Full refreshes of NYC taxi data would process ~3M rows/month. Incremental models key off `ingested_at` and merge on the natural surrogate key, keeping each daily run under 60 seconds in a `COMPUTE_WH` small warehouse.

### Why conformed dimensions?
`dim_zones` and `dim_dates` are shared across any future fact tables (`fct_trips`, future `fct_fares`, `fct_driver_performance`, etc.). Centralizing them avoids divergent definitions of "zone" or "weekend."

### Why both `dbt test` and custom tests?
Generic tests (`not_null`, `unique`, `relationships`) cover structural integrity. Custom SQL tests under `/tests` handle domain rules — negative fares, impossible trip durations, Bronze→Silver reconciliation drift.

### Reconciliation strategy
`assert_bronze_silver_reconciliation.sql` fails the pipeline if Silver drops more than 15% of Bronze rows. This catches the common failure mode where a bad filter accidentally discards legitimate trips.

## Run book

### A nightly run failed on `dbt_run_silver`
1. Check the Slack alert for the failing model.
2. Run locally: `dbt build --select +stg_taxi_trips --target dev`.
3. If the issue is a bad source row, decide: fix the filter in Silver, or quarantine the row in Bronze.

### A reconciliation test failed
1. Query: `select count(*) from bronze_yellow_taxi where _ingested_at::date = current_date - 1;`
2. Compare against the prior day — a spike usually means a vendor sent duplicates.
3. If confirmed, re-run the ingest with the `--replace` flag.

### Schema change from the vendor
1. New columns are additive and handled by `on_schema_change: append_new_columns`.
2. Breaking changes (type change, column drop) require a manual Silver model update and a one-off backfill.
