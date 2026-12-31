# What Thrive sells in one Stripe account (ADR 0024). The root makes one of these
# per account: production and the dev and ci sandboxes, each with its own
# provider, so that one apply keeps all of them in step. Everything is referred
# to by lookup key, never by id:
# `src/core/jupiter/core/commerce/sub/subscription/price_lookup_key.py` has the
# same keys. The amounts are in cents, USD.
#
# Stripe's prices can't change their amount: to change one, make a new price,
# move the lookup key to it (`transfer_lookup_key`), and archive the old one.
#
# Managed Payments, with Stripe as the merchant of record, is switched on in the
# Dashboard, once per Stripe account, and per Checkout Session by the client
# (`STRIPE_MANAGED_PAYMENTS`): neither can be done from here. What it needs from
# here is a tax code on every product that is eligible for it.

terraform {
  required_providers {
    stripe = {
      source  = "stripe/stripe"
      version = "0.3.1"
    }
  }
}

locals {
  # The version of Stripe's API that commerce talks, and that the webhook
  # endpoint renders its events as. Keep it equal to `StripeClient.API_VERSION` in
  # `src/core/jupiter/core/commerce/stripe_client.py`, which a test checks.
  stripe_api_version = "2026-11-18.endive"
}

# A hosted Thrive account is software as a service for personal use.
resource "stripe_product" "thrive" {
  name        = "Thrive"
  description = "A hosted Thrive account."
  type        = "service"
  tax_code    = "txcd_10103000"
  images      = var.product_images
}

# A license for software you run yourself is downloadable software, not a hosted
# account, and it is for personal use too. Managed Payments refuses to start a
# checkout for a product without a tax code.
resource "stripe_product" "thrive_self_hosted" {
  name        = "Thrive Self-hosted"
  description = "A license for a Thrive instance you run yourself."
  type        = "service"
  tax_code    = "txcd_10202000"
  images      = var.product_images
}

resource "stripe_price" "hosted_monthly" {
  product     = stripe_product.thrive.id
  currency    = "usd"
  unit_amount = 500
  lookup_key  = "hosted_monthly"
  nickname    = "Hosted, monthly"

  # Tax is added on top of the price: the customer pays it, and Stripe remits it.
  tax_behavior = "exclusive"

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

  tax_behavior = "exclusive"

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

  tax_behavior = "exclusive"

  recurring {
    interval = "year"
  }
}

# Where Stripe pushes events: the route of the webhooks service
# (`StripeClient.WEBHOOK_ROUTE` in `src/core/jupiter/core/commerce/stripe_client.py`)
# on the host it is served from. The host comes in as a variable, so that it isn't
# written here, and a test keeps the path of the production one in `Config.infra`
# equal to the route. The events are the ones commerce acts on: `StripeEventType`,
# which a test also keeps in step. An account with no URL has no endpoint: a
# sandbox that gets its events from `stripe listen` is one.
resource "stripe_webhook_endpoint" "commerce" {
  count = var.webhook_url == "" ? 0 : 1

  url         = var.webhook_url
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
      proration_behavior      = "always_invoice"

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
