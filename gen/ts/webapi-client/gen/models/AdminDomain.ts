/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
/**
 * The administration of the instance, as far as one user goes.
 *
 * Every user has one, like the score log, whether they are an admin or not:
 * what a user can do with it is a matter of their role, not of it existing.
 * The invites an admin sends sit under their own.
 *
 */
export type AdminDomain = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    user_ref_id: string;
};

