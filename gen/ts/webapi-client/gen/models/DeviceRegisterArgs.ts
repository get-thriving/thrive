/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AppDistribution } from './AppDistribution';
import type { AppPlatform } from './AppPlatform';
import type { AppShell } from './AppShell';
import type { AppVersion } from './AppVersion';
import type { DeviceId } from './DeviceId';
import type { DeviceName } from './DeviceName';
/**
 * DeviceRegister args.
 */
export type DeviceRegisterArgs = {
    device_id: DeviceId;
    previous_device_id?: (DeviceId | null);
    default_name: DeviceName;
    app_shell: AppShell;
    app_platform: AppPlatform;
    app_distribution: AppDistribution;
    app_version: AppVersion;
};

