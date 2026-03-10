"""Terraform GCP Cloud Storage configuration."""

# Create storage bucket
resource "google_storage_bucket" "data_bucket" {
  name          = "agentic-rag-data-${var.project_id}"
  location      = var.region
  force_destroy = false

  uniform_bucket_level_access = true

  versioning {
    enabled = true
  }
}
