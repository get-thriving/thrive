/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { InitiativeStatus } from './InitiativeStatus';
/**
 * Initiative find args.
 */
export type InitiativeFindArgs = {
    allow_archived?: (boolean | null);
    include_tags?: (boolean | null);
    include_life_plan?: (boolean | null);
    include_notes?: (boolean | null);
    include_measures?: (boolean | null);
    filter_ref_ids?: (Array<EntityId> | null);
    filter_statuses?: (Array<InitiativeStatus> | null);
    filter_aspect_ref_ids?: (Array<EntityId> | null);
    filter_chapter_ref_ids?: (Array<EntityId> | null);
    filter_goal_ref_ids?: (Array<EntityId> | null);
    filter_tag_ref_ids?: (Array<EntityId> | null);
};

