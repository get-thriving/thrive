/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
/**
 * A run of days in a row on which something was done.
 *
 * Paused days inside of it neither end it nor add to it, so it can span more
 * days than it counts.
 *
 */
export type StreakRun = {
    days: number;
    start_date: ADate;
    end_date: ADate;
};

