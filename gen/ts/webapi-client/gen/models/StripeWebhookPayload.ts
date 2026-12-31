/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * The body of a delivery of Stripe's webhook, exactly as Stripe sent it.
 *
 * The signature is over these exact bytes, so it is kept as it came and checked
 * before anything is read from it. It carries what customers gave Stripe (their
 * names and emails), which is why it is never written to the event store.
 *
 */
export type StripeWebhookPayload = string;
