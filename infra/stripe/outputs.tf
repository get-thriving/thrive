# The signing secret of the webhook endpoint, for STRIPE_WEBHOOK_SECRET. Stripe
# only gives it out when the endpoint is created, so an endpoint that was imported
# has none here: roll its secret in the Dashboard (Developers, Webhooks) and set
# that. Empty for an account with no endpoint.
output "webhook_secret" {
  description = "The signing secret of the Stripe webhook endpoint"
  value       = one(stripe_webhook_endpoint.commerce[*].secret)
  sensitive   = true
}

# The login page of the customer portal, which self-hosted buyers are sent to to
# manage their subscription.
output "portal_login_url" {
  description = "Where self-hosted buyers log in to the Stripe customer portal"
  value       = stripe_billing_portal_configuration.commerce.login_page.url
}
