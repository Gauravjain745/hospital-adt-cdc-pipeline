variable "postgres_db" {
  type    = string
  default = "hospital"
}

variable "postgres_user" {
  type = string
}

variable "postgres_password" {
  type      = string
  sensitive = true
}
