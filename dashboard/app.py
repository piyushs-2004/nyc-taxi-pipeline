"""
NYC Taxi Dashboard
------------------
A Streamlit dashboard reading from the Gold layer of the NYC Taxi pipeline.

Run locally:
    streamlit run dashboard/app.py

Hosted on Streamlit Community Cloud:
    https://nyc-taxi-pipeline.streamlit.app   (example)
"""

from __future__ import annotations

import os
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import snowflake.connector
import streamlit as st

# --------------------------------------------------------------------------- #
# Page config
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="NYC Taxi Analytics",
    page_icon="🚕",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #
st.markdown(
    """
    <style>
        .main > div { padding-top: 1rem; }
        .stMetric { background: #FFFFFF; padding: 1rem; border-radius: 10px;
                    border: 1px solid #E5E7EB; }
        h1, h2, h3 { color: #111827; }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Data access
# --------------------------------------------------------------------------- #
@st.cache_resource
def get_conn():
    return snowflake.connector.connect(
        account=st.secrets.get("SNOWFLAKE_ACCOUNT", os.environ.get("SNOWFLAKE_ACCOUNT")),
        user=st.secrets.get("SNOWFLAKE_USER", os.environ.get("SNOWFLAKE_USER")),
        password=st.secrets.get("SNOWFLAKE_PASSWORD", os.environ.get("SNOWFLAKE_PASSWORD")),
        warehouse=st.secrets.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database=st.secrets.get("SNOWFLAKE_DATABASE", "NYC_TAXI_DEV"),
        schema="gold",
    )


@st.cache_data(ttl=600)
def run_query(sql: str) -> pd.DataFrame:
    conn = get_conn()
    return pd.read_sql(sql, conn)


# --------------------------------------------------------------------------- #
# Sidebar filters
# --------------------------------------------------------------------------- #
st.sidebar.title("🚕 NYC Taxi Analytics")
st.sidebar.caption("Powered by Snowflake · dbt · Airflow")

date_range = st.sidebar.date_input(
    "Date range",
    value=(date(2024, 1, 1), date(2024, 1, 31)),
    min_value=date(2020, 1, 1),
    max_value=date.today(),
)

borough_filter = st.sidebar.multiselect(
    "Pickup borough",
    options=["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island", "EWR"],
    default=["Manhattan", "Brooklyn", "Queens"],
)

st.sidebar.divider()
st.sidebar.caption("Built by Piyush Singh")
st.sidebar.caption("[GitHub repo](https://github.com/piyushs-2004/nyc-taxi-pipeline)")


# --------------------------------------------------------------------------- #
# Queries
# --------------------------------------------------------------------------- #
start_date, end_date = date_range if len(date_range) == 2 else (date_range[0], date_range[0])
borough_list = "', '".join(borough_filter) if borough_filter else ""

kpi_sql = f"""
    select
        sum(trip_count)        as trips,
        sum(total_revenue)     as revenue,
        sum(total_passengers)  as passengers,
        avg(avg_fare)          as avg_fare,
        avg(avg_tip_pct)       as avg_tip_pct
    from agg_daily_metrics
    where pickup_date between '{start_date}' and '{end_date}'
      and pickup_borough in ('{borough_list}')
"""

daily_sql = f"""
    select pickup_date, pickup_borough,
           sum(trip_count) as trips,
           sum(total_revenue) as revenue
    from agg_daily_metrics
    where pickup_date between '{start_date}' and '{end_date}'
      and pickup_borough in ('{borough_list}')
    group by 1, 2
    order by 1
"""

zone_sql = f"""
    select z.zone_name,
           z.borough,
           count(*) as trips,
           round(sum(f.total_amount), 0) as revenue
    from fct_trips f
    join dim_zones z on z.zone_key = f.pickup_zone_key
    where f.pickup_date between '{start_date}' and '{end_date}'
      and z.borough in ('{borough_list}')
    group by 1, 2
    order by trips desc
    limit 15
"""

hourly_sql = f"""
    select extract(hour from pickup_ts) as hour_of_day,
           count(*) as trips
    from fct_trips
    where pickup_date between '{start_date}' and '{end_date}'
    group by 1
    order by 1
"""


# --------------------------------------------------------------------------- #
# Header
# --------------------------------------------------------------------------- #
st.title("NYC Yellow Taxi Dashboard")
st.caption(f"Data from Gold layer · {start_date} → {end_date}")

# Demo mode (if no Snowflake creds configured, show mock data so screenshots work)
DEMO_MODE = not st.secrets.get("SNOWFLAKE_ACCOUNT", os.environ.get("SNOWFLAKE_ACCOUNT"))

if DEMO_MODE:
    st.info("🧪 Demo mode — showing sample data. Configure Snowflake secrets to go live.", icon="ℹ️")

    import numpy as np
    np.random.seed(42)
    days = pd.date_range(start_date, end_date, freq="D")
    kpi_df = pd.DataFrame({
        "TRIPS": [2_843_120], "REVENUE": [53_210_480],
        "PASSENGERS": [4_210_990], "AVG_FARE": [18.72], "AVG_TIP_PCT": [0.168],
    })
    daily_df = pd.DataFrame([
        {"PICKUP_DATE": d, "PICKUP_BOROUGH": b,
         "TRIPS": int(np.random.uniform(20_000, 60_000)),
         "REVENUE": float(np.random.uniform(300_000, 900_000))}
        for d in days for b in borough_filter
    ])
    zone_df = pd.DataFrame({
        "ZONE_NAME": ["Midtown Center", "JFK Airport", "Upper East Side South",
                      "Penn Station", "LaGuardia Airport", "Times Sq",
                      "Upper West Side South", "Union Sq", "East Village",
                      "Midtown East", "Midtown North", "West Village",
                      "Gramercy", "Garment District", "Battery Park"],
        "BOROUGH": ["Manhattan"]*8 + ["Queens"]*2 + ["Manhattan"]*5,
        "TRIPS": [185_000, 142_000, 128_000, 119_000, 98_000, 92_000, 88_000,
                  81_000, 76_000, 74_000, 71_000, 68_000, 65_000, 61_000, 58_000],
        "REVENUE": [3_200_000, 6_800_000, 2_100_000, 2_900_000, 4_100_000,
                    1_800_000, 1_700_000, 1_500_000, 1_200_000, 1_400_000,
                    1_300_000, 1_100_000, 1_050_000, 950_000, 900_000],
    })
    hourly_df = pd.DataFrame({
        "HOUR_OF_DAY": list(range(24)),
        "TRIPS": [38, 24, 15, 11, 10, 18, 42, 78, 110, 115, 109, 118,
                  126, 130, 132, 140, 158, 180, 165, 142, 128, 110, 85, 60],
    })
else:
    kpi_df = run_query(kpi_sql)
    daily_df = run_query(daily_sql)
    zone_df = run_query(zone_sql)
    hourly_df = run_query(hourly_sql)


# --------------------------------------------------------------------------- #
# KPI row
# --------------------------------------------------------------------------- #
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Trips", f"{int(kpi_df['TRIPS'].iloc[0]):,}")
c2.metric("Revenue", f"${kpi_df['REVENUE'].iloc[0]/1e6:.1f}M")
c3.metric("Passengers", f"{int(kpi_df['PASSENGERS'].iloc[0]):,}")
c4.metric("Avg Fare", f"${kpi_df['AVG_FARE'].iloc[0]:.2f}")
c5.metric("Avg Tip %", f"{kpi_df['AVG_TIP_PCT'].iloc[0]*100:.1f}%")

st.divider()


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
left, right = st.columns([2, 1])

with left:
    st.subheader("Daily revenue by borough")
    fig = px.line(
        daily_df,
        x="PICKUP_DATE",
        y="REVENUE",
        color="PICKUP_BOROUGH",
        labels={"REVENUE": "Revenue ($)", "PICKUP_DATE": "Date"},
        template="plotly_white",
    )
    fig.update_layout(height=380, legend_title="", margin=dict(t=10, r=10, b=10, l=10))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Trips by hour of day")
    fig2 = px.bar(
        hourly_df,
        x="HOUR_OF_DAY",
        y="TRIPS",
        labels={"TRIPS": "Trips (thousands)", "HOUR_OF_DAY": "Hour"},
        template="plotly_white",
    )
    fig2.update_traces(marker_color="#29B5E8")
    fig2.update_layout(height=380, margin=dict(t=10, r=10, b=10, l=10))
    st.plotly_chart(fig2, use_container_width=True)


st.subheader("Top 15 pickup zones by trip volume")
fig3 = px.bar(
    zone_df.sort_values("TRIPS"),
    x="TRIPS",
    y="ZONE_NAME",
    color="BOROUGH",
    orientation="h",
    text="TRIPS",
    labels={"TRIPS": "Trips", "ZONE_NAME": ""},
    template="plotly_white",
    color_discrete_sequence=px.colors.qualitative.Set2,
)
fig3.update_traces(texttemplate="%{text:,}", textposition="outside")
fig3.update_layout(height=520, margin=dict(t=10, r=10, b=10, l=10))
st.plotly_chart(fig3, use_container_width=True)


# --------------------------------------------------------------------------- #
# Footer
# --------------------------------------------------------------------------- #
st.divider()
st.caption(
    "Pipeline: Snowflake + dbt + Airflow · Medallion architecture · "
    "Updated nightly at 03:00 UTC"
)
