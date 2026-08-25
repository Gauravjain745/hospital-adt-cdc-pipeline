resource "docker_image" "spark" {
  name = "hospital-adt-spark:latest"
  build {
    context = "${path.module}/../spark"
  }
}

resource "docker_volume" "spark_ivy_cache" {
  name = "hospital-adt-spark-ivy-cache"
}

resource "docker_container" "spark_streaming" {
  name  = "hospital-adt-spark"
  image = docker_image.spark.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "MINIO_ENDPOINT=http://hospital-adt-minio:9000",
    "MINIO_ACCESS_KEY=minioadmin",
    "MINIO_SECRET_KEY=minioadmin123",
    "KAFKA_BOOTSTRAP=hospital-adt-kafka:9092",
    "KAFKA_TOPIC=hospital.public.encounters"
  ]

  volumes {
    volume_name    = docker_volume.spark_ivy_cache.name
    container_path = "/root/.ivy2"
  }

  ports {
    internal = 4040
    external = 4040
  }

  memory = 1536
}
