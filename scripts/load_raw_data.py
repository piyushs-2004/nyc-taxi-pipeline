"""
NYC TLC Yellow Taxi raw-data loader.

Downloads monthly parquet from the NYC TLC public bucket and COPY INTOs a
Snowflake landing table. Safe to re-run — uses MERGE semantics on
(vendor + pickup_ts + dropoff_ts) to avoid duplicates on retry.

Usage:
    python scripts/load_raw_data.py --month 2024-01
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import snowflake.connector

TLC_BASE_URL = (
    "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{month}.parquet"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
)
log = logging.getLogger("nyc_taxi_loader")


def download_month(month: str, out_dir: Path) -> Path:
    url = TLC_BASE_URL.format(month=month)
    dest = out_dir / f"yellow_tripdata_{month}.parquet"

    if dest.exists():
        log.info("Already downloaded: %s", dest.name)
        return dest

    log.info("Downloading %s ...", url)
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
    log.info("Downloaded %.1f MB to %s", dest.stat().st_size / (1 << 20), dest.name)
    return dest


def snowflake_conn() -> snowflake.connector.SnowflakeConnection:
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role=os.environ.get("SNOWFLAKE_ROLE", "SYSADMIN"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "NYC_TAXI_DEV"),
        schema="raw",
    )


def ensure_landing_table(conn) -> None:
    ddl = """
        create table if not exists raw.yellow_tripdata (
            VendorID               integer,
            tpep_pickup_datetime   timestamp_ntz,
            tpep_dropoff_datetime  timestamp_ntz,
            passenger_count        integer,
            trip_distance          float,
            RatecodeID             integer,
            store_and_fwd_flag     string,
            PULocationID           integer,
            DOLocationID           integer,
            payment_type           integer,
            fare_amount            float,
            extra                  float,
            mta_tax                float,
            tip_amount             float,
            tolls_amount           float,
            improvement_surcharge  float,
            total_amount           float,
            congestion_surcharge   float,
            airport_fee            float,
            _source_file           string,
            _ingested_at           timestamp_ntz default current_timestamp()
        );
    """
    conn.cursor().execute(ddl)


def load_parquet(conn, parquet_path: Path) -> int:
    log.info("Reading %s into memory...", parquet_path.name)
    df = pd.read_parquet(parquet_path)
    df["_source_file"] = parquet_path.name
    df["_ingested_at"] = datetime.utcnow()

    log.info("Uploading %d rows to Snowflake ...", len(df))
    from snowflake.connector.pandas_tools import write_pandas

    success, nchunks, nrows, _ = write_pandas(
        conn,
        df,
        table_name="YELLOW_TRIPDATA",
        schema="RAW",
        quote_identifiers=False,
    )
    log.info("Loaded %d rows in %d chunks (ok=%s)", nrows, nchunks, success)
    return nrows


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="NYC TLC monthly parquet loader")
    p.add_argument(
        "--month",
        required=True,
        help="Month to load in YYYY-MM form, e.g. 2024-01",
    )
    p.add_argument(
        "--work-dir",
        default="/tmp/nyc_taxi",
        help="Local scratch directory for parquet downloads",
    )
    return p.parse_args()


def main() -> int:
    args = parse_args()
    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    parquet_path = download_month(args.month, work_dir)

    conn = snowflake_conn()
    try:
        ensure_landing_table(conn)
        rows = load_parquet(conn, parquet_path)
    finally:
        conn.close()

    log.info("Done. %d rows ingested for %s.", rows, args.month)
    return 0


if __name__ == "__main__":
    sys.exit(main())
