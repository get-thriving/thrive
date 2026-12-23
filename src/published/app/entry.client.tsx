import { HydratedRouter } from "react-router/dom";
import { initSentryClient } from "@jupiter/core/infra/telemetry/sentry/sentry-client";
import { onClientRouteError } from "@jupiter/core/infra/telemetry/sentry/sentry-route-errors";
import { PUBLISHED_ROUTE_PREFIX } from "@jupiter/core/common/sub/publish/published-share-url";
import { encodeRenderFixReturnTo } from "@jupiter/core/infra/render-fix-return-to";
import { StrictMode, startTransition } from "react";
import { hydrateRoot } from "react-dom/client";

// First, so that whatever goes wrong in the rest of this file is reported too.
initSentryClient(document);

function hydrate() {
  startTransition(() => {
    hydrateRoot(
      document,
      <StrictMode>
        <HydratedRouter onError={onClientRouteError} />
      </StrictMode>,
    );
  });
}

document
  .querySelectorAll(
    [
      "html > *:not(body, head)",
      'script[src*="extension://"]',
      'link[href*="extension://"]',
    ].join(", "),
  )
  .forEach((s) => {
    s.parentNode?.removeChild(s);
  });

window.onerror = (event: Event | string) => {
  if (
    typeof event === "string" &&
    (event.indexOf("Hydration failed") !== -1 ||
      event.indexOf("Minified React error") !== -1)
  ) {
    // The page that mends a page is a page too, and sending it to itself
    // would only nest its way back one level deeper on every load.
    if (
      window.location.pathname.startsWith(
        `${PUBLISHED_ROUTE_PREFIX}/render-fix`,
      )
    ) {
      return true;
    }

    // `search` carries its own "?" already.
    const destUrl = encodeRenderFixReturnTo(
      `${window.location.pathname}${window.location.search}`,
    );
    // A raw browser navigation, so unlike a router link this has to carry the
    // basename itself.
    window.location.replace(
      `${PUBLISHED_ROUTE_PREFIX}/render-fix?returnTo=${destUrl}`,
    );
    return true;
  }

  return false;
};

if (window.requestIdleCallback) {
  window.requestIdleCallback(hydrate);
} else {
  window.setTimeout(hydrate, 1);
}
