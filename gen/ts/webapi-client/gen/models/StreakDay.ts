/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
/**
 * The inbox tasks a user marked done on a day, in their time zone.
 *
 * It keeps the tasks, and not just that there were some, so that reopening one
 * of two leaves the day counted.
 *
 */
export type StreakDay = {
    created_time: Timestamp;
    last_modified_time: Timestamp;
    score_log_ref_id: string;
    date: ADate;
    inbox_task_ref_ids: Array<EntityId>;
    habit_inbox_task_ref_ids: Array<EntityId>;
};

