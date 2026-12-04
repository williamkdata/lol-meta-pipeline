terraform {
  required_version = ">= 1.5"

  # La memoire de Terraform (l'etat) dans un bucket Google Cloud (04/12/2026),
  # partagee par les deux ordinateurs de William. Bucket cree a la main (gcloud)
  # et non par Terraform : il doit exister AVANT que Terraform demarre. Prive,
  # acces public interdit, versions gardees (retour possible a un ancien etat).
  # Le verrou du backend empeche deux "apply" en meme temps.
  backend "gcs" {
    bucket = "lol-meta-pipeline-tfstate"
    prefix = "terraform/state"
  }

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
