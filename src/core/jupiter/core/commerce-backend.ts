import { Hosting, JupiterCommerceBackend } from "@jupiter/webapi-client";

/**
 * The commerce backend an instance is set to, if that is allowed. `COMMERCE`
 * is empty for `noop`. A self-hosted instance can never sell, so it can't be
 * set to `stripe`, which stops it at startup (ADR 0024), as in Python.
 */
export function checkedCommerceBackend(
  configured: string | undefined,
  hosting: Hosting,
): JupiterCommerceBackend {
  if (configured === undefined || configured === "") {
    return JupiterCommerceBackend.NOOP;
  }
  const allowed = Object.values(JupiterCommerceBackend) as string[];
  if (!allowed.includes(configured)) {
    throw new Error(
      `Invalid COMMERCE '${configured}', expected one of: ${allowed.join(", ")}`,
    );
  }
  if (
    configured === JupiterCommerceBackend.STRIPE &&
    hosting === Hosting.SELF_HOSTED
  ) {
    throw new Error(
      "COMMERCE=stripe is not allowed on a self-hosted instance, which can never sell (ADR 0024)",
    );
  }
  return configured as JupiterCommerceBackend;
}
