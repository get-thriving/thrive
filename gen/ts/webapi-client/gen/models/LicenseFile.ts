/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LicenseeName } from './LicenseeName';
import type { LicenseTokenText } from './LicenseTokenText';
import type { Timestamp } from './Timestamp';
/**
 * A `.thrive-license` file: the signed token as text, and what to call it.
 *
 * It is what the store hands over on the success page, and what the license
 * emails attach. The name carries the day the license runs to, so that the files
 * of successive renewals don't overwrite one another.
 *
 */
export type LicenseFile = {
    file_name: string;
    text: LicenseTokenText;
    licensee_name?: (LicenseeName | null);
    ends_at: Timestamp;
};

