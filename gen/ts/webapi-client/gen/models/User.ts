/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
import type { Timezone } from './Timezone';
import type { UserAuthMethod } from './UserAuthMethod';
import type { UserCategory } from './UserCategory';
import type { UserName } from './UserName';
import type { UserRole } from './UserRole';
/**
 * A user of jupiter.
 */
export type User = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    category: UserCategory;
    role: UserRole;
    email_address: EmailAddress;
    name: UserName;
    avatar_image_ref_id?: (EntityId | null);
    timezone: Timezone;
    feature_flags: Record<string, boolean>;
    auth_sign_up_method: UserAuthMethod;
    verified: boolean;
};

