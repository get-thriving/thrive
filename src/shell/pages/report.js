import * as adapter from "#adapter";

/**
 * Hands what went wrong in a shell page to the adapter, which reports it if
 * the app is set up to (see lib/telemetry.js). Reporting must never be the
 * reason a page breaks, so nothing here throws.
 */
function report(payload) {
  try {
    Promise.resolve(adapter.report(payload)).catch(() => {});
  } catch {
    // Nothing to do: the page has its own problem to show.
  }
}

/** Reports the errors a page does not catch. Call once, as the page loads. */
export function installErrorReporting() {
  window.addEventListener("error", (event) => {
    const error = event.error;
    report({
      type: "error",
      name: error?.name,
      message: error?.message ?? event.message,
      stack: error?.stack,
    });
  });
  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    report({
      type: "error",
      name: reason?.name,
      message: reason?.message ?? String(reason),
      stack: reason?.stack,
    });
  });
}

/** Reports why the error page was shown, which the adapter may decide is not worth it. */
export function reportFailure(params) {
  report({
    type: "failure",
    reason: params.get("reason"),
    code: params.get("code"),
    detail: params.get("detail"),
  });
}
