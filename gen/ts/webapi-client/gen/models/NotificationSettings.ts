/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { TimeInDay } from './TimeInDay';
import type { Timestamp } from './Timestamp';
/**
 * Which nudges a user gets, and when on the clock of where they live.
 *
 * It is the same for all of their devices. Whether a device gets any at all is for
 * each device to say (`DeviceNotificationSettings`).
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
    wants_habits_of_the_day: boolean;
    wants_streak_last_call: boolean;
    habits_of_the_day_time: TimeInDay;
    streak_last_call_time: TimeInDay;
};

