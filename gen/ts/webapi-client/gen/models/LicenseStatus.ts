/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * What was decided about an installed license.
 *
 * Only decisions are stored. Whether an active license is current, in grace or
 * expired is worked out from its dates when it is read.
 *
 */
export enum LicenseStatus {
    ACTIVE = 'active',
    SUPERSEDED = 'superseded',
    REVOKED = 'revoked',
}
