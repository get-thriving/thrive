<!-- markdownlint-disable-file MD013 -->

# Commerce sync cron

**Schedule:** Hourly (`0 * * * *`), set on `SyncSubscriptionsUseCase` via `background_mutation_use_case`.

**What it does:** Reads every subscription that is not canceled from Stripe, mirrors it and its customer, and reconciles it, which issues the licenses its paid invoices are due and, for a hosted subscription, installs them for the user. It catches what the webhook missed (ADR 0024). Reconciling is idempotent, so what the webhook already did is not done twice.

**Operational notes:** Hosted only: it needs `COMMERCE=stripe`, `STRIPE_API_KEY` and the license signing key (`LICENSE_SIGNING_KID`, `LICENSE_SIGNING_PRIVATE_KEY`), and it is not in the self-hosted compose file. One subscription failing is logged and does not stop the others. Implementation lives in core; this folder documents the WebAPI-scheduled cron only.
