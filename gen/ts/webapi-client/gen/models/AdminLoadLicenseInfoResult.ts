/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { Access } from './Access';
import type { LicenseSummary } from './LicenseSummary';
/**
 * Admin load license info result.
 */
export type AdminLoadLicenseInfoResult = {
    access: Access;
    current?: (LicenseSummary | null);
    licenses: Array<LicenseSummary>;
    seats_used: number;
};

