// Error reporting for the desktop app's main process (ADR 0025).
//
// The rules are in @jupiter/shell/telemetry. What is here is what only the
// main process can do: start the Sentry SDK, which also catches native
// crashes of every process of the app, and take reports from the shell's pages.
//
// There is deliberately no Sentry code in the renderer: it would put a bridge
// in the window that also shows the picked server's WebUI, and a server that is
// not ours could use it to send events to our project. The WebUI reports its
// own errors, with its own SDK.

import {
  buildSentryOptions,
  captureReport,
  reportingEnabled,
  scrubEvent,
} from "@jupiter/shell/telemetry";
import * as Sentry from "@sentry/electron/main";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

// Written into dist by the build, which knows the DSN (see @jupiter/shell/vite).
const TELEMETRY_CONFIG_PATH = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
  "dist",
  "telemetry.json",
);

function loadTelemetryConfig() {
  try {
    return JSON.parse(fs.readFileSync(TELEMETRY_CONFIG_PATH, "utf8"));
  } catch (error) {
    console.error("No telemetry config, so nothing is reported: ", error);
    return { dsn: "" };
  }
}

/**
 * Starts reporting if this build has a DSN and the app points at the official
 * server. Call it before the app is ready, as the SDK needs.
 *
 * @param {object} options
 * @param {() => string} options.getServerUrl The server the app points at now.
 * @param {string} options.hostedGlobalUrl The official server.
 * @param {string} options.distribution Where the app came from, e.g. "mac-store".
 * @returns {{ report: (payload: unknown) => boolean }} `report` takes what a
 *   shell page asks to have reported.
 */
export function startTelemetry({
  getServerUrl,
  hostedGlobalUrl,
  distribution,
}) {
  const config = loadTelemetryConfig();
  const enabled = () =>
    reportingEnabled({
      dsn: config.dsn,
      serverUrl: getServerUrl(),
      hostedGlobalUrl,
    });

  // Decided at start: the SDK can't be stopped, and an app started on a
  // self-hosted server never loads it. One that starts on the official server
  // and is then pointed at another stops sending events, as `enabled` is
  // checked again for each.
  if (!enabled()) {
    return { report: () => false };
  }

  const options = buildSentryOptions({
    dsn: config.dsn,
    environment: config.environment ?? "unknown",
    release: config.release ?? "unknown",
    service: "desktop",
    distribution,
  });
  Sentry.init({
    ...options,
    beforeSend: (event) => (enabled() ? scrubEvent(event) : null),
    // No renderer IPC (0 is neither mode): by default the SDK injects a preload
    // into every window, which would let the picked server's WebUI send events.
    ipcMode: 0,
    // Not the values of local variables in the frames of an error.
    integrations: (defaults) =>
      defaults.filter(
        (integration) => integration.name !== "LocalVariablesAsync",
      ),
  });

  return {
    report: (payload) => enabled() && captureReport(Sentry, payload),
  };
}
