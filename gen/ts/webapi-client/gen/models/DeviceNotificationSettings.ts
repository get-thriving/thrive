/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { NotificationKind } from './NotificationKind';
import type { PushAddress } from './PushAddress';
import type { Timestamp } from './Timestamp';
/**
 * Which nudges a device gets, and where they are sent to.
 *
 * A device has none until its user turns notifications on there.
 *
 */
export type DeviceNotificationSettings = {
    created_time: Timestamp;
    last_modified_time: Timestamp;
    device_ref_id: string;
    user_ref_id: EntityId;
    kinds: Array<NotificationKind>;
    push_address?: (PushAddress | null);
};

