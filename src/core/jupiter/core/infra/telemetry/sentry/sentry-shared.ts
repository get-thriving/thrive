// What the server and the browser both do with what they send to Sentry
// (ADR 0026): scrub it, group it, and the options that say so.
//
// Thrive holds journals, plans and contacts, so an event never carries a request
// body, a cookie, a query string or a credential header, and the breadcrumbs
// leave out what the console printed. The user it names is an opaque id and
// nothing else, never an email, a name or an address.
//
// It goes into the browser's bundle, so nothing here is from `node:`. Node also
// loads it as it is, with nothing built (see `instrument.server.ts`), so it only
// has TypeScript whose types can be erased: no enums, and only types from `#/`.

import type { JupiterTelemetry } from "@jupiter/webapi-client";
import type {
  Breadcrumb,
  ErrorEvent,
  EventHint,
  init,
  Log,
} from "@sentry/react-router";

import type { GlobalPropertiesServer } from "#/core/config-server";

export interface SentryConfig {
  /** Where the events go: the DSN of this program's project. */
  dsn: string;
  /** `production`, `staging` or `local`. */
  environment: string;
  /** The version of the app. */
  release: string;
  /** The universe of the app: `thrive` for the hosted one. */
  universe: string;
  /** The instance of the app. */
  instance: string;
  /** The program: `webui` or `published`. */
  service: string;
  /** The share of requests that are traced, from 0 to 1. Left out, none is. */
  tracesSampleRate?: number;
}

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
  // The enum itself is in the API client, which Node would load before Sentry.
  const telemetry: `${JupiterTelemetry}` = globalProperties.telemetry;
  if (telemetry !== "sentry" || globalProperties.sentryDsn === "") {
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

/** The options the server and the browser both start Sentry with. */
export function buildSentryOptions(config: SentryConfig) {
  return {
    dsn: config.dsn,
    environment: config.environment,
    release: config.release,
    // Left alone the SDK collects all of these, and puts them in the spans of a
    // trace as well as in events. `sendDefaultPii` and the other options of older
    // versions do nothing in this one.
    dataCollection: {
      userInfo: false,
      cookies: false,
      httpHeaders: { allow: ["user-agent"] },
      httpBodies: [],
      urlQueryParams: false,
      graphQL: { document: false, variables: false },
      genAI: { inputs: false, outputs: false },
      mcp: { inputs: false, outputs: false },
      databaseQueryData: false,
      queues: false,
      stackFrameVariables: false,
    },
    beforeSend,
    beforeBreadcrumb: scrubBreadcrumb,
    // The spans of a trace go through the same scrubbing as an event: the URLs in
    // them lose their query strings. Spans are what is sent, not transactions, so
    // this is the hook; `beforeSendTransaction` is not called (ADR 0026).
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
    // An option the SDK does not know is ignored without a word, so it has to be
    // an error here.
  } satisfies Parameters<typeof init>[0];
}

/**
 * What an event goes through before it is sent: scrubbed, then grouped.
 */
function beforeSend(event: ErrorEvent, hint: EventHint): ErrorEvent {
  return fingerprintEvent(scrubEvent(event), hint);
}

/** Headers that carry a credential or the page the user was on. */
const SENSITIVE_HEADERS = new Set([
  "authorization",
  "proxy-authorization",
  "cookie",
  "set-cookie",
  "x-api-key",
  "referer",
]);

/**
 * A URL without its query string or fragment, which can carry tokens, OAuth
 * codes and the text of a search.
 */
export function stripQuery(url: string): string {
  return url.split(/[?#]/, 1)[0];
}

export function scrubEvent(event: ErrorEvent): ErrorEvent {
  const request = event.request;
  if (request !== undefined) {
    delete request.data;
    delete request.cookies;
    delete request.query_string;
    if (typeof request.url === "string") {
      request.url = stripQuery(request.url);
    }
    if (request.headers !== undefined) {
      request.headers = Object.fromEntries(
        Object.entries(request.headers).filter(
          ([name]) => !SENSITIVE_HEADERS.has(name.toLowerCase()),
        ),
      );
    }
  }
  // However it got there, the user is the id and nothing else.
  const userId = event.user?.id;
  if (userId === undefined || userId === null || userId === "") {
    delete event.user;
  } else {
    event.user = { id: String(userId) };
  }
  return event;
}

/**
 * A URL, or an absolute path, followed by its query string or fragment. What it
 * keeps is the part before them.
 */
const URL_WITH_QUERY =
  /(\bhttps?:\/\/[^\s"'?#]+|(?<=^|[\s"'(])\/[^\s"'?#]*)[?#][^\s"')]*/g;

/**
 * What the server printed, as it is sent to Sentry Logs.
 *
 * A message is free text, which cannot be cleaned, so what keeps it clean is
 * what is let in: only the server's own warnings and errors (see
 * `instrument.server.ts`). What is done here is to take the query strings out of
 * the URLs in it, as from those of an event, and to drop the arguments the
 * message was built from, which are in it already.
 */
export function scrubLog(log: Log): Log {
  if (typeof log.message === "string") {
    log.message = log.message.replace(URL_WITH_QUERY, "$1");
  }
  if (log.attributes !== undefined) {
    for (const name of Object.keys(log.attributes)) {
      if (name.startsWith("sentry.message.parameter")) {
        delete log.attributes[name];
      }
    }
  }
  return log;
}

export function scrubBreadcrumb(breadcrumb: Breadcrumb): Breadcrumb | null {
  if (breadcrumb.category === "console") {
    // Whatever the app printed, which can be anything the user typed.
    return null;
  }
  const data = breadcrumb.data;
  if (data !== undefined) {
    for (const key of ["url", "from", "to"]) {
      if (typeof data[key] === "string") {
        data[key] = stripQuery(data[key]);
      }
    }
  }
  return breadcrumb;
}

/**
 * The attributes of a span that hold a URL, which can carry a token, an OAuth
 * code or what someone searched for.
 */
const URL_ATTRIBUTES = ["url.full", "http.url", "http.target", "url.path"];

/** The attributes that are a query string or a fragment and nothing else. */
const QUERY_ATTRIBUTES = [
  "url.query",
  "http.query",
  "url.fragment",
  "http.fragment",
  "http.request.query",
];

/**
 * A span as it is sent, without the query strings and fragments of the URLs in
 * it, and without the attributes that are nothing else. Works on the span as the
 * Node server and the browser both stream it, which is a name and attributes.
 */
export function scrubSpan<
  Span extends { name: string; attributes?: Record<string, unknown> },
>(span: Span): Span {
  // A name is a method and a URL: "GET http://webapi:8000/x?y=1".
  span.name = span.name.replace(/(\S+)[?#]\S*/g, "$1");
  const attributes = span.attributes;
  if (attributes === undefined) {
    return span;
  }
  for (const name of QUERY_ATTRIBUTES) {
    delete attributes[name];
  }
  for (const name of URL_ATTRIBUTES) {
    const value = attributes[name];
    if (typeof value === "string") {
      attributes[name] = stripQuery(value);
    } else if (
      typeof value === "object" &&
      value !== null &&
      "value" in value &&
      typeof value.value === "string"
    ) {
      value.value = stripQuery(value.value);
    }
  }
  return span;
}

type ApiError = Error & {
  status: number;
  request: { method: string; url: string };
};

function isApiError(error: unknown): error is ApiError {
  if (!(error instanceof Error) || error.name !== "ApiError") {
    return false;
  }
  const { status, request } = error as Partial<ApiError>;
  return (
    typeof status === "number" &&
    typeof request?.method === "string" &&
    typeof request?.url === "string"
  );
}

/**
 * Groups the failures of an API call by endpoint and status, and says which in
 * tags. Anything else keeps Sentry's own grouping.
 *
 * The generated API client throws one `ApiError` for every failed call, from one
 * place in its own code. Left to the stack, a 502 from the web API, a 500 from a
 * loader and an expired token all become one issue that says "ApiError", and
 * each endpoint's failures cannot be counted or silenced apart. Each endpoint is
 * a use case, so grouping by endpoint and status groups by use case.
 */
export function fingerprintEvent(
  event: ErrorEvent,
  hint?: EventHint,
): ErrorEvent {
  const error = hint?.originalException;
  if (!isApiError(error)) {
    return event;
  }
  const { method, url } = error.request;
  event.fingerprint = ["api-error", method, url, String(error.status)];
  event.tags = {
    ...event.tags,
    api_endpoint: url,
    api_status: String(error.status),
  };
  return event;
}
