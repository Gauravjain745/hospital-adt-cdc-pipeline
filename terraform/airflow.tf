resource "docker_image" "airflow" {
  name = "hospital-adt-airflow:latest"
  build {
    context = "${path.module}/../airflow"
  }
}

resource "docker_volume" "airflow_home" {
  name = "hospital-adt-airflow-home"
}

resource "docker_container" "airflow" {
  name  = "hospital-adt-airflow"
  image = docker_image.airflow.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "AIRFLOW__CORE__DAGS_FOLDER=/opt/project/airflow/dags",
    "AIRFLOW__CORE__LOAD_EXAMPLES=false"
  ]

  volumes {
    volume_name    = docker_volume.airflow_home.name
    container_path = "/opt/airflow"
  }

  volumes {
    host_path      = abspath("${path.module}/..")
    container_path = "/opt/project"
  }

  ports {
    internal = 8080
    external = 8080
  }

  command = ["standalone"]
  memory  = 1536
}
