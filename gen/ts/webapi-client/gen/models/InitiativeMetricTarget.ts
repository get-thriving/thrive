/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InitiativeCheckpoint } from './InitiativeCheckpoint';
import type { InitiativeTargetSide } from './InitiativeTargetSide';
/**
 * Where a metric should get to.
 *
 * The checkpoints are values of the metric. The last one can be one to hold for
 * some months, once it is reached.
 *
 */
export type InitiativeMetricTarget = {
    kind: InitiativeMetricTarget.kind;
    side: InitiativeTargetSide;
    checkpoints: Array<InitiativeCheckpoint>;
    hold_for_months?: (number | null);
};
export namespace InitiativeMetricTarget {
    export enum kind {
        METRIC = 'metric',
    }
}

