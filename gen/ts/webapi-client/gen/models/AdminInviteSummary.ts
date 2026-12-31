/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { EntityId } from './EntityId';
import type { InviteExternalId } from './InviteExternalId';
import type { InviteNote } from './InviteNote';
import type { InviteStatus } from './InviteStatus';
import type { Timestamp } from './Timestamp';
/**
 * What an admin sees about an invite, with where it is in its life.
 */
export type AdminInviteSummary = {
    ref_id: EntityId;
    external_id: InviteExternalId;
    email_address: EmailAddress;
    note?: (InviteNote | null);
    status: InviteStatus;
    created_time: Timestamp;
    expires_time: Timestamp;
};

