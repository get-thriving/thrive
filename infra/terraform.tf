terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "6.8.0"
    }

    sentry = {
      source  = "jianyuan/sentry"
      version = "0.14.8"
    }

    render = {
      source  = "registry.terraform.io/render-oss/render"
      version = "1.8.0"
    }

    docker = {
      source  = "docker/docker"
      version = "~> 0.2"
    }

    algolia = {
      source  = "k-yomo/algolia"
      version = ">= 0.1.0, < 1.0.0"
    }

    resend = {
      source  = "y0n0zawa/resend"
      version = "1.0.1"
    }

    stripe = {
      source  = "stripe/stripe"
      version = "0.3.1"
    }
  }

  backend "gcs" {
    bucket = "jupiter-tfstate"
    prefix = "envs/prod"
  }
}

# GCP

## Setup

variable "GCP_LOGIN_FILE" {
  description = "The GCP login ADC file"
  type        = string
  sensitive   = true
}

provider "google" {
  project     = "get-thriving-main"
  region      = "europe-west1"
  zone        = "europe-west1-c"
  credentials = file(var.GCP_LOGIN_FILE)
}

# The Organization Policy API refuses user credentials that do not name a quota
# project, which the login file does not. This bills its calls to the project,
# and is kept to the policies below: it would make every other API this file uses
# have to be enabled in the project too.
provider "google" {
  alias = "org_policy"

  project               = "get-thriving-main"
  credentials           = file(var.GCP_LOGIN_FILE)
  user_project_override = true
  billing_project       = "get-thriving-main"
}

resource "google_project" "get_thriving_main" {
  name       = "Main"
  project_id = "get-thriving-main"

  org_id          = "817228070588"
  billing_account = "01EF04-88C19E-EF378E"

  auto_create_network = true
}

data "google_compute_default_service_account" "default" {
  project = google_project.get_thriving_main.project_id
}

## APIs

resource "google_project_service" "analyticshub_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "analyticshub.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "androidpublisher_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "androidpublisher.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "bigquery_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "bigquery.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "bigqueryconnection_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "bigqueryconnection.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "bigquerydatapolicy_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "bigquerydatapolicy.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "bigquerymigration_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "bigquerymigration.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "bigqueryreservation_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "bigqueryreservation.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "bigquerystorage_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "bigquerystorage.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "cloudapis_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "cloudapis.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "cloudasset_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "cloudasset.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "cloudtrace_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "cloudtrace.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "compute_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "compute.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "dataplex_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "dataplex.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "dataform_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "dataform.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "datastore_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "datastore.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "dns_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "dns.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "logging_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "logging.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "maps_backend_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "maps-backend.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "monitoring_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "monitoring.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "orgpolicy_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "orgpolicy.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "osconfig_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "osconfig.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "oslogin_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "oslogin.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "places_backend_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "places-backend.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "places_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "places.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "servicemanagement_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "servicemanagement.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "serviceusage_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "serviceusage.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "sql_component_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "sql-component.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "storage_api_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "storage-api.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "storage_component_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "storage-component.googleapis.com"
  disable_on_destroy = true
}

resource "google_project_service" "storage_googleapis_com" {
  project            = google_project.get_thriving_main.project_id
  service            = "storage.googleapis.com"
  disable_on_destroy = true
}

## Organization Policies

# The organization turns these on for every project, and the image store needs
# both off for this one (ADR 0018). They are overridden for this project only.
# Setting them takes the Organization Policy Administrator role on the
# organization, for whoever GCP_LOGIN_FILE belongs to.

# The image store's key is how Render, which has no way to federate with Google,
# reaches the buckets.
resource "google_org_policy_policy" "allow_service_account_key_creation" {
  provider = google.org_policy

  name   = "projects/${google_project.get_thriving_main.project_id}/policies/iam.disableServiceAccountKeyCreation"
  parent = "projects/${google_project.get_thriving_main.project_id}"

  spec {
    rules {
      enforce = "FALSE"
    }
  }

  depends_on = [google_project_service.orgpolicy_googleapis_com]
}

# Domain restricted sharing keeps allUsers out of every IAM policy, and the
# avatar buckets are public. There is no way to allow just allUsers, so this
# allows any member in this project.
resource "google_org_policy_policy" "allow_public_iam_members" {
  provider = google.org_policy

  name   = "projects/${google_project.get_thriving_main.project_id}/policies/iam.allowedPolicyMemberDomains"
  parent = "projects/${google_project.get_thriving_main.project_id}"

  spec {
    rules {
      allow_all = "TRUE"
    }
  }

  depends_on = [google_project_service.orgpolicy_googleapis_com]
}

## Service Accounts

resource "google_service_account" "play_store_bundle_uploader" {
  project      = google_project.get_thriving_main.project_id
  account_id   = "play-store-bundle-uploader"
  description  = "Account that will be used to upload bundles to the Play Store"
  display_name = "Play Store Bundle Uploader"
}

## Image Storage

# The avatars of users, one bucket per environment of the thrive universe (ADR
# 0018). The instances of an environment share its bucket, each under a prefix of
# its own, so the staging instances (one per PR) need nothing declared here.
#
# Buckets are named jupiter-$universe-$environment-$useCase.
#
# The objects are public and are linked to directly: an image is only as private
# as its path is unguessable.

locals {
  avatars_buckets = {
    production = {
      name              = "jupiter-thrive-production-avatars"
      force_destroy     = false
      expire_after_days = null
    }
    # Nothing in staging is worth keeping. Previews last about a day, so a week
    # is plenty.
    staging = {
      name              = "jupiter-thrive-staging-avatars"
      force_destroy     = true
      expire_after_days = 7
    }
  }
}

resource "google_storage_bucket" "avatars" {
  for_each = local.avatars_buckets

  project       = google_project.get_thriving_main.project_id
  name          = each.value.name
  location      = "EUROPE-WEST1"
  force_destroy = each.value.force_destroy

  uniform_bucket_level_access = true
  public_access_prevention    = "inherited"

  # A removed avatar has to actually be gone, not kept around for a week.
  soft_delete_policy {
    retention_duration_seconds = 0
  }

  dynamic "lifecycle_rule" {
    for_each = each.value.expire_after_days == null ? [] : [each.value.expire_after_days]
    content {
      condition {
        age = lifecycle_rule.value
      }
      action {
        type = "Delete"
      }
    }
  }
}

# Anyone can fetch an object they know the name of, but nobody can list a bucket.
# objectViewer would allow listing too, so this is the legacy reader role, which
# only has get.
resource "google_storage_bucket_iam_member" "avatars_public_read" {
  for_each = google_storage_bucket.avatars

  bucket = each.value.name
  role   = "roles/storage.legacyObjectReader"
  member = "allUsers"

  depends_on = [google_org_policy_policy.allow_public_iam_members]
}

# One account for both environments, since Render hands previews the same secrets
# as production. Which bucket a service writes to is down to its configuration.
resource "google_service_account" "image_store" {
  project      = google_project.get_thriving_main.project_id
  account_id   = "image-store"
  description  = "Account the WebAPI uses to write, read and clean up images in the image buckets"
  display_name = "Image Store"
}

resource "google_storage_bucket_iam_member" "avatars_image_store" {
  for_each = google_storage_bucket.avatars

  bucket = each.value.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.image_store.email}"
}

resource "google_service_account_key" "image_store" {
  service_account_id = google_service_account.image_store.name

  depends_on = [google_org_policy_policy.allow_service_account_key_creation]
}

# Set it as IMAGE_STORE_GCS_CREDENTIALS in the jupiter-webapi-secrets group on
# Render: `terraform output -raw image_store_gcs_credentials`.
output "image_store_gcs_credentials" {
  description = "The key of the image store service account, as JSON"
  value       = base64decode(google_service_account_key.image_store.private_key)
  sensitive   = true
}

## Networking

resource "google_dns_managed_zone" "thrive_sh_test" {
  project     = google_project.get_thriving_main.project_id
  name        = "thrive-sh-test" # the *managed zone* name, not the DNS name
  description = "The test domain for self-hosting"
  dns_name    = "thrive-test.xyz."
  visibility  = "public"
}

resource "google_dns_managed_zone" "thrive_main" {
  project     = google_project.get_thriving_main.project_id
  name        = "thrive-main" # the *managed zone* name, not the DNS name
  description = "The main get-thriving.com domain"
  dns_name    = "get-thriving.com."
  visibility  = "public"
}

resource "google_dns_record_set" "thrive_main_root_a" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "get-thriving.com."
  type         = "A"
  ttl          = 3600
  # Render's address for apex domains: the landing page (jupiter-landing).
  rrdatas = ["216.24.57.1"]
}

resource "google_dns_record_set" "thrive_main_api_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "api.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-api-7npx.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_app_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "app.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-webui.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_published_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "published.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-published.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_docs_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "docs.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-docs.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_en_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "en.get-thriving.com."
  type         = "CNAME"
  ttl          = 3600
  rrdatas      = ["cdn1.wixdns.net."]
}

resource "google_dns_record_set" "thrive_main_api_infra_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "api.infra.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-webapi-kgsw.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_mcp_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "mcp.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-mcp.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_webhooks_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "webhooks.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["jupiter-webhooks.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_calendar_work_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "calendar.work.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["ghs.googlehosted.com."]
}

resource "google_dns_record_set" "thrive_main_drive_work_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "drive.work.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["ghs.googlehosted.com."]
}

resource "google_dns_record_set" "thrive_main_groups_work_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "groups.work.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["ghs.googlehosted.com."]
}

resource "google_dns_record_set" "thrive_main_mail_work_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "mail.work.get-thriving.com."
  type         = "CNAME"
  ttl          = 1800
  rrdatas      = ["ghs.googlehosted.com."]
}

resource "google_dns_record_set" "thrive_main_www_cname" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "www.get-thriving.com."
  type         = "CNAME"
  ttl          = 3600
  rrdatas      = ["jupiter-landing.onrender.com."]
}

resource "google_dns_record_set" "thrive_main_root_google_site_verification_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "get-thriving.com."
  type         = "TXT"
  ttl          = 3600
  rrdatas      = ["\"google-site-verification=uDvjwNWAMzyyFwQhMwurfl3yz2MWWvtHVEQPEe4jwsM\""]
}

resource "google_dns_record_set" "thrive_main_google_domainkey_dkim_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "google._domainkey.get-thriving.com."
  type         = "TXT"
  ttl          = 1800
  rrdatas = [
    "\"v=DKIM1; k=rsa; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAqkTkJgG5XRcwF6E3TAyEjc3628Q/xp0T14UpaV84hlGp+WinG98XwigvRy/fAsGwiUZ9tFf4Q6UntUcXdpyp4PmOavXDY0u+mJTipIi8iX8qqaZhoN06C8Ci+MD3H8QSK8jwmW1J5LBQ4g44JznPkSIIrTPQX81TyKGd1Yy7rjXXGQ5eTh30oX3Sae7HWC1vZ\"",
    "\"FJdgu6vCrirrG4GKq336ZbNFouzUSPIFsbDm/ic+t+b81GMfv0Zy0uMXMmj0udGKFczoecq1NymjRJKcZxXm337uRxrIJyTdvbch/OvXIOsAJcMFE7kNVXwH0RkcWZkM7mNhOSS6plqNoj8shkZPQIDAQAB\"",
  ]
}

resource "google_dns_record_set" "thrive_main_gh_verification_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "_gh-get-thriving-o.get-thriving.com."
  type         = "TXT"
  ttl          = 1800
  rrdatas      = ["\"1ff19aa986\""]
}

resource "google_dns_record_set" "thrive_main_root_mx" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "get-thriving.com."
  type         = "MX"
  ttl          = 3600
  rrdatas = [
    "10 aspmx.l.google.com.",
    "20 alt1.aspmx.l.google.com.",
    "30 alt2.aspmx.l.google.com.",
    "40 alt3.aspmx.l.google.com.",
    "50 alt4.aspmx.l.google.com.",
  ]
}

resource "google_dns_record_set" "thrive_main_updates_resend_domainkey_dkim_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "resend._domainkey.updates.get-thriving.com."
  type         = "TXT"
  ttl          = 3600
  rrdatas      = ["\"p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDNc89GW/waqQBR+icPjcGtZWfPOomD1qQxPGqZcx+HkLgxWQ+fuUwIi4XYwPJYYjOjzVC5EddA+HgtHkoJINNVWgvzdEI3ZjFN7+d3WQrHancY23IDucqgwAyhDcb0+xbiS6IVP02BZAVKrdZ3+5uQYiTQ8nneA0HRhtzazrby0QIDAQAB\""]
}

resource "google_dns_record_set" "thrive_main_updates_send_mx" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "send.updates.get-thriving.com."
  type         = "MX"
  ttl          = 3600
  rrdatas      = ["10 feedback-smtp.eu-west-1.amazonses.com."]
}

resource "google_dns_record_set" "thrive_main_updates_send_spf_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "send.updates.get-thriving.com."
  type         = "TXT"
  ttl          = 3600
  rrdatas      = ["\"v=spf1 include:amazonses.com ~all\""]
}

resource "google_dns_record_set" "thrive_main_updates_spf_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "updates.get-thriving.com."
  type         = "TXT"
  ttl          = 3600
  rrdatas      = ["\"v=spf1 include:amazonses.com ~all\""]
}

resource "google_dns_record_set" "thrive_main_dmarc_txt" {
  project      = google_project.get_thriving_main.project_id
  managed_zone = google_dns_managed_zone.thrive_main.name
  name         = "_dmarc.get-thriving.com."
  type         = "TXT"
  ttl          = 3600
  rrdatas      = ["\"v=DMARC1; p=none;\""]
}

resource "google_compute_network" "default" {
  project                                   = google_project.get_thriving_main.project_id
  name                                      = "default"
  description                               = "Default network for the project"
  auto_create_subnetworks                   = true
  delete_default_routes_on_create           = false
  enable_ula_internal_ipv6                  = false
  gateway_ipv4                              = null
  internal_ipv6_range                       = null
  mtu                                       = 0
  network_firewall_policy_enforcement_order = "AFTER_CLASSIC_FIREWALL"
  routing_mode                              = "REGIONAL"
}

variable "WEBAPI_TESTING_PORT" {
  description = "On staging machines this http port is accessible for testing"
  type        = string
  sensitive   = false
}

variable "PUBLISHED_TESTING_PORT" {
  description = "On staging machines this http port is accessible for testing the published service"
  type        = string
  sensitive   = false
}

resource "google_compute_firewall" "default_allow_http" {
  project = google_project.get_thriving_main.project_id
  name    = "default-allow-http"
  network = google_compute_network.default.self_link

  direction     = "INGRESS"
  priority      = 1000
  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["http-server"]

  allow {
    protocol = "tcp"
    ports    = ["80", var.WEBAPI_TESTING_PORT, var.PUBLISHED_TESTING_PORT]
  }
}

resource "google_compute_firewall" "default_allow_https" {
  project = google_project.get_thriving_main.project_id
  name    = "default-allow-https"
  network = google_compute_network.default.self_link

  direction     = "INGRESS"
  priority      = 1000
  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["https-server"]

  allow {
    protocol = "tcp"
    ports    = ["443", "8000", "80"]
  }
}

resource "google_compute_firewall" "default_allow_icmp" {
  project = google_project.get_thriving_main.project_id
  name    = "default-allow-icmp"
  network = google_compute_network.default.self_link

  description   = "Allow ICMP from anywhere"
  direction     = "INGRESS"
  priority      = 65534
  source_ranges = ["0.0.0.0/0"]

  allow {
    protocol = "icmp"
  }
}

resource "google_compute_firewall" "default_allow_internal" {
  project = google_project.get_thriving_main.project_id
  name    = "default-allow-internal"
  network = google_compute_network.default.self_link

  description   = "Allow internal traffic on the default network"
  direction     = "INGRESS"
  priority      = 65534
  source_ranges = ["10.128.0.0/9"]

  allow {
    protocol = "tcp"
    ports    = ["0-65535"]
  }

  allow {
    protocol = "udp"
    ports    = ["0-65535"]
  }

  allow {
    protocol = "icmp"
  }
}

resource "google_compute_firewall" "default_allow_rdp" {
  project = google_project.get_thriving_main.project_id
  name    = "default-allow-rdp"
  network = google_compute_network.default.self_link

  description   = "Allow RDP from anywhere"
  direction     = "INGRESS"
  priority      = 65534
  source_ranges = ["0.0.0.0/0"]

  allow {
    protocol = "tcp"
    ports    = ["3389"]
  }
}

resource "google_compute_firewall" "default_allow_ssh" {
  project = google_project.get_thriving_main.project_id
  name    = "default-allow-ssh"
  network = google_compute_network.default.self_link

  description   = "Allow SSH from anywhere"
  direction     = "INGRESS"
  priority      = 65534
  source_ranges = ["0.0.0.0/0"]

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
}

## Oauth

### Terraform doesn't have good support for Oauth here yet

# Docker Hub

## Setup

variable "DOCKER_REGISTRY_NAME" {
  description = "The docker registry name"
  type        = string
}

variable "DOCKER_REGISTRY_USER" {
  description = "The user for the Docker registry"
  type        = string
  sensitive   = true
}

variable "DOCKER_REGISTRY_PASS" {
  description = "The password for the Docker registry"
  type        = string
  sensitive   = true
}

provider "docker" {
  username = var.DOCKER_REGISTRY_USER
  password = var.DOCKER_REGISTRY_PASS
}

## Repositories

resource "docker_hub_repository" "cli" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "cli"
  description = "This is the repository for the CLI app"
}

resource "docker_hub_repository" "webapi_srv" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-srv"
  description = "This is the repository for the WebAPI server"
}

resource "docker_hub_repository" "webapi_gc_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-gc-do-all"
  description = "This is the repository for the WebAPI gc-do-all cron"
}

resource "docker_hub_repository" "webapi_clear_abandoned_users_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-clear-abandoned-users-do-all"
  description = "This is the repository for the WebAPI clear-abandoned-users-do-all cron"
}

resource "docker_hub_repository" "webapi_commerce_sync_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-commerce-sync-do-all"
  description = "This is the repository for the WebAPI commerce-sync-do-all cron"
}

resource "docker_hub_repository" "webapi_image_gc_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-image-gc-do-all"
  description = "This is the repository for the WebAPI image-gc-do-all cron"
}

resource "docker_hub_repository" "webapi_sync_google_user_data_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-sync-google-user-data-do-all"
  description = "This is the repository for the WebAPI sync-google-user-data-do-all cron"
}

resource "docker_hub_repository" "webapi_gen_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-gen-do-all"
  description = "This is the repository for the WebAPI gen-do-all cron"
}

resource "docker_hub_repository" "webapi_schedule_external_sync_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-schedule-external-sync-do-all"
  description = "This is the repository for the WebAPI schedule-external-sync-do-all cron"
}

resource "docker_hub_repository" "webapi_search_index_backfill_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-search-index-backfill-do-all"
  description = "This is the repository for the WebAPI search-index-backfill-do-all cron"
}

resource "docker_hub_repository" "webapi_crm_backfill_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-crm-backfill-do-all"
  description = "This is the repository for the WebAPI crm-backfill-do-all cron"
}

resource "docker_hub_repository" "webapi_search_mutation_log_drain_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-search-mutation-log-drain-do-all"
  description = "This is the repository for the WebAPI search-mutation-log-drain-do-all cron"
}

resource "docker_hub_repository" "webapi_search_mutation_requeue_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-search-mutation-requeue-do-all"
  description = "This is the repository for the WebAPI search-mutation-requeue-do-all cron"
}

resource "docker_hub_repository" "webapi_stats_do_all" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webapi-stats-do-all"
  description = "This is the repository for the WebAPI stats-do-all cron"
}

resource "docker_hub_repository" "api" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "api"
  description = "This is the repository for the external API"
}

resource "docker_hub_repository" "mcp" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "mcp"
  description = "This is the repository for the MCP server"
}

resource "docker_hub_repository" "webhooks" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webhooks"
  description = "This is the repository for the webhooks service"
}

resource "docker_hub_repository" "webui" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "webui"
  description = "This is the repository for the WebUI"
}

resource "docker_hub_repository" "published" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "published"
  description = "This is the repository for the published pages service"
}

resource "docker_hub_repository" "docs" {
  namespace   = var.DOCKER_REGISTRY_NAME
  name        = "docs"
  description = "This is the repository for the docs server"
}


# Render

## Setup

variable "RENDER_OWNER_ID" {
  description = "The owner for the Render provider"
  type        = string
  sensitive   = true
}


variable "RENDER_AUTH_TOKEN" {
  description = "The authentication token for Render provider"
  type        = string
  sensitive   = true
}

provider "render" {
  owner_id = var.RENDER_OWNER_ID
  api_key  = var.RENDER_AUTH_TOKEN
}

## Project

resource "render_project" "thrive" {
  name = "Thrive"
  environments = {
    "Production" : {
      name : "Production",
      protected_status : "unprotected"
    },
  }
}

# Sentry

## Setup

variable "SENTRY_AUTH_TOKEN" {
  description = "The authentication token for Sentry provider"
  type        = string
  sensitive   = true
}

provider "sentry" {
  token = var.SENTRY_AUTH_TOKEN
}

data "sentry_organization" "main" {
  slug = "get-thriving"
}

resource "sentry_team" "thrive" {
  organization = data.sentry_organization.main.slug
  name         = "Thrive"
}

## Projects

resource "sentry_project" "webapi_srv" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-srv"
  slug         = "webapi-srv"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_gc_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-gc-do-all"
  slug         = "webapi-gc-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_clear_abandoned_users_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-clear-abandoned-users-do-all"
  slug         = "webapi-clear-abandoned-users-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_commerce_sync_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-commerce-sync-do-all"
  slug         = "webapi-commerce-sync-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_image_gc_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-image-gc-do-all"
  slug         = "webapi-image-gc-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_sync_google_user_data_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-sync-google-user-data-do-all"
  slug         = "webapi-sync-google-user-data-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_gen_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-gen-do-all"
  slug         = "webapi-gen-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_schedule_external_sync_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-schedule-external-sync-do-all"
  slug         = "webapi-schedule-external-sync-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_search_index_backfill_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-search-index-backfill-do-all"
  slug         = "webapi-search-index-backfill-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_crm_backfill_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-crm-backfill-do-all"
  slug         = "webapi-crm-backfill-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_search_mutation_log_drain_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-search-mutation-log-drain-do-all"
  slug         = "webapi-search-mutation-log-drain-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_search_mutation_requeue_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-search-mutation-requeue-do-all"
  slug         = "webapi-search-mutation-requeue-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "webapi_stats_do_all" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webapi-stats-do-all"
  slug         = "webapi-stats-do-all"
  platform     = "python-fastapi"
}

resource "sentry_project" "api" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "api"
  slug         = "api"
  platform     = "python-fastapi"
}

resource "sentry_project" "mcp" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "mcp"
  slug         = "mcp"
  platform     = "python-fastapi"
}

resource "sentry_project" "webhooks" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webhooks"
  slug         = "webhooks"
  platform     = "python-fastapi"
}

resource "sentry_project" "webui" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "webui"
  slug         = "webui"
  platform     = "javascript-remix"
}

resource "sentry_project" "published" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "published"
  slug         = "published"
  platform     = "javascript-remix"
}

resource "sentry_project" "cli" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "cli"
  slug         = "cli"
  platform     = "python"
}

resource "sentry_project" "desktop" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "desktop"
  slug         = "desktop"
  platform     = "electron"
}

resource "sentry_project" "mobile" {
  organization = data.sentry_organization.main.slug
  teams        = [sentry_team.thrive.slug]
  name         = "mobile"
  slug         = "mobile"
  platform     = "capacitor"
}

# Algolia

variable "ALGOLIA_APP_ID" {
  description = "The Algolia App id"
  type        = string
  sensitive   = true
}

variable "ALGOLIA_ADMIN_API_KEY" {
  description = "The Algolia Admin API Key"
  type        = string
  sensitive   = true
}

provider "algolia" {
  app_id  = var.ALGOLIA_APP_ID
  api_key = var.ALGOLIA_ADMIN_API_KEY
}

# Entity search indices (schema aligned with SQLite `search_index` in
# jupiter.core.common.search.impl.sqlite.repository.SqliteSearchRepository), plus `instance`
# for per-deployment filtering. Searchable attributes and facets must stay in
# sync with ``ALGOLIA_ENTITIES_INDEX_SETTINGS`` in
# ``src/core/jupiter/core/common/search/impl/algolia/index_settings.py``.
#
# Index names follow docs/universe.md: {universe}-{environment}-entities. The map
# keys below are this stack's deployment slots; each slot sets which universe /
# environment that index serves.

locals {
  algolia_entities_index_specs = {
    production = {
      universe    = "thrive"
      environment = "production"
    }
    staging = {
      universe    = "thrive"
      environment = "staging"
    }
    local = {
      universe    = "dev"
      environment = "local"
    }
  }

  algolia_entities_index_names = {
    for key, spec in local.algolia_entities_index_specs :
    key => "${spec.universe}-${spec.environment}-entities"
  }
}

resource "algolia_index" "entities" {
  for_each = local.algolia_entities_index_names
  name     = each.value


  deletion_protection = false
  attributes_config {
    searchable_attributes = [
      "name",
      "note",
      "location_name",
      "location_address",
      "location_country",
      "location_gps",
    ]

    attributes_for_faceting = [
      "filterOnly(workspace_ref_id)",
      "filterOnly(search_domain_ref_id)",
      "filterOnly(ref_id)",
      "instance",
      "entity_tag",
      "archived",
      "filterOnly(tag_ref_ids)",
      "filterOnly(contact_ref_ids)",
      "filterOnly(location_ref_ids)",
      "filterOnly(visible_to)",
    ]

    attributes_to_retrieve = [
      "workspace_ref_id",
      "search_domain_ref_id",
      "entity_tag",
      "parent_ref_id",
      "ref_id",
      "name",
      "note",
      "location_name",
      "location_address",
      "location_country",
      "location_gps",
      "archived",
      "created_time",
      "last_modified_time",
      "archived_time",
      "tag_ref_ids",
      "contact_ref_ids",
      "location_ref_ids",
      "instance",
    ]
  }

  performance_config {
    numeric_attributes_for_filtering = [
      "created_time",
      "last_modified_time",
      "archived_time",
    ]
  }

  highlight_and_snippet_config {
    attributes_to_highlight = [
      "name",
      "note",
      "location_name",
      "location_address",
      "location_country",
      "location_gps",
    ]
    attributes_to_snippet = [
      "name:64",
      "note:64",
      "location_name:64",
      "location_address:64",
      "location_country:64",
      "location_gps:64",
    ]
  }
}

# Resend

variable "RESEND_API_KEY" {
  description = "The API key for the Resend provider"
  type        = string
  sensitive   = true
}

provider "resend" {
  api_key = var.RESEND_API_KEY
}

resource "resend_domain" "updates" {
  name           = "updates.get-thriving.com"
  region         = "eu-west-1"
  open_tracking  = false
  click_tracking = false
  tls            = "opportunistic"
}

resource "resend_domain_verification" "updates" {
  domain_id = resend_domain.updates.id

  depends_on = [
    google_dns_record_set.thrive_main_updates_resend_domainkey_dkim_txt,
    google_dns_record_set.thrive_main_updates_send_mx,
    google_dns_record_set.thrive_main_updates_send_spf_txt,
    google_dns_record_set.thrive_main_dmarc_txt,
  ]
}

# Stripe
#
# What Thrive sells (ADR 0024). Everything is referred to by lookup key, never
# by id: `src/core/jupiter/core/commerce/sub/subscription/price_lookup_key.py` has the same keys.
# The amounts are in cents, USD.
#
# Stripe's prices can't change their amount: to change one, make a new price,
# move the lookup key to it (`transfer_lookup_key`), and archive the old one.
#
# This runs with one key, so it makes the catalog of one mode: the live key makes
# the live one. The test-mode catalog is made by running it with a test key
# against a state of its own (`terraform init -backend-config=prefix=envs/stripe-test`),
# so that a test-mode run can never touch the live objects.

variable "STRIPE_API_KEY" {
  description = "The secret (or restricted) API key for the Stripe provider"
  type        = string
  sensitive   = true
}

provider "stripe" {
  api_key = var.STRIPE_API_KEY
}

locals {
  # The version of Stripe's API that commerce talks, and that the webhook
  # endpoint renders its events as. Keep it equal to STRIPE_API_VERSION in
  # `src/core/jupiter/core/commerce/stripe_api_version.py`, which a test checks.
  stripe_api_version = "2026-11-18.endive"
}

resource "stripe_product" "thrive" {
  name        = "Thrive"
  description = "A hosted Thrive account."
  type        = "service"
}

resource "stripe_product" "thrive_self_hosted" {
  name        = "Thrive Self-hosted"
  description = "A license for a Thrive instance you run yourself."
  type        = "service"
}

resource "stripe_price" "hosted_monthly" {
  product     = stripe_product.thrive.id
  currency    = "usd"
  unit_amount = 500
  lookup_key  = "hosted_monthly"
  nickname    = "Hosted, monthly"

  recurring {
    interval = "month"
  }
}

resource "stripe_price" "hosted_yearly" {
  product     = stripe_product.thrive.id
  currency    = "usd"
  unit_amount = 5000
  lookup_key  = "hosted_yearly"
  nickname    = "Hosted, yearly"

  recurring {
    interval = "year"
  }
}

resource "stripe_price" "selfhosted_yearly" {
  product     = stripe_product.thrive_self_hosted.id
  currency    = "usd"
  unit_amount = 5000
  lookup_key  = "selfhosted_yearly"
  nickname    = "Self-hosted, yearly"

  recurring {
    interval = "year"
  }
}

# Where Stripe pushes events: the route of the webhooks service
# (`STRIPE_WEBHOOK_ROUTE` in `src/core/jupiter/core/commerce/stripe_webhook_route.py`)
# on the host it is served from. It comes in as a variable, so that the host isn't
# written here, and a test keeps the path of the one in `Config.infra` equal to the
# route. The events are the ones commerce acts on: `StripeEventType`, which a test
# also keeps in step.
variable "STRIPE_WEBHOOK_URL" {
  description = "The URL Stripe pushes its events to: the webhooks service's host and the Stripe webhook route"
  type        = string
}

resource "stripe_webhook_endpoint" "commerce" {
  url         = var.STRIPE_WEBHOOK_URL
  api_version = local.stripe_api_version
  description = "Thrive commerce (ADR 0024)"

  enabled_events = [
    "checkout.session.completed",
    "invoice.paid",
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "charge.refunded",
  ]
}

# The customer portal. Hosted customers can switch between the monthly and the
# yearly price and cancel at the end of the period, and nothing else about their
# plan. Self-hosted buyers have no way to switch, as their product isn't listed,
# and get in through the hosted login page, which needs only their email.
resource "stripe_billing_portal_configuration" "commerce" {
  name = "Thrive"

  features = {
    customer_update = {
      enabled         = true
      allowed_updates = ["email", "name"]
    }

    invoice_history = {
      enabled = true
    }

    payment_method_update = {
      enabled = true
    }

    subscription_cancel = {
      enabled = true
      mode    = "at_period_end"
    }

    subscription_update = {
      enabled                 = true
      default_allowed_updates = ["price"]
      proration_behavior      = "create_prorations"

      products = [
        {
          product = stripe_product.thrive.id
          prices = [
            stripe_price.hosted_monthly.id,
            stripe_price.hosted_yearly.id,
          ]
        },
      ]
    }
  }

  login_page = {
    enabled = true
  }
}

# The signing secret of the webhook endpoint, for STRIPE_WEBHOOK_SECRET on Render:
# `terraform output -raw stripe_webhook_secret`. Stripe only gives it out when the
# endpoint is created, so an endpoint that was imported has none here. Roll its
# secret in the Dashboard (Developers, Webhooks) and set that.
output "stripe_webhook_secret" {
  description = "The signing secret of the Stripe webhook endpoint"
  value       = stripe_webhook_endpoint.commerce.secret
  sensitive   = true
}

# The login page of the customer portal, which self-hosted buyers are sent to to
# manage their subscription.
output "stripe_portal_login_url" {
  description = "Where self-hosted buyers log in to the Stripe customer portal"
  value       = stripe_billing_portal_configuration.commerce.login_page.url
}
