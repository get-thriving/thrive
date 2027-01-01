/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InitiativeCheckpoint } from './InitiativeCheckpoint';
/**
 * How often to do a habit or chore, of the times it is due.
 *
 * The checkpoints are percents, each of the stretch since the one before.
 *
 */
export type InitiativeShareTarget = {
    kind: InitiativeShareTarget.kind;
    checkpoints: Array<InitiativeCheckpoint>;
};
export namespace InitiativeShareTarget {
    export enum kind {
        SHARE = 'share',
    }
}

