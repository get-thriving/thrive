/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { InitiativeCheckpointState } from './InitiativeCheckpointState';
/**
 * How one checkpoint went: what was wanted by when, and what there was.
 */
export type InitiativeCheckpointProgress = {
    value: number;
    date: ADate;
    state: InitiativeCheckpointState;
    actual?: (number | null);
};

