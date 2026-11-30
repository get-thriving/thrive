/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccessState } from './AccessState';
import type { EmailAddress } from './EmailAddress';
import type { EntityId } from './EntityId';
import type { LicenseChannel } from './LicenseChannel';
import type { LicenseeName } from './LicenseeName';
import type { LicenseGraceDays } from './LicenseGraceDays';
import type { LicenseHolderKind } from './LicenseHolderKind';
import type { LicenseJti } from './LicenseJti';
import type { LicenseSeats } from './LicenseSeats';
import type { LicenseSource } from './LicenseSource';
import type { LicenseStatus } from './LicenseStatus';
import type { Timestamp } from './Timestamp';
/**
 * What an admin sees about a license, with where it is in its life.
 *
 * The token is left out: nobody needs to see it, and it is not to be handed
 * around.
 *
 */
export type LicenseSummary = {
    ref_id: EntityId;
    jti: LicenseJti;
    holder_kind: LicenseHolderKind;
    channel: LicenseChannel;
    source: LicenseSource;
    status: LicenseStatus;
    state?: (AccessState | null);
    seats: LicenseSeats;
    starts_at: Timestamp;
    ends_at: Timestamp;
    grace_days: LicenseGraceDays;
    grace_ends_at: Timestamp;
    licensee_name?: (LicenseeName | null);
    licensee_email?: (EmailAddress | null);
    installed_time: Timestamp;
};

