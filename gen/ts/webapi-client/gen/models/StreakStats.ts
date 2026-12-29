/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StreakKind } from './StreakKind';
import type { StreakRun } from './StreakRun';
import type { Timestamp } from './Timestamp';
/**
 * Statistics about a streak, worked out from the days it is made of.
 *
 * Whether the last run still goes on is not kept here, as it changes with the
 * days that go by, and not just with what is done.
 *
 */
export type StreakStats = {
    created_time: Timestamp;
    last_modified_time: Timestamp;
    score_log_ref_id: string;
    kind: StreakKind;
    last_run?: (StreakRun | null);
    best_run?: (StreakRun | null);
};

