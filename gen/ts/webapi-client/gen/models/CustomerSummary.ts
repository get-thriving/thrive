/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { EntityId } from './EntityId';
import type { StripeCustomerId } from './StripeCustomerId';
/**
 * What a customer sees about themselves: who Stripe bills.
 */
export type CustomerSummary = {
    ref_id: EntityId;
    stripe_customer_id: StripeCustomerId;
    email?: (EmailAddress | null);
};

