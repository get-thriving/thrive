/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { HabitName } from './HabitName';
import type { HabitRepeatsStrategy } from './HabitRepeatsStrategy';
import type { RecurringTaskGenParams } from './RecurringTaskGenParams';
import type { Timestamp } from './Timestamp';
/**
 * The fields of a habit that its inbox tasks are made from, as last synced.
 *
 * Exactly what the gen copies onto the tasks: the name, the gen params, whether
 * it is key and how it repeats. Its scheduling params are not copied onto the
 * tasks, nor is its life plan, so a change to them leaves the habit in sync.
 *
 */
export type HabitSyncedState = {
    name: HabitName;
    is_key: boolean;
    gen_params: RecurringTaskGenParams;
    repeats_strategy?: (HabitRepeatsStrategy | null);
    repeats_in_period_count?: (number | null);
    synced_time: Timestamp;
};

