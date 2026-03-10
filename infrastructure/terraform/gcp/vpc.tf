"""Terraform GCP VPC configuration."""

# Create VPC
resource "google_compute_network" "vpc" {
  name                    = "agentic-rag-vpc"
  auto_create_subnetworks = false
}

# Create subnet
resource "google_compute_subnetwork" "subnet" {
  name          = "agentic-rag-subnet"
  ip_cidr_range = "10.0.1.0/24"
  region        = var.region
  network       = google_compute_network.vpc.id
}
