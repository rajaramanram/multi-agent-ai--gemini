"""Terraform GCP Cloud SQL configuration."""

# Create Cloud SQL instance
resource "google_sql_database_instance" "postgres" {
  name             = "agentic-rag-postgres"
  database_version = "POSTGRES_16"
  region           = var.region

  settings {
    tier = "db-f1-micro"

    backup_configuration {
      enabled            = true
      binary_log_enabled = true
    }
  }
}

# Create database
resource "google_sql_database" "database" {
  name     = "agentic_rag"
  instance = google_sql_database_instance.postgres.name
}
