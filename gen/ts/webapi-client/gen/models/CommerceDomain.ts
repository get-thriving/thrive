/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
/**
 * The singleton commerce domain: what has been sold, through Stripe.
 *
 * It sits above users and workspaces, because a self-hosted buyer has neither
 * (ADR 0024). Stripe owns this state and Thrive mirrors it, so the customers,
 * their subscriptions and the licenses commerce signed for them all sit here,
 * along with the events that were already processed.
 *
 */
export type CommerceDomain = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
};

