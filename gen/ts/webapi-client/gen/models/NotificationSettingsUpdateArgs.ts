/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { TimeInDay } from './TimeInDay';
/**
 * NotificationSettingsUpdate args.
 */
export type NotificationSettingsUpdateArgs = {
    wants_habits_of_the_day: {
        should_change: boolean;
        value?: boolean;
    };
    wants_streak_last_call: {
        should_change: boolean;
        value?: boolean;
    };
    habits_of_the_day_time: {
        should_change: boolean;
        value?: TimeInDay;
    };
    streak_last_call_time: {
        should_change: boolean;
        value?: TimeInDay;
    };
};

