/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
/**
 * When to have a big plan done by.
 *
 * Without a day it is the end of the initiative, and moves with it. It has no
 * checkpoints, as a big plan has milestones of its own.
 *
 */
export type InitiativeBigPlanTarget = {
    kind: InitiativeBigPlanTarget.kind;
    date?: (ADate | null);
};
export namespace InitiativeBigPlanTarget {
    export enum kind {
        BIG_PLAN = 'big-plan',
    }
}

