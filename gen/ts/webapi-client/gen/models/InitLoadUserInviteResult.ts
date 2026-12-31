/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { InviteNote } from './InviteNote';
import type { InviteStatus } from './InviteStatus';
import type { UserName } from './UserName';
/**
 * Init load user invite use case result.
 */
export type InitLoadUserInviteResult = {
    status: InviteStatus;
    email_address: EmailAddress;
    invited_by_name: UserName;
    invited_by_email_address: EmailAddress;
    note?: (InviteNote | null);
};

