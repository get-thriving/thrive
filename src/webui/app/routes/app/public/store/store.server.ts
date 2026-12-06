import { JupiterCommerceBackend } from "@jupiter/webapi-client";
import { StatusCodes } from "http-status-codes";
import { GLOBAL_PROPERTIES } from "@jupiter/core/config-server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";
import { SELF_HOSTED_STORE_PATH } from "~/routes/app/public/store/store-paths";

/**
 * The store only exists where commerce is on. Anywhere else its pages are not
 * there, just as the WebAPI doesn't offer the use cases behind them.
 */
export function requireStore(): void {
  if (GLOBAL_PROPERTIES.commerceBackend !== JupiterCommerceBackend.STRIPE) {
    throw new Response("Not Found", { status: StatusCodes.NOT_FOUND });
  }
}

/**
 * A page of the store, with the whole address. Stripe sends the buyer back to
 * one of ours, so it can't be a path.
 */
export function selfHostedStoreUrl(subPath: string = ""): string {
  return `${SERVICE_PROPERTIES.webUiUrl.replace(/\/+$/, "")}${SELF_HOSTED_STORE_PATH}${subPath}`;
}
