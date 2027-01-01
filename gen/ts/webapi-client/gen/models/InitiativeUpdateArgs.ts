/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { InitiativeDate } from './InitiativeDate';
import type { InitiativeName } from './InitiativeName';
import type { InitiativeStatus } from './InitiativeStatus';
/**
 * Initiative update args.
 */
export type InitiativeUpdateArgs = {
    ref_id: EntityId;
    name: {
        should_change: boolean;
        value?: InitiativeName;
    };
    status: {
        should_change: boolean;
        value?: InitiativeStatus;
    };
    aspect_ref_id: {
        should_change: boolean;
        value?: EntityId;
    };
    chapter_ref_id: {
        should_change: boolean;
        value?: (EntityId | null);
    };
    goal_ref_id: {
        should_change: boolean;
        value?: (EntityId | null);
    };
    is_key: {
        should_change: boolean;
        value?: boolean;
    };
    start_date: {
        should_change: boolean;
        value?: InitiativeDate;
    };
    end_date: {
        should_change: boolean;
        value?: InitiativeDate;
    };
};

