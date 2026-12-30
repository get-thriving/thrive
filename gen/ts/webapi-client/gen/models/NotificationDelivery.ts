/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { NotificationDeliveryStatus } from './NotificationDeliveryStatus';
/**
 * What came of a nudge on one device.
 */
export type NotificationDelivery = {
    device_ref_id: EntityId;
    status: NotificationDeliveryStatus;
};

