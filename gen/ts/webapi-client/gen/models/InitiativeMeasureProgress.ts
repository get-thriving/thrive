/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { InitiativeCheckpointProgress } from './InitiativeCheckpointProgress';
import type { InitiativeProgressState } from './InitiativeProgressState';
/**
 * How an outcome or an effort is going, in numbers.
 *
 * The percents, from 0 to 100, are for a bar and the tick on it. The current and
 * expected values are the same two in the unit of the checkpoints.
 *
 */
export type InitiativeMeasureProgress = {
    state: InitiativeProgressState;
    percent: number;
    expected_percent?: (number | null);
    current?: (number | null);
    expected?: (number | null);
    checkpoints: Array<InitiativeCheckpointProgress>;
    holding_since?: (ADate | null);
    holding_until?: (ADate | null);
};

