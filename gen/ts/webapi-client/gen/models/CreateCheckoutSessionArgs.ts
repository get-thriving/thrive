/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { PriceLookupKey } from './PriceLookupKey';
import type { SystemUrl } from './SystemUrl';
/**
 * Create checkout session args.
 */
export type CreateCheckoutSessionArgs = {
    price_lookup_key: PriceLookupKey;
    success_url: SystemUrl;
    cancel_url: SystemUrl;
    portal_return_url: SystemUrl;
};

