/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { BigPlan } from './BigPlan';
import type { Chore } from './Chore';
import type { Habit } from './Habit';
import type { InitiativeMeasure } from './InitiativeMeasure';
import type { InitiativeMeasureProgress } from './InitiativeMeasureProgress';
import type { Metric } from './Metric';
import type { SmartList } from './SmartList';
/**
 * An outcome or an effort with what it is of and how it is going.
 *
 * One of the subjects is there, with the progress, unless the user can no longer
 * see it. Then there is only the measure.
 *
 */
export type InitiativeMeasureEntry = {
    measure: InitiativeMeasure;
    metric?: (Metric | null);
    smart_list?: (SmartList | null);
    big_plan?: (BigPlan | null);
    habit?: (Habit | null);
    chore?: (Chore | null);
    progress?: (InitiativeMeasureProgress | null);
};

