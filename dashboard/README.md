# Dashboard — Streamlit

A Streamlit app that reads from the Gold layer and visualizes key NYC Taxi metrics.

![Dashboard preview](preview.png)

## Features

- **KPI row** — trips, revenue, passengers, avg fare, avg tip %
- **Daily revenue by borough** — line chart over selected date range
- **Trips by hour of day** — bar chart showing pickup patterns
- **Top 15 pickup zones** — horizontal bar ranked by trip volume
- **Sidebar filters** — date range + borough multi-select
- **Demo mode** — runs with sample data if no Snowflake creds set (great for public hosting)

## Run locally

```bash
pip install streamlit plotly snowflake-connector-python
export SNOWFLAKE_ACCOUNT=<your_account>
export SNOWFLAKE_USER=<your_user>
export SNOWFLAKE_PASSWORD=<your_password>
export SNOWFLAKE_DATABASE=NYC_TAXI_DEV

streamlit run dashboard/app.py
```

## Deploy to Streamlit Community Cloud (free)

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) → New app.
3. Point to `dashboard/app.py`.
4. Add Snowflake credentials under Settings → Secrets:

```toml
SNOWFLAKE_ACCOUNT = "xxx-xxx"
SNOWFLAKE_USER = "readonly_user"
SNOWFLAKE_PASSWORD = "..."
SNOWFLAKE_WAREHOUSE = "COMPUTE_WH"
SNOWFLAKE_DATABASE = "NYC_TAXI_DEV"
```

If you leave secrets empty, the dashboard runs in demo mode with sample data — perfect for a public portfolio URL without exposing live credentials.
