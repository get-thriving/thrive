import { Hosting, Universe } from "@jupiter/webapi-client";

const THRIVE_UNIVERSE = "thrive";
const DEV_UNIVERSE = "dev";

export function isThriveUniverse(universe: Universe): boolean {
  return universe === THRIVE_UNIVERSE;
}

export function isDevUniverse(universe: Universe): boolean {
  return universe === DEV_UNIVERSE;
}

/** The hosting a universe has by itself. See `effectiveHosting`. */
export function getHosting(universe: Universe): Hosting {
  if (isThriveUniverse(universe)) {
    return Hosting.HOSTED_GLOBAL;
  }
  if (isDevUniverse(universe)) {
    return Hosting.LOCAL;
  }
  return Hosting.SELF_HOSTED;
}

/**
 * How the instance is hosted. The universe says it, unless `HOSTING` does,
 * which is how a development instance is made to behave as hosted or
 * self-hosted. Left empty, it is what the universe says.
 */
export function effectiveHosting(
  universe: Universe,
  configured: string | undefined,
): Hosting {
  if (configured === undefined || configured === "") {
    return getHosting(universe);
  }
  if (!(Object.values(Hosting) as string[]).includes(configured)) {
    throw new Error(
      `Invalid HOSTING '${configured}', expected one of: ${Object.values(Hosting).join(", ")}`,
    );
  }
  return configured as Hosting;
}
