/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InitiativeCheckpoint } from './InitiativeCheckpoint';
/**
 * How much of a smart list to have done.
 *
 * The checkpoints are percents of its items.
 *
 */
export type InitiativeSmartListTarget = {
    kind: InitiativeSmartListTarget.kind;
    checkpoints: Array<InitiativeCheckpoint>;
};
export namespace InitiativeSmartListTarget {
    export enum kind {
        SMART_LIST = 'smart-list',
    }
}

