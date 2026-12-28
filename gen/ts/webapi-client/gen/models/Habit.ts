/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { HabitName } from './HabitName';
import type { HabitRepeatsStrategy } from './HabitRepeatsStrategy';
import type { HabitSyncedState } from './HabitSyncedState';
import type { RecurringTaskGenParams } from './RecurringTaskGenParams';
import type { SchedulingParams } from './SchedulingParams';
import type { Timestamp } from './Timestamp';
/**
 * A habit.
 */
export type Habit = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    name: HabitName;
    habit_collection_ref_id: string;
    aspect_ref_id: EntityId;
    chapter_ref_id?: (EntityId | null);
    goal_ref_id?: (EntityId | null);
    stack_ref_id?: (EntityId | null);
    is_key: boolean;
    gen_params: RecurringTaskGenParams;
    scheduling_params: SchedulingParams;
    suspended: boolean;
    repeats_strategy?: (HabitRepeatsStrategy | null);
    repeats_in_period_count?: (number | null);
    synced: HabitSyncedState;
    sync_pending_since?: (Timestamp | null);
};

