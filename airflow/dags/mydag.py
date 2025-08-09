from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'laila',
    'depends_on_past': False,
    'start_date': datetime(2025, 8, 10),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'weather_etl_daily',
    default_args=default_args,
    schedule_interval='*/3 * * * *', 
    catchup=False,
) as dag:

    run_etl = BashOperator(
        task_id='run_etl_script',
        bash_command='python \ETL_airflow\main.py'
    )
