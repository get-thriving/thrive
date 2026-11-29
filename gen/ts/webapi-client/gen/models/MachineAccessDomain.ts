/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
/**
 * The ways a user lets a machine, rather than a person, act for them.
 *
 * Every user has one, like the score log. What they set up sits under it:
 * API keys for scripts talking to the API, MCP keys for the MCP service, and
 * the OAuth grants of the apps connected to it.
 * It is not the access control domain, which is the one root all sharing
 * hangs off.
 *
 */
export type MachineAccessDomain = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    user_ref_id: string;
};

