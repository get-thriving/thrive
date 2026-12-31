/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * The role of a user on a deployment.
 *
 * Different from the category, which marks app store review accounts. The
 * role says what a user may do, and is checked through the annotation on a use
 * case. On hosted deployments it grants nothing.
 *
 */
export enum UserRole {
    STANDARD = 'standard',
    ADMIN = 'admin',
}
