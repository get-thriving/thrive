// @ts-check
// How a server proves it is alive to Sentry (ADR 0025), the Node side of what
// `SentryTelemetry(long_running=True)` does for the Python services.

/** How often the server checks in. Sentry reports it silent after about two. */
export const HEARTBEAT_INTERVAL_MS = 5 * 60 * 1000;
const HEARTBEAT_MARGIN_MINUTES = 5;

/** The Sentry monitor a server checks in to; the same name as the Python services'. */
export function heartbeatMonitorSlug(/** @type {string} */ service) {
  return `heartbeat-${service}`;
}

/**
 * Sends a canary event, which must show up in the service's own project, and
 * starts checking in to its monitor.
 *
 * @param {{
 *   captureMessage: (message: string, context: object) => unknown,
 *   captureCheckIn: (checkIn: object, config: object) => unknown,
 * }} sentry The SDK, or a stand-in for it.
 * @param {{ service: string, release: string, intervalMs?: number }} options
 * @returns {() => void} Stops the check-ins.
 */
export function startLiveness(sentry, options) {
  const { service, release, intervalMs = HEARTBEAT_INTERVAL_MS } = options;

  // One issue per service however often it starts (the fingerprint is fixed),
  // at info level so that no alert rule treats it as a failure. The release is
  // in its message so that a deploy is checked by finding one for its release.
  sentry.captureMessage(`canary: ${service} ${release} started`, {
    level: "info",
    fingerprint: ["canary", service],
    tags: { canary: "true" },
  });

  const checkIn = () => {
    try {
      sentry.captureCheckIn(
        { monitorSlug: heartbeatMonitorSlug(service), status: "ok" },
        {
          schedule: {
            type: "interval",
            value: Math.max(1, Math.round(intervalMs / 60_000)),
            unit: "minute",
          },
          checkinMargin: HEARTBEAT_MARGIN_MINUTES,
          maxRuntime: 1,
          timezone: "UTC",
        },
      );
    } catch (error) {
      // A failed check-in must not take the server down; if they stop, Sentry
      // reports exactly that.
      console.error("Could not check in to Sentry", error);
    }
  };

  checkIn();
  const timer = setInterval(checkIn, intervalMs);
  // The timer must not keep the process alive when the server is stopping.
  timer.unref();
  return () => clearInterval(timer);
}
