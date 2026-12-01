/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * A price of the catalog, by the lookup key it has in Stripe.
 *
 * The prices are managed in Terraform (infra/terraform.tf), and always
 * referred to by lookup key, never by Stripe's id for them.
 *
 */
export enum PriceLookupKey {
    HOSTED_MONTHLY = 'hosted_monthly',
    HOSTED_YEARLY = 'hosted_yearly',
    SELFHOSTED_YEARLY = 'selfhosted_yearly',
}
