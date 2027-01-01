/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { EntityLink } from './EntityLink';
import type { EntityName } from './EntityName';
import type { InitiativeBigPlanTarget } from './InitiativeBigPlanTarget';
import type { InitiativeMeasureRole } from './InitiativeMeasureRole';
import type { InitiativeMetricTarget } from './InitiativeMetricTarget';
import type { InitiativeShareTarget } from './InitiativeShareTarget';
import type { InitiativeSmartListTarget } from './InitiativeSmartListTarget';
import type { InitiativeTimesTarget } from './InitiativeTimesTarget';
import type { Timestamp } from './Timestamp';
/**
 * An outcome or an effort of an initiative, and what is wanted of it.
 *
 * Its subject is a metric, smart list, big plan, habit or chore, which it does
 * not own.
 *
 */
export type InitiativeMeasure = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    name: EntityName;
    initiative_ref_id: string;
    role: InitiativeMeasureRole;
    subject: EntityLink;
    target: (InitiativeMetricTarget | InitiativeSmartListTarget | InitiativeShareTarget | InitiativeTimesTarget | InitiativeBigPlanTarget);
};

