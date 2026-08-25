resource "docker_image" "dashboard" {
  name = "hospital-adt-dashboard:latest"
  build {
    context = "${path.module}/../dashboard"
  }
}

resource "docker_container" "dashboard" {
  name  = "hospital-adt-dashboard"
  image = docker_image.dashboard.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "DUCKDB_PATH=/opt/project/dbt/dbt.duckdb",
    "PGHOST=hospital-adt-postgres",
    "PGPASSWORD=change_me"
  ]

  volumes {
    host_path      = abspath("${path.module}/..")
    container_path = "/opt/project"
  }

  ports {
    internal = 8501
    external = 8501
  }

  memory = 512
}
