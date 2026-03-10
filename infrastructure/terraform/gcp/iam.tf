"""Terraform GCP IAM configuration."""

# Create service account
resource "google_service_account" "agentic_sa" {
  account_id   = "agentic-rag-sa"
  display_name = "Agentic RAG Service Account"
}

# Bind roles
resource "google_project_iam_member" "container_admin" {
  project = var.project_id
  role    = "roles/container.admin"
  member  = "serviceAccount:${google_service_account.agentic_sa.email}"
}
