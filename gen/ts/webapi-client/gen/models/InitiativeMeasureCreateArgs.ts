/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { EntityLink } from './EntityLink';
import type { InitiativeBigPlanTarget } from './InitiativeBigPlanTarget';
import type { InitiativeMeasureRole } from './InitiativeMeasureRole';
import type { InitiativeMetricTarget } from './InitiativeMetricTarget';
import type { InitiativeShareTarget } from './InitiativeShareTarget';
import type { InitiativeSmartListTarget } from './InitiativeSmartListTarget';
import type { InitiativeTimesTarget } from './InitiativeTimesTarget';
/**
 * Initiative measure create args.
 *
 * Without a role it gets the one its kind has a bias for.
 *
 */
export type InitiativeMeasureCreateArgs = {
    initiative_ref_id: EntityId;
    role?: (InitiativeMeasureRole | null);
    subject: EntityLink;
    target: (InitiativeMetricTarget | InitiativeSmartListTarget | InitiativeShareTarget | InitiativeTimesTarget | InitiativeBigPlanTarget);
};

