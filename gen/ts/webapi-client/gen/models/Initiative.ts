/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { InitiativeDate } from './InitiativeDate';
import type { InitiativeName } from './InitiativeName';
import type { InitiativeStatus } from './InitiativeStatus';
import type { Timestamp } from './Timestamp';
/**
 * A plan bigger than a big plan, and more concrete than a goal of the life plan.
 */
export type Initiative = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    name: InitiativeName;
    initiative_collection_ref_id: string;
    aspect_ref_id: EntityId;
    chapter_ref_id?: (EntityId | null);
    goal_ref_id?: (EntityId | null);
    status: InitiativeStatus;
    is_key: boolean;
    start_date: InitiativeDate;
    end_date: InitiativeDate;
    working_time?: (Timestamp | null);
    completed_time?: (Timestamp | null);
};

