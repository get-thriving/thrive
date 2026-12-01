/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StripeEventId } from './StripeEventId';
import type { StripeEventType } from './StripeEventType';
import type { StripeInvoiceId } from './StripeInvoiceId';
import type { StripeSubscriptionId } from './StripeSubscriptionId';
/**
 * Args for handling an event of Stripe.
 */
export type HandleStripeEventArgs = {
    event_id: StripeEventId;
    event_type: StripeEventType;
    subscription_id?: (StripeSubscriptionId | null);
    invoice_id?: (StripeInvoiceId | null);
};

