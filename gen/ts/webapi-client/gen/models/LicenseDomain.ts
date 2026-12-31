/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
/**
 * The licenses of a deployment, as far as one user goes.
 *
 * Every user has one, like the score log, whether they hold a license or not.
 * The licenses installed for a user sit under their own. On an instance, the
 * one it holds sits under the license domain of the admin who uploaded it.
 *
 */
export type LicenseDomain = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    user_ref_id: string;
};

