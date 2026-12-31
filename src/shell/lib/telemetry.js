/**
 * Error reporting for the shells, the desktop and mobile apps (ADR 0026).
 *
 * Nothing here imports a Sentry SDK: the desktop main process and the mobile
 * adapter each bring their own and hand it in, so this stays testable and the
 * rules are written once.
 *
 * The rules:
 * - An app reports only while it points at the official server. A person who
 *   picked a self-hosted server has not agreed to send anything to us.
 * - What is reported: uncaught errors in the shell's own pages, the official
 *   server answering with a 5xx or the app being unable to start loading it,
 *   and native crashes. The WebUI reports its own errors once it has loaded
 *   (it tags them with the shell it runs in).
 * - Nothing that identifies a person or a machine is sent.
 */

/** The longest message and stack a page may hand over to be reported. */
const MAX_MESSAGE_LENGTH = 500;
const MAX_STACK_LENGTH = 8000;

/** The failures the error page is told of that mean the official server is in trouble. */
const REPORTED_FAILURE_REASONS = new Set(["http", "load-failed"]);

const SENSITIVE_HEADERS = new Set([
  "authorization",
  "proxy-authorization",
  "cookie",
  "set-cookie",
  "x-api-key",
  "referer",
]);

/** Whether `serverUrl` is the official server, `hostedGlobalUrl`. */
export function isOfficialServer(serverUrl, hostedGlobalUrl) {
  try {
    return new URL(serverUrl).origin === new URL(hostedGlobalUrl).origin;
  } catch {
    return false;
  }
}

/** Whether an app with this build and this server picked should report. */
export function reportingEnabled({ dsn, serverUrl, hostedGlobalUrl }) {
  return (
    typeof dsn === "string" &&
    dsn.trim() !== "" &&
    isOfficialServer(serverUrl, hostedGlobalUrl)
  );
}

/**
 * The telemetry settings a build bakes into the app.
 *
 * A production build without a DSN is refused: it would ship an app that
 * reports nothing, and nobody would notice until it crashed (ADR 0026). Other
 * builds (development) report nothing, whatever the DSN.
 *
 * @param {object} options
 * @param {string | undefined} options.dsn The DSN of the app's Sentry project.
 * @param {string} options.environment The ENV the build is for.
 * @param {boolean} options.isProduction
 * @param {string} options.variable The name of the variable the DSN is read from.
 */
export function telemetryBuildConfig({
  dsn,
  environment,
  isProduction,
  variable,
}) {
  const trimmed = (dsn ?? "").trim();
  if (!isProduction) {
    return { dsn: "", environment };
  }
  if (trimmed === "") {
    throw new Error(
      `A production build needs a Sentry DSN, or the app reports nothing: set ${variable} in secrets/Config.secrets (ADR 0026).`,
    );
  }
  return { dsn: trimmed, environment };
}

/** A URL without its query and fragment, which can hold tokens and server addresses. */
export function stripQuery(url) {
  if (typeof url !== "string") {
    return url;
  }
  const end = url.search(/[?#]/);
  return end === -1 ? url : url.slice(0, end);
}

/** The `beforeSend` of both shells' SDKs. */
export function scrubEvent(event) {
  // The host name of the person's machine.
  delete event.server_name;
  delete event.user;

  const request = event.request;
  if (request) {
    delete request.data;
    delete request.cookies;
    delete request.query_string;
    if (typeof request.url === "string") {
      request.url = stripQuery(request.url);
    }
    if (request.headers && typeof request.headers === "object") {
      for (const name of Object.keys(request.headers)) {
        if (SENSITIVE_HEADERS.has(name.toLowerCase())) {
          delete request.headers[name];
        }
      }
    }
  }

  if (Array.isArray(event.breadcrumbs)) {
    event.breadcrumbs = event.breadcrumbs
      .map(scrubBreadcrumb)
      .filter((breadcrumb) => breadcrumb !== null);
  }
  return event;
}

/** The `beforeBreadcrumb` of both shells' SDKs. */
export function scrubBreadcrumb(breadcrumb) {
  // Console output is ours to write and could hold anything.
  if (breadcrumb.category === "console") {
    return null;
  }
  const data = breadcrumb.data;
  if (data && typeof data === "object") {
    for (const key of ["url", "from", "to"]) {
      if (typeof data[key] === "string") {
        data[key] = stripQuery(data[key]);
      }
    }
  }
  return breadcrumb;
}

/**
 * The options both shells give their SDK.
 *
 * @param {object} options
 * @param {string} options.dsn
 * @param {string} options.environment
 * @param {string} options.release The version of the app.
 * @param {"desktop" | "mobile"} options.service
 * @param {string} [options.distribution] Where the app came from, e.g. "mac-store".
 */
export function buildSentryOptions({
  dsn,
  environment,
  release,
  service,
  distribution,
}) {
  const tags = { service };
  if (distribution) {
    tags.distribution = distribution;
  }
  return {
    dsn,
    environment,
    release,
    // The SDKs' own default is to collect all of this, and to have Sentry record
    // the address each event and session came from, which `scrubEvent` cannot
    // see. Every one is named, as mobile's SDK takes its default for one left
    // out, and the desktop's no longer knows `sendDefaultPii`.
    dataCollection: {
      userInfo: false,
      cookies: false,
      httpHeaders: { request: false, response: false },
      httpBodies: [],
      urlQueryParams: false,
      graphQL: { document: false, variables: false },
      genAI: { inputs: false, outputs: false },
      mcp: { inputs: false, outputs: false },
      databaseQueryData: false,
      queues: false,
      stackFrameVariables: false,
    },
    beforeSend: scrubEvent,
    beforeBreadcrumb: scrubBreadcrumb,
    initialScope: { tags },
  };
}

/**
 * What a shell page may ask to have reported, cleaned: either
 * `{ type: "error", name, message, stack }` for an error in the page or
 * `{ type: "failure", reason, code, detail }` for the error page's reason for
 * being there. Anything else is refused (null). The desktop main process
 * takes these from a renderer, so it must not trust their shape or size.
 */
export function sanitizeReport(payload) {
  if (payload === null || typeof payload !== "object") {
    return null;
  }
  const text = (value, max) =>
    typeof value === "string" || typeof value === "number"
      ? String(value).slice(0, max)
      : undefined;

  if (payload.type === "error") {
    return {
      type: "error",
      name: text(payload.name, 100) ?? "Error",
      message: text(payload.message, MAX_MESSAGE_LENGTH) ?? "",
      stack: text(payload.stack, MAX_STACK_LENGTH),
    };
  }
  if (payload.type === "failure") {
    return {
      type: "failure",
      reason: text(payload.reason, 50) ?? "",
      code: text(payload.code, 10),
      detail: text(payload.detail, MAX_MESSAGE_LENGTH),
    };
  }
  return null;
}

/**
 * What to report for the error page's reason for being shown, or null if the
 * reason is not the server's fault (the person is offline, say). The
 * fingerprint keeps one outage as one issue.
 */
export function describeShellFailure(failure) {
  if (!REPORTED_FAILURE_REASONS.has(failure.reason)) {
    return null;
  }
  if (failure.reason === "http") {
    return {
      message: `The official server answered with an error (HTTP ${failure.code ?? "unknown"})`,
      fingerprint: ["shell-failure", "http", failure.code ?? "unknown"],
    };
  }
  return {
    message: `The app could not start loading the official server${failure.detail ? `: ${failure.detail}` : ""}`,
    fingerprint: ["shell-failure", "load-failed"],
  };
}

/**
 * Reports what a shell page asked for with a Sentry SDK's `captureException`
 * and `captureMessage`. Returns whether anything was sent.
 */
export function captureReport(sentry, payload) {
  const report = sanitizeReport(payload);
  if (report === null) {
    return false;
  }

  if (report.type === "error") {
    const error = new Error(report.message);
    error.name = report.name;
    if (report.stack !== undefined) {
      error.stack = report.stack;
    }
    sentry.captureException(error);
    return true;
  }

  const failure = describeShellFailure(report);
  if (failure === null) {
    return false;
  }
  sentry.captureMessage(failure.message, {
    level: "error",
    fingerprint: failure.fingerprint,
  });
  return true;
}
