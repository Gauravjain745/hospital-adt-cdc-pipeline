# Hospital ADT Real-Time CDC Pipeline

A real-time Change Data Capture pipeline modeling hospital Admission-Discharge-Transfer (ADT) events — the same pattern real hospital systems use to track patient movement through units in real time.

Built as a follow-up to a first portfolio project (a Databricks-based banking risk lakehouse), deliberately using a different toolset: real Kafka streaming via Debezium CDC, Airflow for orchestration, Terraform for IaC, and entirely self-hosted, free-forever infrastructure — no cloud billing, no trial credits.

## Architecture

Postgres (Synthea-seeded) + ADT event simulator
-> Debezium (Kafka Connect) — snapshot + streaming CDC
-> Apache Kafka (KRaft mode)
-> Spark Structured Streaming
-> MinIO (S3-compatible) — Delta Lake: Bronze / Silver / Gold
-> dbt-duckdb — Silver (dedup + history) + Gold (marts)
-> Great Expectations — data quality validation
-> Airflow — orchestrates dbt + GX + reconciliation, every 10 min
-> Streamlit — dashboard

Terraform provisions every container above (Docker provider). GitHub Actions runs terraform validate, Python syntax checks, and dbt parse on every push.

## Key design decisions

- Only encounters is CDC-tracked. Patients, organizations, and providers are dimension data loaded once — CDC only applies where change actually happens.
- Debezium's initial snapshot doubles as historical backfill. No separate batch-load path: the same connector captures existing rows as READ events, then switches to live streaming.
- The ADT simulator replays Synthea's own historical encounter timeline on a compressed clock, rather than firing random events — believable inter-arrival timing, not synthetic noise.
- Bronze is a raw, append-only CDC log (inserts, updates, deletes, tombstones included). Silver builds a deduplicated current-state table (window function, latest by CDC timestamp) plus full history. Gold applies minimum-count filters throughout, to avoid misleading small-sample charts.
- dbt-duckdb over dbt-spark for Silver/Gold — avoids running a second persistent Spark cluster on top of the streaming job, meaningfully lighter on local resources.
- JSON over Avro for Kafka messages — simpler to debug locally; Schema Registry is a natural next step for a production deployment, not included here to keep the stack proportional to the project's scope.

## Verified correctness

Every layer was checked against the one before it, not just "it ran":

| Check | Result |
|---|---|
| Postgres encounters row count | 35,126 |
| Kafka topic offset (snapshot) | 34,876 (exact match to initial Postgres row count) |
| Bronze Delta row count (full CDC log: insert/delete/tombstone) | 34,879 |
| Silver current-state row count | 35,126 (matches Postgres exactly, zero duplicate IDs) |
| Gold census sum | 35,126 |
| Great Expectations | 7/7 expectations passing across 3 suites |
| Airflow reconciliation DAG | Passing on schedule (every 10 min) |

## Tech stack

Postgres 16, Debezium 3.6, Apache Kafka (KRaft), Kafka Connect, Spark Structured Streaming, Delta Lake, MinIO, dbt-core + dbt-duckdb, DuckDB, Great Expectations, Apache Airflow 3, Terraform (Docker provider), GitHub Actions, Streamlit, Plotly, Synthea

## Running it locally

Requires Docker Desktop and Terraform.

    cd terraform
    terraform init
    terraform apply

This provisions Postgres, Kafka, Kafka Connect, MinIO, Spark, Airflow, and the Streamlit dashboard.

Once running:
- Dashboard: http://localhost:8501
- Airflow UI: http://localhost:8080
- MinIO console: http://localhost:9001

To simulate live ADT events flowing through the whole pipeline:

    cd source_simulator
    PGPASSWORD=change_me SIM_SECONDS_PER_DAY=15 python simulate_adt.py

To tear everything down (no cost, no residual cloud resources, entirely local):

    cd terraform
    terraform destroy

## Dashboard

- Pipeline health metrics (source-to-Gold row parity, live)
- Census by encounter class
- Length of stay by admission type
- ADT event volume over time
- Unit transfer flow (Sankey)

## Notes

This project intentionally covers a different tool set than a companion Databricks-based project, to broaden real-world DE keyword and skill coverage: Kafka, Debezium and CDC internals, standalone Airflow orchestration, and Terraform-as-code against self-hosted infrastructure rather than a managed platform.
