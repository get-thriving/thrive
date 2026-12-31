/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InvoiceSummary } from './InvoiceSummary';
import type { SubscriptionSummary } from './SubscriptionSummary';
/**
 * Subscription load result.
 */
export type SubscriptionLoadResult = {
    subscription: SubscriptionSummary;
    invoices: Array<InvoiceSummary>;
};

