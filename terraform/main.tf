terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}

resource "docker_network" "adt_net" {
  name = "hospital-adt-net"
}

resource "docker_image" "postgres" {
  name = "postgres:16"
}

resource "docker_volume" "postgres_data" {
  name = "hospital-adt-postgres-data"
}

resource "docker_container" "postgres" {
  name  = "hospital-adt-postgres"
  image = docker_image.postgres.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "POSTGRES_DB=${var.postgres_db}",
    "POSTGRES_USER=${var.postgres_user}",
    "POSTGRES_PASSWORD=${var.postgres_password}"
  ]

  ports {
    internal = 5432
    external = 5432
  }

  volumes {
    volume_name    = docker_volume.postgres_data.name
    container_path = "/var/lib/postgresql/data"
  }

  command = [
    "postgres",
    "-c", "wal_level=logical",
    "-c", "max_wal_senders=10",
    "-c", "max_replication_slots=10"
  ]
}
