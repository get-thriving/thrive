/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { InitiativeDate } from './InitiativeDate';
import type { InitiativeName } from './InitiativeName';
/**
 * Initiative create args.
 */
export type InitiativeCreateArgs = {
    name: InitiativeName;
    is_key: boolean;
    start_date: InitiativeDate;
    end_date: InitiativeDate;
    aspect_ref_id?: (EntityId | null);
    chapter_ref_id?: (EntityId | null);
    goal_ref_id?: (EntityId | null);
};

