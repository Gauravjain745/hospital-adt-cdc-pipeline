import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    dag_id="hospital_adt_pipeline",
    schedule="*/10 * * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["hospital-adt"],
) as dag:

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command="cd /opt/project/dbt && dbt run",
        append_env=True,
        env={
            "MINIO_S3_ENDPOINT": "hospital-adt-minio:9000",
            "MINIO_ACCESS_KEY": "minioadmin",
            "MINIO_SECRET_KEY": "minioadmin123",
            "AWS_EC2_METADATA_DISABLED": "true",
        },
    )

    gx_validate = BashOperator(
        task_id="gx_validate",
        bash_command="cd /opt/project/great_expectations && python validate_data_quality.py",
    )

    reconcile = BashOperator(
        task_id="reconcile_row_counts",
        bash_command="python /opt/project/airflow/scripts/reconcile.py",
        append_env=True,
        env={"PGHOST": "hospital-adt-postgres", "PGPASSWORD": "change_me"},
    )

    dbt_build >> gx_validate >> reconcile
