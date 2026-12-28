import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator



def _ensure_app_on_path():
    import sys
    if "/app" not in sys.path:
        sys.path.insert(0, "/app")
def _get_db_engine():
    _ensure_app_on_path()
    from src.database.connection import get_engine
    return get_engine(
        host=os.getenv("POSTGRES_HOST", "postgres"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "nasa_de"),
        username=os.getenv("POSTGRES_USER", "nasa_user"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
    )
default_args = {
    "owner": "airflow",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}

DBT_ENV = (
    "export "
    "POSTGRES_HOST=${POSTGRES_HOST:-postgres} "
    "POSTGRES_PORT=${POSTGRES_PORT:-5432} "
    "POSTGRES_DB=${POSTGRES_DB:-nasa_de} "
    "POSTGRES_USER=${POSTGRES_USER:-nasa_user} "
    "POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-nasa_password}"
)


def _run_lookup(**context):
    _ensure_app_on_path()

    from src.clients.neows_client import NeoWsClient
    from src.config import get_nasa_api_key
    from src.etl.neows_lookup_job import run_neows_lookup_incremental

    engine = _get_db_engine()
    api_key = get_nasa_api_key()
    params = context.get("params") or {}

    start_date = params.get("start_date") or context["ds"]
    end_date = params.get("end_date") or context["ds"]

    with NeoWsClient(api_key=api_key) as client:
        run_neows_lookup_incremental(
            client=client,
            engine=engine,
            start_date=start_date,
            end_date=end_date
        )
def _run_feed(**context):
    _ensure_app_on_path()

    from src.clients.neows_client import NeoWsClient
    from src.etl.neows_feed_job import run_neows_feed_incremental
    from src.config import get_nasa_api_key
    engine = _get_db_engine()
    api_key = get_nasa_api_key()

    params = context.get("params") or {}
    start_date = params.get("start_date") or context["ds"]
    end_date = params.get("end_date") or context["ds"]


    with NeoWsClient(api_key=api_key) as client:
        run_neows_feed_incremental(
            client=client,
            engine=engine,
            start_date=start_date,
            end_date=end_date,
            max_days=7,
            batch_size=1000,
        )


with DAG(
    dag_id="nasa_neows_pipeline",
    default_args=default_args,
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    params={"start_date": "", "end_date": ""},
    tags=["nasa", "neows", "dbt"],
) as dag:
    ingest_neows_feed = PythonOperator(
        task_id="ingest_neows_feed",
        python_callable=_run_feed,
    )
    ingest_neows_lookup = PythonOperator(
        task_id="ingest_neows_lookup",
        python_callable=_run_lookup,

    )
    dbt_run_neo = BashOperator(
        task_id="dbt_run_neo",
        bash_command=(
            f"cd /app/nasa_dbt && {DBT_ENV} && "
            "dbt run --profiles-dir . --target default --select tag:neo "
            "--log-path /tmp/dbt_logs_run --target-path /tmp/dbt_target_run"
        ),
    )

    dbt_test_neo = BashOperator(
        task_id="dbt_test_neo",
        bash_command=(
            f"cd /app/nasa_dbt && {DBT_ENV} && "
            "dbt test --profiles-dir . --target default --select tag:neo "
            "--log-path /tmp/dbt_logs_test --target-path /tmp/dbt_target_test"
        ),
    )

    ingest_neows_feed >> ingest_neows_lookup>> dbt_run_neo >> dbt_test_neo