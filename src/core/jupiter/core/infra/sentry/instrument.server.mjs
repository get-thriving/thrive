// @ts-check
// Starts Sentry on the Node side of the WebUI and the published pages.
//
// Loaded by `node --import` before the server, as Sentry's instrumentation
// needs (see `docker-entrypoint.sh`). It reads the environment itself, as the
// bundled code that parses it has not been loaded yet.
//
// `TELEMETRY=sentry` needs a `SENTRY_DSN` and refuses to start without one, as
// the Python services do: left alone the SDK would start and send nothing.

import { isPackageManagerProcess } from "./process-kind.mjs";
import { buildSentryOptions } from "./sentry-options.mjs";
import { scrubLog } from "./sentry-scrub.mjs";
import {
  isHealthCheck,
  parseTracesSampleRate,
  tracePropagationTargets,
} from "./sentry-tracing.mjs";
import { startLiveness } from "./sentry-liveness.mjs";

// `NODE_OPTIONS` reaches the `npx` that starts the server as well as the server;
// only the server reports (see `process-kind.mjs`).
if (
  (process.env.TELEMETRY ?? "local") === "sentry" &&
  !isPackageManagerProcess(process.argv[1])
) {
  const service = process.env.SENTRY_SERVICE ?? "unknown";
  const dsn = (process.env.SENTRY_DSN ?? "").trim();
  if (dsn === "") {
    throw new Error(
      `${service}: TELEMETRY=sentry needs a SENTRY_DSN; set one or use TELEMETRY=local`,
    );
  }

  // `react-router-serve` makes `NODE_ENV` production when nothing set it, but
  // only once it runs, which is after this file. Sentry loads React, which
  // reads `NODE_ENV` once, so left alone React would be the development build
  // here and the production one in the server, and every render that reaches
  // the error page would fail with "dispatcher.getOwner is not a function".
  // Sentry is imported here, after this, rather than at the top for that reason.
  process.env.NODE_ENV ??= "production";
  const Sentry = await import("@sentry/react-router");

  Sentry.init({
    ...buildSentryOptions({
      dsn,
      environment: process.env.ENV ?? "unknown",
      release: process.env.VERSION ?? "unknown",
      universe: process.env.UNIVERSE ?? "unknown",
      instance: process.env.INSTANCE ?? "unknown",
      service,
      tracesSampleRate: parseTracesSampleRate(
        process.env.SENTRY_TRACES_SAMPLE_RATE,
      ),
    }),
    // Only the WebAPI, which this server calls, is told the trace it is in.
    tracePropagationTargets: tracePropagationTargets(process.env),
    maxIncomingRequestBodySize: "none",
    // The server's warnings and errors go to Sentry Logs as well as to the
    // platform's log stream, which stays whole. Nothing quieter: what the
    // server prints at info can be anything, and there is little of it.
    enableLogs: true,
    beforeSendLog: scrubLog,
    integrations: [
      Sentry.consoleLoggingIntegration({ levels: ["warn", "error"] }),
      // The platform and the uptime monitors ask if the server is up all day;
      // none of that is worth a trace.
      Sentry.httpServerSpansIntegration({
        ignoreIncomingRequests: isHealthCheck,
      }),
    ],
    // Jobs and servers both end through SIGTERM on a deploy.
    shutdownTimeout: 5000,
  });

  // The servers keep running, so they prove they are alive: a canary now, and
  // check-ins to a monitor that Sentry reports when they stop.
  startLiveness(Sentry, {
    service,
    release: process.env.VERSION ?? "unknown",
  });
}
