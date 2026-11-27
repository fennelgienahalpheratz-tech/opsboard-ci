terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ---------------------------------------------------------------------------
# Networking
# ---------------------------------------------------------------------------
# A dedicated VPC rather than the default network — the default network's
# broad auto-created firewall rules are a common source of accidental
# exposure, and a purpose-built VPC makes the GKE cluster's network
# boundary an explicit, reviewable decision instead of an inherited default.
resource "google_compute_network" "opsboard_vpc" {
  name                    = "opsboard-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "opsboard_subnet" {
  name          = "opsboard-subnet"
  network       = google_compute_network.opsboard_vpc.id
  region        = var.region
  ip_cidr_range = "10.10.0.0/20"

  # Secondary ranges are required for GKE's VPC-native (alias IP) mode,
  # which is what lets pods get routable IPs directly on the VPC instead
  # of needing an overlay network — simpler networking and required for
  # some GCP features (e.g. Cloud SQL private IP) to work cleanly.
  secondary_ip_range {
    range_name    = "opsboard-pods"
    ip_cidr_range = "10.20.0.0/16"
  }
  secondary_ip_range {
    range_name    = "opsboard-services"
    ip_cidr_range = "10.30.0.0/20"
  }
}

# ---------------------------------------------------------------------------
# Artifact Registry — GCP's current recommended replacement for the
# legacy Container Registry (gcr.io), with per-repo IAM and regional
# hosting for lower pull latency into the GKE cluster in the same region.
# ---------------------------------------------------------------------------
resource "google_artifact_registry_repository" "opsboard_repo" {
  location      = var.region
  repository_id = "opsboard"
  description   = "Container images for the OpsBoard app"
  format        = "DOCKER"
}

# ---------------------------------------------------------------------------
# GKE cluster
# ---------------------------------------------------------------------------
# Standard (not Autopilot) mode, chosen deliberately: Autopilot is the
# lower-ops-overhead default GCP now steers people toward, but Standard
# mode gives explicit control over node pool sizing and machine types,
# which matters for demonstrating the underlying node/scheduling concepts
# rather than abstracting them away — a trade-off between "less to manage"
# and "more to show I understand."
resource "google_container_cluster" "opsboard" {
  name     = var.cluster_name
  location = var.zone

  # Remove the default node pool immediately and manage node pools
  # explicitly below — this is the standard Terraform-for-GKE pattern,
  # since the built-in default pool can't be fully configured via the
  # google_container_cluster resource itself.
  remove_default_node_pool = true
  initial_node_count       = 1

  network    = google_compute_network.opsboard_vpc.id
  subnetwork = google_compute_subnetwork.opsboard_subnet.id

  networking_mode = "VPC_NATIVE"
  ip_allocation_policy {
    cluster_secondary_range_name  = "opsboard-pods"
    services_secondary_range_name = "opsboard-services"
  }

  # Enables Workload Identity: lets Kubernetes ServiceAccounts impersonate
  # GCP IAM service accounts directly, so pods authenticate to GCP APIs
  # (Secret Manager, Cloud SQL) without any long-lived JSON key files
  # baked into images or mounted as Secrets.
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
}

resource "google_container_node_pool" "opsboard_nodes" {
  name       = "opsboard-node-pool"
  cluster    = google_container_cluster.opsboard.name
  location   = var.zone
  node_count = 2

  node_config {
    machine_type = "e2-medium"
    disk_size_gb = 30
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]
    workload_metadata_config {
      mode = "GKE_METADATA" # required for Workload Identity to work on this pool
    }
  }

  autoscaling {
    min_node_count = 2
    max_node_count = 5
  }
}

# ---------------------------------------------------------------------------
# Cloud SQL (Postgres) — private IP only, no public endpoint, reached from
# GKE via the Cloud SQL Auth Proxy sidecar (see k8s/03-backend-deployment.yaml).
# ---------------------------------------------------------------------------
resource "google_sql_database_instance" "opsboard_db" {
  name             = "opsboard-postgres"
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier = var.db_tier
    ip_configuration {
      ipv4_enabled = false # no public IP — private-only, reached via Cloud SQL Auth Proxy
    }
    backup_configuration {
      enabled = true
    }
  }

  deletion_protection = true
}

resource "google_sql_database" "opsboard" {
  name     = "opsboard"
  instance = google_sql_database_instance.opsboard_db.name
}

# ---------------------------------------------------------------------------
# Workload Identity binding: GCP IAM service account <-> Kubernetes SA
# ---------------------------------------------------------------------------
resource "google_service_account" "opsboard_backend_gsa" {
  account_id   = "opsboard-backend"
  display_name = "OpsBoard backend workload identity"
}

resource "google_project_iam_member" "opsboard_backend_sql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.opsboard_backend_gsa.email}"
}

resource "google_project_iam_member" "opsboard_backend_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.opsboard_backend_gsa.email}"
}

# Allows the Kubernetes ServiceAccount "opsboard-backend-ksa" in the
# "opsboard" namespace to impersonate this GCP service account.
resource "google_service_account_iam_member" "workload_identity_binding" {
  service_account_id = google_service_account.opsboard_backend_gsa.name
  role                = "roles/iam.workloadIdentityUser"
  member              = "serviceAccount:${var.project_id}.svc.id.goog[opsboard/opsboard-backend-ksa]"
}
