/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { LicenseChannel } from './LicenseChannel';
import type { LicenseSeats } from './LicenseSeats';
import type { StripeInvoiceId } from './StripeInvoiceId';
import type { Timestamp } from './Timestamp';
/**
 * What a customer sees about an invoice: the period it paid for.
 *
 * It is made from the license issued for the invoice, which is the record of
 * what was paid for. The license itself, the token, is left out.
 *
 */
export type InvoiceSummary = {
    ref_id: EntityId;
    subscription_ref_id: EntityId;
    stripe_invoice_id: StripeInvoiceId;
    channel: LicenseChannel;
    seats: LicenseSeats;
    starts_at: Timestamp;
    ends_at: Timestamp;
    revoked_at?: (Timestamp | null);
    issued_time: Timestamp;
};

