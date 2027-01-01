/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { InitiativeCheckpointState } from './InitiativeCheckpointState';
/**
 * How one checkpoint went: what was wanted by when, and what there was.
 *
 * The day is that of what there was, for a metric. The counts are of the stretch
 * that leads to the checkpoint, for a share of the times something is due.
 *
 */
export type InitiativeCheckpointProgress = {
    value: number;
    date: ADate;
    state: InitiativeCheckpointState;
    actual?: (number | null);
    actual_on?: (ADate | null);
    done_cnt?: (number | null);
    total_cnt?: (number | null);
};

