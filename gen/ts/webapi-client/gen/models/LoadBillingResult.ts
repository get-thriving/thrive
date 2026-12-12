/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CustomerSummary } from './CustomerSummary';
import type { InvoiceSummary } from './InvoiceSummary';
import type { SubscriptionSummary } from './SubscriptionSummary';
/**
 * Load billing result.
 */
export type LoadBillingResult = {
    customer?: (CustomerSummary | null);
    subscriptions: Array<SubscriptionSummary>;
    invoices: Array<InvoiceSummary>;
};

