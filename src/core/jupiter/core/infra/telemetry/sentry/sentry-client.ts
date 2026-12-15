import * as Sentry from "@sentry/react-router";

import type { SentryConfig } from "#/core/infra/telemetry/sentry/sentry-shared";
import { SENTRY_CONFIG_ELEMENT_ID } from "#/core/infra/telemetry/sentry/sentry-config-script";
import { buildSentryOptions } from "#/core/infra/telemetry/sentry/sentry-shared";

/** The config the server put in the document, if it put one. */
export function readSentryClientConfig(
  doc: Document,
): SentryConfig | undefined {
  const element = doc.getElementById(SENTRY_CONFIG_ELEMENT_ID);
  if (element === null || element.textContent === null) {
    return undefined;
  }

  try {
    return JSON.parse(element.textContent) as SentryConfig;
  } catch {
    // Reporting is never a reason for the page not to load.
    return undefined;
  }
}

/**
 * Starts Sentry in the browser, when the server said to. Call it before
 * anything else in the entry, so that the errors of the rest are reported.
 */
export function initSentryClient(doc: Document): void {
  const config = readSentryClientConfig(doc);
  if (config === undefined) {
    return;
  }

  Sentry.init({
    ...buildSentryOptions(config),
    // Page loads and navigations are traced, at the rate the server chose, and
    // carried into the server's trace, which is how a slow page is followed from
    // the browser to the WebAPI. Without a rate, nothing is traced.
    integrations:
      config.tracesSampleRate !== undefined && config.tracesSampleRate > 0
        ? [Sentry.reactRouterTracingIntegration()]
        : [],
  });
}
