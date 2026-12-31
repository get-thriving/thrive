/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { SentMessageAttachment } from './SentMessageAttachment';
/**
 * What the no-op email sender was asked to send, for the tests to read back.
 */
export type SentMessage = {
    email_address: EmailAddress;
    subject: string;
    html_body: string;
    attachments: Array<SentMessageAttachment>;
};

