/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { TimeInDay } from './TimeInDay';
import type { Timestamp } from './Timestamp';
/**
 * When a user gets their nudges, on the clock of where they live.
 *
 * Which device gets what is for each device to say (`DeviceNotificationSettings`).
 *
 */
export type NotificationSettings = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    user_ref_id: string;
    habits_of_the_day_time: TimeInDay;
    streak_last_call_time: TimeInDay;
};

