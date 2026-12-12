/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { EmailAddress } from './EmailAddress';
import type { LicenseDurationDays } from './LicenseDurationDays';
import type { LicenseeName } from './LicenseeName';
import type { LicenseGraceDays } from './LicenseGraceDays';
import type { LicenseSeats } from './LicenseSeats';
/**
 * Issue manual license args.
 */
export type IssueManualLicenseArgs = {
    seats: LicenseSeats;
    duration_days: LicenseDurationDays;
    grace_days: LicenseGraceDays;
    licensee_name?: (LicenseeName | null);
    licensee_email?: (EmailAddress | null);
};

