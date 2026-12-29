/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { UserStreakOverview } from './UserStreakOverview';
/**
 * The result of recording a task in the streaks of a user.
 */
export type RecordStreakResult = {
    has_new_any_task_day: boolean;
    has_new_any_habit_day: boolean;
    streak_overview: UserStreakOverview;
};

