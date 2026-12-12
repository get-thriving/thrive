/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StripeSignatureHeader } from './StripeSignatureHeader';
import type { StripeWebhookPayload } from './StripeWebhookPayload';
/**
 * Args for receiving a delivery of Stripe's webhook.
 */
export type ReceiveStripeWebhookArgs = {
    payload: StripeWebhookPayload;
    signature?: (StripeSignatureHeader | null);
};

