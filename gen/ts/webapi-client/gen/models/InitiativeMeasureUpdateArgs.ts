/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { InitiativeBigPlanTarget } from './InitiativeBigPlanTarget';
import type { InitiativeMeasureRole } from './InitiativeMeasureRole';
import type { InitiativeMetricTarget } from './InitiativeMetricTarget';
import type { InitiativeShareTarget } from './InitiativeShareTarget';
import type { InitiativeSmartListTarget } from './InitiativeSmartListTarget';
import type { InitiativeTimesTarget } from './InitiativeTimesTarget';
/**
 * Initiative measure update args.
 */
export type InitiativeMeasureUpdateArgs = {
    ref_id: EntityId;
    role: {
        should_change: boolean;
        value?: InitiativeMeasureRole;
    };
    target: {
        should_change: boolean;
        value?: (InitiativeMetricTarget | InitiativeSmartListTarget | InitiativeShareTarget | InitiativeTimesTarget | InitiativeBigPlanTarget);
    };
};

