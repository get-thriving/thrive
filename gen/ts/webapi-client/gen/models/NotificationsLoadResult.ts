/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DeviceNotifications } from './DeviceNotifications';
import type { NotificationSettings } from './NotificationSettings';
/**
 * NotificationsLoad result.
 */
export type NotificationsLoadResult = {
    notification_settings: NotificationSettings;
    devices: Array<DeviceNotifications>;
    web_push_public_key?: (string | null);
};

