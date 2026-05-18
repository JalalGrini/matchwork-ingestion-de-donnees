# pyrefly: ignore [missing-import]
from airflow import DAG
# pyrefly: ignore [missing-import]
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'jalal',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'job_scraping_pipeline',
    default_args=default_args,
    description='Extract jobs (Bronze) and Clean data (Silver)',
    schedule='@daily', # Runs once a day at midnight
    start_date=datetime(2023, 1, 1),
    catchup=False,
    tags=['scraping', 'etl'],
) as dag:

    # The path where we mounted your folder in docker-compose.yaml
    PROJECT_PATH = '/opt/airflow/project'

    # TASK 1: Run the Bronze Layer (Filtered Scraper)
    # We pass the SELENIUM_REMOTE_URL so the script knows to connect to the Docker selenium container
    task_scrape_bronze = BashOperator(
        task_id='run_scraping_bronze',
        bash_command=f'cd "{PROJECT_PATH}" && python scrap_final_filtered.py',
        env={'SELENIUM_REMOTE_URL': 'http://selenium-chrome:4444/wd/hub'}
    )

    # TASK 2: Run the Silver Layer (Data Cleaning)
    task_process_silver = BashOperator(
        task_id='run_silver_layer',
        bash_command=f'cd "{PROJECT_PATH}" && python silver_layer.py',
    )

    # TASK 3: Run the Gold Layer (Data Warehouse Integration)
    task_process_gold = BashOperator(
        task_id='run_gold_layer',
        bash_command=f'cd "{PROJECT_PATH}" && python gold_layer.py',
    )

    # Define the execution order
    task_scrape_bronze >> task_process_silver >> task_process_gold
