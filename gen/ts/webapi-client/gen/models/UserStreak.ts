/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StreakRun } from './StreakRun';
/**
 * How a user stands with a streak.
 */
export type UserStreak = {
    current_run?: (StreakRun | null);
    last_run?: (StreakRun | null);
    best_run?: (StreakRun | null);
    has_today: boolean;
};

