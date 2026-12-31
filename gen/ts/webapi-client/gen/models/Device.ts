/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { AppDistribution } from './AppDistribution';
import type { AppPlatform } from './AppPlatform';
import type { AppShell } from './AppShell';
import type { AppVersion } from './AppVersion';
import type { DeviceId } from './DeviceId';
import type { DeviceName } from './DeviceName';
import type { EntityId } from './EntityId';
import type { Timestamp } from './Timestamp';
/**
 * A device a user uses Thrive on: one browser, or one install of an app.
 *
 * The same browser is a device for each user who logs in from it (ADR 0031).
 *
 */
export type Device = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    name: DeviceName;
    user_ref_id: string;
    has_chosen_name: boolean;
    device_id: DeviceId;
    app_shell: AppShell;
    app_platform: AppPlatform;
    app_distribution: AppDistribution;
    app_version: AppVersion;
    last_seen_on: ADate;
};

