/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
/**
 * A value to have, and the day to have it by.
 *
 * Without a day it is the end of the initiative, and moves with it.
 *
 */
export type InitiativeCheckpoint = {
    value: number;
    date?: (ADate | null);
};

