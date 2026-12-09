import * as Sentry from "@sentry/react-router";

import type { FrontDoorInfo } from "#/core/frontdoor";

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
