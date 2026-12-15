// Starts Sentry on the Node side of the WebUI and the published pages.
//
// Loaded by `node --import` before the server, as Sentry's instrumentation
// needs (see `docker-entrypoint.sh`). It reads the environment itself, as the
// bundled code that parses it has not been loaded yet. Node runs it as it is,
// with the types erased, so it and what it imports keep to TypeScript that allows
// that, and import each other by file name.
//
// `TELEMETRY=sentry` needs a `SENTRY_DSN` and refuses to start without one, as
// the Python services do: left alone the SDK would start and send nothing.

import { resolve } from "node:path";

import {
  isHealthCheck,
  isPackageManagerProcess,
  parseTracesSampleRate,
  readRelease,
  rewriteBuildFrame,
  serverBundleDist,
  startLiveness,
  tracePropagationTargets,
} from "./sentry-server.ts";
import { buildSentryOptions, scrubLog } from "./sentry-shared.ts";

// `NODE_OPTIONS` reaches the `npx` that starts the server as well as the server;
// only the server reports (see `isPackageManagerProcess`).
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

  // The server runs from the app's directory, as `docker-entrypoint.sh` starts
  // it, and its maps are found by its release and its bundle's dist, under the
  // names `app:///...` (see `serverBundleDist`).
  const buildDir = resolve("build");
  const release =
    readRelease(process.env, resolve("..", "Config.global")) ?? "unknown";
  const dist = serverBundleDist(resolve(buildDir, "server", "index.js"));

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
      release,
      universe: process.env.UNIVERSE ?? "unknown",
      instance: process.env.INSTANCE ?? "unknown",
      service,
      tracesSampleRate: parseTracesSampleRate(
        process.env.SENTRY_TRACES_SAMPLE_RATE,
      ),
    }),
    dist,
    // Only the WebAPI, which this server calls, is told the trace it is in.
    tracePropagationTargets: tracePropagationTargets(process.env),
    // The server's warnings and errors go to Sentry Logs as well as to the
    // platform's log stream, which stays whole. Nothing quieter: what the
    // server prints at info can be anything, and there is little of it.
    beforeSendLog: scrubLog,
    integrations: [
      Sentry.consoleLoggingIntegration({ levels: ["warn", "error"] }),
      Sentry.rewriteFramesIntegration({
        iteratee: (frame) => rewriteBuildFrame(frame, buildDir),
      }),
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
    release,
  });
}
