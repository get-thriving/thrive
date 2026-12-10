// @ts-check
// The options the server and the browser both start Sentry with (ADR 0025).

import { fingerprintEvent } from "./sentry-fingerprint.mjs";
import { scrubBreadcrumb, scrubEvent } from "./sentry-scrub.mjs";
import { scrubSpan } from "./sentry-tracing.mjs";

/**
 * @typedef {object} SentryConfig
 * @property {string} dsn Where the events go: the DSN of this program's project.
 * @property {string} environment `production`, `staging` or `local`.
 * @property {string} release The version of the app.
 * @property {string} universe The universe of the app: `thrive` for the hosted one.
 * @property {string} instance The instance of the app.
 * @property {string} service The program: `webui` or `published`.
 * @property {number} [tracesSampleRate] The share of requests that are traced,
 *   from 0 to 1. Left out, nothing is traced.
 */

/**
 * What an event goes through before it is sent: scrubbed, then grouped.
 *
 * @param {import("@sentry/react-router").ErrorEvent} event
 * @param {import("@sentry/react-router").EventHint} hint
 * @returns {import("@sentry/react-router").ErrorEvent}
 */
function beforeSend(event, hint) {
  return fingerprintEvent(scrubEvent(event), hint);
}

/**
 * @param {SentryConfig} config
 */
export function buildSentryOptions(config) {
  return {
    dsn: config.dsn,
    environment: config.environment,
    release: config.release,
    // Nothing is attached on the SDK's own say-so: no IP address, no user.
    sendDefaultPii: false,
    beforeSend,
    beforeBreadcrumb: scrubBreadcrumb,
    // The spans of a trace go through the same scrubbing as an event: the URLs in
    // them lose their query strings. Spans are what is sent, not transactions, so
    // this is the hook; `beforeSendTransaction` is not called (ADR 0025).
    beforeSendSpan: scrubSpan,
    ...(config.tracesSampleRate === undefined
      ? {}
      : { tracesSampleRate: config.tracesSampleRate }),
    initialScope: {
      tags: {
        service: config.service,
        universe: config.universe,
        instance: config.instance,
      },
    },
  };
}
