/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { NotificationDelivery } from './NotificationDelivery';
import type { NotificationKind } from './NotificationKind';
import type { NotificationOutcome } from './NotificationOutcome';
import type { Timestamp } from './Timestamp';
/**
 * What was decided about a nudge, for a user on a day of theirs.
 *
 * There is one for each kind and day, whatever was decided, and it is what keeps a
 * nudge from being sent twice (ADR 0032).
 *
 */
export type NotificationLogEntry = {
    created_time: Timestamp;
    last_modified_time: Timestamp;
    user_ref_id: string;
    kind: NotificationKind;
    date: ADate;
    outcome: NotificationOutcome;
    deliveries: Array<NotificationDelivery>;
};

