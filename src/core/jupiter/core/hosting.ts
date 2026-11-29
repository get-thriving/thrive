import { Hosting } from "@jupiter/webapi-client";

export function isInGlobalHosting(hosting: Hosting): boolean {
  return hosting === Hosting.HOSTED_GLOBAL;
}

/**
 * Whether anyone can sign up, on their own, and start a workspace. A
 * self-hosted instance is not open like that: it has its first user and then
 * its invites. Hosted is, and so is local, which stands in for both.
 */
export function hasOpenSignUp(hosting: Hosting): boolean {
  return hosting !== Hosting.SELF_HOSTED;
}

/**
 * Whether people join through the first user and invites from an admin.
 * Hosted has no admins and lets anyone sign up, so it has neither. Local has
 * them, as it stands in for self-hosted.
 */
export function hasInvites(hosting: Hosting): boolean {
  return hosting !== Hosting.HOSTED_GLOBAL;
}

export function hostingName(hosting: Hosting): string {
  switch (hosting) {
    case Hosting.LOCAL:
      return "Local";
    case Hosting.HOSTED_GLOBAL:
      return "Hosted globally";
    case Hosting.SELF_HOSTED:
      return "Self-hosted";
  }
}
