/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ChoreName } from './ChoreName';
import type { RecurringTaskGenParams } from './RecurringTaskGenParams';
import type { Timestamp } from './Timestamp';
/**
 * The fields of a chore that its inbox tasks are made from, as last synced.
 *
 * Exactly what the gen copies onto the tasks: the name, whether it is key and
 * the gen params. The rest only says whether a task is made at all (its dates,
 * whether it is a must do, whether it is suspended) or is not copied onto the
 * tasks (its scheduling params, its life plan), so a change to them leaves the
 * chore in sync.
 *
 */
export type ChoreSyncedState = {
    name: ChoreName;
    is_key: boolean;
    gen_params: RecurringTaskGenParams;
    synced_time: Timestamp;
};

