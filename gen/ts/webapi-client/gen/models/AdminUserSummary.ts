/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
import type { UserAuthMethod } from './UserAuthMethod';
import type { UserName } from './UserName';
import type { UserRole } from './UserRole';
/**
 * What an admin sees about a user in a list.
 *
 * Made for the admin, so that a field added to the user is never shown to an
 * admin by accident.
 *
 */
export type AdminUserSummary = {
    ref_id: EntityId;
    name: UserName;
    email_address: EmailAddress;
    role: UserRole;
    auth_sign_up_method: UserAuthMethod;
    created_time: Timestamp;
};

