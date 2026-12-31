/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { UserStreak } from './UserStreak';
/**
 * An overview of the streaks of a user.
 */
export type UserStreakOverview = {
    today: ADate;
    any_task: UserStreak;
    any_habit?: (UserStreak | null);
    vacation_until?: (ADate | null);
};

