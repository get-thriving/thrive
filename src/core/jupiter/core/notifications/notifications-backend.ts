import { Hosting, JupiterNotificationsBackend } from "@jupiter/webapi-client";

/**
 * How an instance sends notifications, if that is allowed. `NOTIFICATIONS` is
 * empty for `noop`. A self-hosted instance sends none, so it can't be set to
 * `push`, which stops it at startup (ADR 0032), as in Python.
 */
export function checkedNotificationsBackend(
  configured: string | undefined,
  hosting: Hosting,
): JupiterNotificationsBackend {
  if (configured === undefined || configured === "") {
    return JupiterNotificationsBackend.NOOP;
  }
  const allowed = Object.values(JupiterNotificationsBackend) as string[];
  if (!allowed.includes(configured)) {
    throw new Error(
      `Invalid NOTIFICATIONS '${configured}', expected one of: ${allowed.join(", ")}`,
    );
  }
  if (
    configured === JupiterNotificationsBackend.PUSH &&
    hosting === Hosting.SELF_HOSTED
  ) {
    throw new Error(
      "NOTIFICATIONS=push is not allowed on a self-hosted instance, which sends none (ADR 0032)",
    );
  }
  return configured as JupiterNotificationsBackend;
}
