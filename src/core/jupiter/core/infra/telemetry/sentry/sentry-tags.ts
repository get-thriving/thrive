import * as Sentry from "@sentry/react-router";

import type { FrontDoorInfo } from "#/core/frontdoor";

/**
 * Who an event is about, as Sentry counts it (ADR 0026): the opaque ids of the
 * user and of the workspace, which say how many people a failure reached and
 * whether it is one workspace or all of them. Never an email, a name or an
 * address, and nothing at all where nobody is logged in.
 */
export interface SentryIdentity {
  userId: string;
  workspaceId: string;
}

/** The workspace is a tag, as Sentry has no notion of one. */
const WORKSPACE_TAG = "workspace_id";

/** Names the events and log lines of the request being handled. Call from a loader. */
export function tagRequestWithIdentity(identity: SentryIdentity): void {
  const scope = Sentry.getIsolationScope();
  scope.setUser({ id: identity.userId });
  scope.setTag(WORKSPACE_TAG, identity.workspaceId);
  // Log lines carry attributes, not tags, and the user only where the SDK is
  // told it may attach one, which it is not.
  scope.setAttributes({
    "user.id": identity.userId,
    [WORKSPACE_TAG]: identity.workspaceId,
  });
}

/** Names the events of this browser session. Call from an effect. */
export function tagBrowserWithIdentity(identity: SentryIdentity): void {
  Sentry.setUser({ id: identity.userId });
  Sentry.setTag(WORKSPACE_TAG, identity.workspaceId);
}

/** Takes the names off again, for when the user logs out without a reload. */
export function clearBrowserIdentity(): void {
  Sentry.setUser(null);
  Sentry.setTag(WORKSPACE_TAG, undefined);
}

/**
 * The tags that say which app an event came from, so a failure that happens
 * only in the desktop app, or only in one version of the mobile one, is seen as
 * that. The WebUI does most of what those apps do, so its events carry them,
 * not only the shells' own.
 */
export function appShellTags(frontDoor: FrontDoorInfo): Record<string, string> {
  return {
    app_shell: frontDoor.appShell,
    app_platform: frontDoor.appPlatform,
    app_distribution: frontDoor.appDistribution,
    client_version: frontDoor.clientVersion,
  };
}

/** Tags the events of the request being handled. Call from a loader. */
export function tagRequestWithAppShell(frontDoor: FrontDoorInfo): void {
  Sentry.getIsolationScope().setTags(appShellTags(frontDoor));
}

/** Tags the events of this browser session. Call from an effect. */
export function tagBrowserWithAppShell(frontDoor: FrontDoorInfo): void {
  Sentry.setTags(appShellTags(frontDoor));
}
