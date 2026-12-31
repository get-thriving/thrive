/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { InviteNote } from './InviteNote';
/**
 * Admin create invite args.
 */
export type AdminCreateInviteArgs = {
    email_address: EmailAddress;
    note?: (InviteNote | null);
};

