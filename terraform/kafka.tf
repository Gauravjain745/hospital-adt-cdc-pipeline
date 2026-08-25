resource "docker_image" "kafka" {
  name = "apache/kafka:3.8.0"
}

resource "docker_container" "kafka" {
  name  = "hospital-adt-kafka"
  image = docker_image.kafka.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "KAFKA_NODE_ID=1",
    "KAFKA_PROCESS_ROLES=broker,controller",
    "KAFKA_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093",
    "KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://hospital-adt-kafka:9092",
    "KAFKA_CONTROLLER_LISTENER_NAMES=CONTROLLER",
    "KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT",
    "KAFKA_CONTROLLER_QUORUM_VOTERS=1@hospital-adt-kafka:9093",
    "KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1",
    "CLUSTER_ID=MkU3OEVBNTcwNTJENDM2Qk",
    "KAFKA_HEAP_OPTS=-Xmx512M -Xms256M"
  ]
}

resource "docker_image" "kafka_connect" {
  name = "quay.io/debezium/connect:3.6"
}

resource "docker_container" "kafka_connect" {
  name  = "hospital-adt-connect"
  image = docker_image.kafka_connect.image_id

  networks_advanced {
    name = docker_network.adt_net.name
  }

  env = [
    "BOOTSTRAP_SERVERS=hospital-adt-kafka:9092",
    "GROUP_ID=hospital-adt-connect-group",
    "CONFIG_STORAGE_TOPIC=hospital_connect_configs",
    "OFFSET_STORAGE_TOPIC=hospital_connect_offsets",
    "STATUS_STORAGE_TOPIC=hospital_connect_statuses",
    "KEY_CONVERTER=org.apache.kafka.connect.json.JsonConverter",
    "VALUE_CONVERTER=org.apache.kafka.connect.json.JsonConverter",
    "CONNECT_KEY_CONVERTER_SCHEMAS_ENABLE=false",
    "CONNECT_VALUE_CONVERTER_SCHEMAS_ENABLE=false",
    "KAFKA_HEAP_OPTS=-Xmx512M -Xms256M"
  ]

  ports {
    internal = 8083
    external = 8083
  }
}
