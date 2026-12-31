/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AdminUserSummary } from './AdminUserSummary';
import type { Timezone } from './Timezone';
import type { UserAuthMethod } from './UserAuthMethod';
import type { WorkspaceName } from './WorkspaceName';
/**
 * What an admin sees about one user: the summary and a little more.
 */
export type AdminUserDetails = {
    summary: AdminUserSummary;
    timezone: Timezone;
    verified: boolean;
    linked_auth_methods: Array<UserAuthMethod>;
    feature_flags: Record<string, boolean>;
    workspace_name: WorkspaceName;
};

