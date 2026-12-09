# NYC Taxi Data Pipeline — Snowflake + dbt + Airflow

A production-style ELT pipeline that ingests NYC Yellow Taxi trip data into Snowflake and transforms it using dbt following the **Medallion architecture** (Bronze → Silver → Gold). Orchestrated by Apache Airflow.

![Architecture](docs/architecture.svg)

---

## Highlights

- **Medallion architecture**: raw → cleaned → business-ready layers
- **Incremental models** for efficient daily loads
- **SCD Type 2** on taxi zone reference data
- **Data quality tests**: not_null, unique, relationships, custom assertions
- **Reconciliation checks** between Bronze and Silver layers
- **Airflow DAG** with retries, SLAs, and failure alerting
- **dbt docs** site with full lineage graph
- **Reproducible**: runs against Snowflake trial account with public NYC TLC data

---

## Architecture

```
          ┌──────────────────────┐
          │ NYC TLC Public Data  │
          │  (Parquet files)     │
          └──────────┬───────────┘
                     │
          ┌──────────▼───────────┐
          │  Airflow: Ingest DAG │
          │  (Python + COPY INTO)│
          └──────────┬───────────┘
                     │
                     ▼
    ┌────────────────────────────────┐
    │          SNOWFLAKE             │
    │                                │
    │   BRONZE  (raw)                │
    │      │                         │
    │   SILVER  (cleaned, typed)     │
    │      │                         │
    │   GOLD    (dim/fact + aggs)    │
    └────────────────────────────────┘
                     │
                     ▼
            ┌────────────────┐
            │  BI / Streamlit │
            └────────────────┘
```

---

## Stack

| Layer | Tool |
|-------|------|
| Ingestion | Python, Snowflake COPY INTO |
| Warehouse | Snowflake |
| Transformation | dbt-core 1.8 |
| Orchestration | Apache Airflow 2.9 |
| Testing | dbt tests + custom SQL assertions |
| Docs | dbt docs (auto-generated lineage) |

---

## Project structure

```
nyc-taxi-pipeline/
├── models/
│   ├── bronze/         # Raw landing (external stage → table)
│   ├── silver/         # Cleaned, typed, deduplicated
│   └── gold/           # Business layer: facts, dimensions, aggregates
├── tests/              # Custom SQL tests
├── macros/             # Reusable Jinja (date dim generator)
├── airflow/dags/       # Pipeline orchestration
├── scripts/            # Raw-data ingestion
├── seeds/              # Reference CSVs (taxi zone lookup)
├── dashboard/          # Streamlit dashboard (reads from Gold)
└── docs/               # Architecture + run book
```

---

## Running locally

### Prerequisites
- Snowflake account (free trial works)
- Python 3.10+
- dbt-snowflake, apache-airflow installed

### Setup
```bash
pip install -r requirements.txt
cp profiles.yml.example ~/.dbt/profiles.yml   # fill in your Snowflake creds
dbt deps
dbt seed              # load taxi zone lookup
python scripts/load_raw_data.py --month 2024-01
dbt build             # runs all models + tests
dbt docs generate && dbt docs serve
```

### Running with Airflow
```bash
export AIRFLOW_HOME=$(pwd)/airflow
airflow db migrate
airflow dags list
airflow dags trigger nyc_taxi_pipeline
```

---

## Data quality

Each layer validates the one below it:

| Layer | Checks |
|-------|--------|
| Bronze | row count > 0, file ingestion logged |
| Silver | not_null on PK/FKs, unique trip_id, custom: positive fares, reasonable trip duration |
| Gold | referential integrity between fact and dims, no orphan rows, aggregate reconciliation vs silver |

---

## Reconciliation

The pipeline logs row counts and sum-of-metric at each layer. Any drift >0.1% triggers an Airflow alert. See `tests/assert_bronze_silver_reconciliation.sql`.

---

## Dashboard

A Streamlit dashboard reads from the Gold layer with KPIs, time-series charts, and top-zone rankings.

![Dashboard preview](dashboard/preview.svg)

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

**[Live Demo →](https://nyc-taxi-pipeline-hsvbqb4zhdl4oujzmibznh.streamlit.app)**

Deploy for free on [Streamlit Community Cloud](https://share.streamlit.io) — the app falls back to demo mode automatically if no Snowflake credentials are configured, so it works as a public portfolio link without leaking data. See `dashboard/README.md` for details.

---

## What's next

- [ ] Snowpipe Streaming variant for near-real-time
- [ ] Great Expectations integration for richer DQ profiling
- [ ] Deploy Airflow on Astro / MWAA
- [ ] Add a geospatial heatmap to the dashboard using NYC zone shapefiles

---

## License

MIT

## Author

Piyush Singh — Data Engineer working on Snowflake, dbt, and Airflow in production.
