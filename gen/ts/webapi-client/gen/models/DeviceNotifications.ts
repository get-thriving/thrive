/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
/**
 * Whether a device gets nudges, as its user sees it: without where they are sent.
 */
export type DeviceNotifications = {
    device_ref_id: EntityId;
    is_on: boolean;
    is_connected: boolean;
};

