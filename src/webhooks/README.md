# Webhooks

The front door for what other systems push to Thrive, such as Stripe's events.

It takes a delivery, checks it is not oversized, and hands the body and the headers
on to the WebAPI untouched. It does not read the body: the WebAPI checks the
signature and acts on the event (ADR 0024), and it answers for the delivery, so
that the sender tries again when something failed.
