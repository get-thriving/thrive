/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { NotificationKind } from './NotificationKind';
/**
 * Which nudges a device gets, as its user sees it: without where they are sent.
 */
export type DeviceNotifications = {
    device_ref_id: EntityId;
    kinds: Array<NotificationKind>;
    is_connected: boolean;
};

