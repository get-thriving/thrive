/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { InitiativeName } from './InitiativeName';
/**
 * Summary information about an initiative.
 */
export type InitiativeSummary = {
    ref_id: EntityId;
    name: InitiativeName;
    aspect_ref_id: EntityId;
    chapter_ref_id?: (EntityId | null);
    goal_ref_id?: (EntityId | null);
    is_key: boolean;
};

