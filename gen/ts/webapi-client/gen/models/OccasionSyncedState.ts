/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { Birthday } from './Birthday';
import type { OccasionKind } from './OccasionKind';
import type { OccasionName } from './OccasionName';
import type { Timestamp } from './Timestamp';
/**
 * The fields of an occasion that its tasks and blocks are made from.
 *
 * Its name, kind and date, as last synced. Its scheduling params are not
 * copied onto them, so a change to them leaves the occasion in sync.
 *
 */
export type OccasionSyncedState = {
    name: OccasionName;
    kind: OccasionKind;
    date: Birthday;
    synced_time: Timestamp;
};

