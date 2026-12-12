variable "webhook_url" {
  description = "The URL Stripe pushes its events to: the webhooks service's host and the Stripe webhook route. Empty for an account that has no endpoint."
  type        = string
  default     = ""
}

variable "product_images" {
  description = "URLs of the pictures Stripe shows for each product, in Checkout, on invoices and in the customer portal. Stripe fetches them, so they have to be public."
  type        = list(string)
  default     = []
}
