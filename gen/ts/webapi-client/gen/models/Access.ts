/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccessState } from './AccessState';
import type { EntityId } from './EntityId';
import type { LicenseeName } from './LicenseeName';
import type { LicenseSeats } from './LicenseSeats';
import type { Timestamp } from './Timestamp';
/**
 * Where a user or an instance stands with its license.
 *
 * A license grants everything, and the one everybody starts with lasts 30 days:
 * there are no plans and no limits.
 *
 */
export type Access = {
    state: AccessState;
    ends_at?: (Timestamp | null);
    seats?: (LicenseSeats | null);
    licensee_name?: (LicenseeName | null);
    license_ref_id?: (EntityId | null);
};

