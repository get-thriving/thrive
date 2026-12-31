/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LicenseeName } from './LicenseeName';
import type { SystemUrl } from './SystemUrl';
/**
 * Start self-hosted checkout args.
 */
export type StartSelfHostedCheckoutArgs = {
    licensee_name: LicenseeName;
    success_url: SystemUrl;
    cancel_url: SystemUrl;
};

