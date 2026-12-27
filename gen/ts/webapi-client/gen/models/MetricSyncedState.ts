/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { MetricName } from './MetricName';
import type { RecurringTaskGenParams } from './RecurringTaskGenParams';
import type { Timestamp } from './Timestamp';
/**
 * The fields of a metric that its collection tasks are made from, as last synced.
 *
 * Exactly what the gen copies onto the tasks: the name and the collection
 * params, whose absence means it has no tasks. The rest (its icon, direction,
 * unit, scheduling params) is not copied onto them, so a change to it leaves
 * the metric in sync.
 *
 */
export type MetricSyncedState = {
    name: MetricName;
    collection_params?: (RecurringTaskGenParams | null);
    synced_time: Timestamp;
};

