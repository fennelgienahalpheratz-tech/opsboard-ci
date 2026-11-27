variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for regional resources"
  type        = string
  default     = "europe-west3" # Frankfurt
}

variable "zone" {
  description = "GCP zone for the GKE node pool"
  type        = string
  default     = "europe-west3-a"
}

variable "cluster_name" {
  type    = string
  default = "opsboard-gke"
}

variable "db_tier" {
  description = "Cloud SQL machine tier — small by default since this is a demo workload"
  type        = string
  default     = "db-f1-micro"
}
