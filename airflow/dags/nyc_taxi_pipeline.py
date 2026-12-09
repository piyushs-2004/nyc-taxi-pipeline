"""
Airflow DAG: nyc_taxi_pipeline

Daily (nightly) orchestration for the NYC Taxi ELT pipeline.

Flow:
    ingest_raw -> dbt_seed (once) -> dbt_run (bronze -> silver -> gold) -> dbt_test -> notify_success

Alerts via Slack on failure. 2-retry policy with exponential backoff.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from airflow.providers.slack.operators.slack_webhook import SlackWebhookOperator

DBT_PROJECT_DIR = "/opt/dbt/nyc_taxi"
DBT_PROFILES_DIR = "/opt/dbt/.dbt"

DEFAULT_ARGS = {
    "owner": "data-eng",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "email_on_failure": True,
    "sla": timedelta(hours=2),
}


def slack_on_failure(context):
    """Simple Slack notifier posted on any failure."""
    msg = (
        f":rotating_light: *{context['task_instance'].dag_id}* failed on task "
        f"*{context['task_instance'].task_id}* at {context['ts']}.\n"
        f"Log URL: {context['task_instance'].log_url}"
    )
    SlackWebhookOperator(
        task_id="slack_failure_alert",
        http_conn_id="slack_webhook",
        message=msg,
    ).execute(context=context)


@dag(
    dag_id="nyc_taxi_pipeline",
    description="Daily NYC Yellow Taxi ELT pipeline — raw -> bronze -> silver -> gold",
    schedule="0 3 * * *",            # 03:00 UTC daily
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args=DEFAULT_ARGS,
    on_failure_callback=slack_on_failure,
    tags=["nyc_taxi", "elt", "snowflake", "dbt"],
)
def nyc_taxi_pipeline():

    start = EmptyOperator(task_id="start")

    @task(task_id="ingest_raw_parquet")
    def ingest_raw(logical_date=None):
        """Download the prior-month parquet and load into Snowflake RAW."""
        import subprocess, sys
        month = (logical_date.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
        subprocess.run(
            [sys.executable, "/opt/scripts/load_raw_data.py", "--month", month],
            check=True,
        )
        return {"month_loaded": month}

    dbt_seed = BashOperator(
        task_id="dbt_seed",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && "
            f"dbt seed --profiles-dir {DBT_PROFILES_DIR} --target prod"
        ),
    )

    dbt_run_bronze = BashOperator(
        task_id="dbt_run_bronze",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && "
            f"dbt run --profiles-dir {DBT_PROFILES_DIR} --target prod "
            f"--select tag:bronze"
        ),
    )

    dbt_run_silver = BashOperator(
        task_id="dbt_run_silver",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && "
            f"dbt run --profiles-dir {DBT_PROFILES_DIR} --target prod "
            f"--select tag:silver"
        ),
    )

    dbt_run_gold = BashOperator(
        task_id="dbt_run_gold",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && "
            f"dbt run --profiles-dir {DBT_PROFILES_DIR} --target prod "
            f"--select tag:gold"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && "
            f"dbt test --profiles-dir {DBT_PROFILES_DIR} --target prod"
        ),
    )

    done = EmptyOperator(task_id="done")

    (
        start
        >> ingest_raw()
        >> dbt_seed
        >> dbt_run_bronze
        >> dbt_run_silver
        >> dbt_run_gold
        >> dbt_test
        >> done
    )


nyc_taxi_pipeline()
