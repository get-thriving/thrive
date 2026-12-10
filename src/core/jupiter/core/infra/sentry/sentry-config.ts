import { JupiterTelemetry } from "@jupiter/webapi-client";

import type { GlobalPropertiesServer } from "#/core/config-server";
import type { SentryConfig } from "#/core/infra/sentry/sentry-options.mjs";

export type { SentryConfig };

/** The program a browser reports as. */
export type SentryService = "webui" | "published";

/**
 * What the browser needs to report to Sentry, or `undefined` where it must not:
 * unless the deployment chose Sentry and set a DSN, nothing leaves the page.
 */
export function buildSentryClientConfig(
  globalProperties: GlobalPropertiesServer,
  service: SentryService,
): SentryConfig | undefined {
  if (
    globalProperties.telemetry !== JupiterTelemetry.SENTRY ||
    globalProperties.sentryDsn === ""
  ) {
    return undefined;
  }

  return {
    dsn: globalProperties.sentryDsn,
    environment: globalProperties.env,
    release: globalProperties.version,
    universe: String(globalProperties.universe),
    instance: globalProperties.instance,
    service,
    tracesSampleRate: globalProperties.sentryTracesSampleRate,
  };
}
