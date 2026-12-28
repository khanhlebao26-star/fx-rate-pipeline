from datetime import datetime, timedelta, timezone
import os

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator


project_dir = os.environ["FX_PROJECT_DIR"]
python_executable = os.environ["FX_PYTHON_EXECUTABLE"]


with DAG(
    dag_id="fx_rate_daily",
    start_date=datetime(
        2026, 1, 1, tzinfo=timezone.utc
    ),
    schedule="0 18 * * 1-5",
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["fx", "data-engineering"],
) as dag:

    run_pipeline = BashOperator(
        task_id="run_daily_pipeline",
        bash_command=(
            '"$FX_PYTHON_EXECUTABLE" '
            '"$FX_PROJECT_DIR/src/run_daily.py"'
        ),
        env={
            "FX_PROJECT_DIR": project_dir,
            "FX_PYTHON_EXECUTABLE": python_executable,
        },
        append_env=True,
    )