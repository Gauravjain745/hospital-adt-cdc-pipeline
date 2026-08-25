import os

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json, coalesce
from pyspark.sql.types import StructType, StructField, StringType, LongType

MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "http://hospital-adt-minio:9000")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "minioadmin123")
KAFKA_BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "hospital-adt-kafka:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "hospital.public.encounters")
BRONZE_PATH = "s3a://bronze/encounters"
CHECKPOINT_PATH = "s3a://bronze/_checkpoints/encounters"

spark = (
    SparkSession.builder
    .appName("hospital-adt-bronze")
    .config("spark.jars.packages",
            "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.3,"
            "io.delta:delta-spark_2.12:3.2.0,"
            "org.apache.hadoop:hadoop-aws:3.3.4,"
            "com.amazonaws:aws-java-sdk-bundle:1.12.262")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.hadoop.fs.s3a.endpoint", MINIO_ENDPOINT)
    .config("spark.hadoop.fs.s3a.access.key", MINIO_ACCESS_KEY)
    .config("spark.hadoop.fs.s3a.secret.key", MINIO_SECRET_KEY)
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

after_schema = StructType([
    StructField("id", StringType()),
    StructField("patient_id", StringType()),
    StructField("organization_id", StringType()),
    StructField("provider_id", StringType()),
    StructField("encounterclass", StringType()),
    StructField("description", StringType()),
    StructField("start_ts", StringType()),
    StructField("stop_ts", StringType()),
    StructField("current_unit", StringType()),
    StructField("source_loaded_at", StringType()),
])

envelope_schema = StructType([
    StructField("before", after_schema),
    StructField("after", after_schema),
    StructField("op", StringType()),
    StructField("ts_ms", LongType()),
])

raw = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
    .option("subscribe", KAFKA_TOPIC)
    .option("startingOffsets", "earliest")
    .load()
)

parsed = raw.select(
    from_json(col("value").cast("string"), envelope_schema).alias("envelope"),
    col("offset").alias("kafka_offset"),
    col("partition").alias("kafka_partition"),
)

bronze = parsed.select(
    coalesce(col("envelope.after.id"), col("envelope.before.id")).alias("id"),
    col("envelope.after.patient_id").alias("patient_id"),
    col("envelope.after.organization_id").alias("organization_id"),
    col("envelope.after.provider_id").alias("provider_id"),
    col("envelope.after.encounterclass").alias("encounterclass"),
    col("envelope.after.description").alias("description"),
    col("envelope.after.start_ts").alias("start_ts"),
    col("envelope.after.stop_ts").alias("stop_ts"),
    col("envelope.after.current_unit").alias("current_unit"),
    col("envelope.after.source_loaded_at").alias("source_loaded_at"),
    col("envelope.op").alias("cdc_op"),
    col("envelope.ts_ms").alias("cdc_ts_ms"),
    col("kafka_offset"),
    col("kafka_partition"),
)

query = (
    bronze.writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", CHECKPOINT_PATH)
    .start(BRONZE_PATH)
)
query.awaitTermination()
