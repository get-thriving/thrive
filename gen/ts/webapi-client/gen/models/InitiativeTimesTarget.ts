/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InitiativeCheckpoint } from './InitiativeCheckpoint';
/**
 * How many times to do a habit or chore.
 *
 * The checkpoints are numbers of times since the start of the initiative.
 *
 */
export type InitiativeTimesTarget = {
    kind: InitiativeTimesTarget.kind;
    checkpoints: Array<InitiativeCheckpoint>;
};
export namespace InitiativeTimesTarget {
    export enum kind {
        TIMES = 'times',
    }
}

