/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { EntityId } from './EntityId';
import type { EntityName } from './EntityName';
import type { InviteExternalId } from './InviteExternalId';
import type { InviteNote } from './InviteNote';
import type { Timestamp } from './Timestamp';
/**
 * An invite to sign up on an instance, for one email address.
 *
 * It sits under the admin domain of the admin who sent it, which is who it
 * was sent by. It is not in any workspace: it belongs to the instance, and
 * any of its admins deals with it. Revoking one archives it.
 *
 */
export type Invite = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    name: EntityName;
    admin_domain_ref_id: string;
    external_id: InviteExternalId;
    email_address: EmailAddress;
    note?: (InviteNote | null);
    expires_time: Timestamp;
    used_by_user_ref_id?: (EntityId | null);
};

