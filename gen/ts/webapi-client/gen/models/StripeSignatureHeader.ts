/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * The `Stripe-Signature` header of a delivery: when it was signed, and the signature.
 *
 * A delivery without one is refused, so a missing header is not a value of
 * this type but a missing argument.
 *
 */
export type StripeSignatureHeader = string;
