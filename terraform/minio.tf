resource "docker_image" "minio" {
  name = "minio/minio:latest"
}

resource "docker_volume" "minio_data" {
  name = "hospital-adt-minio-data"
}

resource "docker_container" "minio" {
  name  = "hospital-adt-minio"
  image = docker_image.minio.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "MINIO_ROOT_USER=minioadmin",
    "MINIO_ROOT_PASSWORD=minioadmin123"
  ]

  ports {
    internal = 9000
    external = 9000
  }
  ports {
    internal = 9001
    external = 9001
  }

  volumes {
    volume_name    = docker_volume.minio_data.name
    container_path = "/data"
  }

  command = ["server", "/data", "--console-address", ":9001"]
}
