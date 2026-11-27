output "gke_cluster_name" {
  value = google_container_cluster.opsboard.name
}

output "gke_cluster_endpoint" {
  value     = google_container_cluster.opsboard.endpoint
  sensitive = true
}

output "artifact_registry_repo" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.opsboard_repo.repository_id}"
}

output "cloud_sql_connection_name" {
  value = google_sql_database_instance.opsboard_db.connection_name
}

output "backend_service_account_email" {
  value = google_service_account.opsboard_backend_gsa.email
}
