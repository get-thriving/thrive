variable "webhook_url" {
  description = "The URL Stripe pushes its events to: the webhooks service's host and the Stripe webhook route. Empty for an account that has no endpoint."
  type        = string
  default     = ""
}
