import { GLOBAL_PROPERTIES } from "#/core/config-server";
import { isLocal } from "#/core/env";

function hostnameForUrl(url: string): string | null {
  try {
    return new URL(url).hostname.toLowerCase();
  } catch {
    return null;
  }
}

// Only a web page can be a callback: not javascript:, data: and the like,
// whose hostname is empty.
function isWebUrl(url: string, allowHttp: boolean): boolean {
  try {
    const protocol = new URL(url).protocol;
    return protocol === "https:" || (allowHttp && protocol === "http:");
  } catch {
    return false;
  }
}

function hostnameMatchesInfraRoot(
  hostname: string,
  infraRoot: string | undefined,
): boolean {
  const normalizedRoot = (infraRoot ?? "").toLowerCase();
  if (normalizedRoot === "") {
    return false;
  }
  return hostname === normalizedRoot || hostname.endsWith(`.${normalizedRoot}`);
}

/**
 * Whether the ready route may send a sign in on to this callback: the hosted
 * WebUI, an instance of ours on the infra root, or, locally, this WebUI. The
 * state it comes from is checked to be ours first (ADR 0028); this is the
 * second line.
 */
export function isAllowedOauthCallbackUrl(
  url: string,
  localWebUiUrl: string,
): boolean {
  const hostname = hostnameForUrl(url);
  if (hostname === null || !isWebUrl(url, isLocal(GLOBAL_PROPERTIES.env))) {
    return false;
  }

  const hostedWebUiHostname = hostnameForUrl(
    GLOBAL_PROPERTIES.hostedGlobalWebUiUrl,
  );
  if (hostedWebUiHostname !== null && hostname === hostedWebUiHostname) {
    return true;
  }

  if (
    hostnameMatchesInfraRoot(hostname, GLOBAL_PROPERTIES.globalHostedInfraRoot)
  ) {
    return true;
  }

  if (isLocal(GLOBAL_PROPERTIES.env)) {
    const localWebUiHostname = hostnameForUrl(localWebUiUrl);
    if (localWebUiHostname !== null && hostname === localWebUiHostname) {
      return true;
    }
  }

  return false;
}
