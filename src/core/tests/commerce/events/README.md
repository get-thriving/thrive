# Stripe test-mode events

Events shaped like the ones Stripe's test mode pushes to the webhook on the
API version pinned in `stripe_api_version.py`, trimmed to what commerce reads.
The tests sign them with a made-up secret, as Stripe would with the endpoint's.

To check them against the real thing, run `stripe listen` and `stripe trigger`
(see the manual check in `.design/commerce/commerce.md`), and compare.
