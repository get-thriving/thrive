/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { LicenseChannel } from './LicenseChannel';
import type { LicenseeName } from './LicenseeName';
import type { PriceLookupKey } from './PriceLookupKey';
import type { StripeSubscriptionId } from './StripeSubscriptionId';
import type { SubscriptionStatus } from './SubscriptionStatus';
import type { Timestamp } from './Timestamp';
/**
 * What a customer sees about a subscription: what it is for and where it stands.
 */
export type SubscriptionSummary = {
    ref_id: EntityId;
    stripe_subscription_id: StripeSubscriptionId;
    channel: LicenseChannel;
    price_lookup_key: PriceLookupKey;
    status: SubscriptionStatus;
    current_period_end: Timestamp;
    cancel_at_period_end: boolean;
    licensee_name?: (LicenseeName | null);
    last_synced_at: Timestamp;
};

