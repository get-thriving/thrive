// @ts-check
// The options the server and the browser both start Sentry with (ADR 0025).

import { scrubBreadcrumb, scrubEvent } from "./sentry-scrub.mjs";

/**
 * @typedef {object} SentryConfig
 * @property {string} dsn Where the events go: the DSN of this program's project.
 * @property {string} environment `production`, `staging` or `local`.
 * @property {string} release The version of the app.
 * @property {string} instance The instance of the app.
 * @property {string} service The program: `webui` or `published`.
 */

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
    beforeSend: scrubEvent,
    beforeBreadcrumb: scrubBreadcrumb,
    initialScope: {
      tags: { service: config.service, instance: config.instance },
    },
  };
}
