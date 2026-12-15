import type { Breadcrumb, ErrorEvent, Log } from "@sentry/react-router";
import { describe, expect, it } from "vitest";

import {
  buildSentryOptions,
  fingerprintEvent,
  scrubBreadcrumb,
  scrubEvent,
  scrubLog,
  scrubSpan,
  stripQuery,
} from "#/core/infra/telemetry/sentry/sentry-shared";

describe("stripQuery", () => {
  it("drops the query string and the fragment", () => {
    expect(stripQuery("https://app.test/cb?code=abc&state=x#frag")).toBe(
      "https://app.test/cb",
    );
    expect(stripQuery("/app/search?q=dear%20diary")).toBe("/app/search");
  });

  it("leaves a URL without one alone", () => {
    expect(stripQuery("https://app.test/journal/1")).toBe(
      "https://app.test/journal/1",
    );
  });
});

describe("scrubEvent", () => {
  it("drops request content and credentials, and keeps the rest", () => {
    const event = {
      type: undefined,
      request: {
        url: "https://app.test/journal?token=s3cr3t",
        method: "POST",
        data: { text: "dear diary" },
        cookies: { session: "s3cr3t" },
        query_string: "token=s3cr3t",
        headers: {
          Authorization: "Bearer s3cr3t",
          Cookie: "session=s3cr3t",
          Referer: "https://app.test/search?q=private",
          "User-Agent": "tests",
        },
      },
      user: { ip_address: "203.0.113.7" },
    } satisfies ErrorEvent;

    const scrubbed = scrubEvent(event);

    expect(scrubbed.request).toEqual({
      url: "https://app.test/journal",
      method: "POST",
      headers: { "User-Agent": "tests" },
    });
    expect(scrubbed.user).toBeUndefined();
  });

  it("keeps the id of the user and nothing else about them", () => {
    const scrubbed = scrubEvent({
      type: undefined,
      user: {
        id: 7,
        email: "someone@example.com",
        username: "someone",
        ip_address: "203.0.113.7",
      },
    });

    expect(scrubbed.user).toEqual({ id: "7" });
  });

  it("copes with an event that has no request", () => {
    expect(scrubEvent({ type: undefined })).toEqual({ type: undefined });
  });
});

describe("scrubBreadcrumb", () => {
  it("drops what the console printed", () => {
    const breadcrumb: Breadcrumb = {
      category: "console",
      message: "saved: dear diary",
    };

    expect(scrubBreadcrumb(breadcrumb)).toBeNull();
  });

  it("drops the query of the URLs it records", () => {
    const fetched: Breadcrumb = {
      category: "fetch",
      data: { url: "/app/api?token=s3cr3t", method: "GET" },
    };
    const navigated: Breadcrumb = {
      category: "navigation",
      data: { from: "/a?x=1", to: "/b?y=2#z" },
    };

    expect(scrubBreadcrumb(fetched)?.data).toEqual({
      url: "/app/api",
      method: "GET",
    });
    expect(scrubBreadcrumb(navigated)?.data).toEqual({ from: "/a", to: "/b" });
  });

  it("keeps a breadcrumb with no data", () => {
    const click: Breadcrumb = { category: "ui.click", message: "button.save" };

    expect(scrubBreadcrumb(click)).toEqual(click);
  });
});

describe("scrubLog", () => {
  it("takes the query string out of the URLs in the message", () => {
    const log: Log = {
      level: "error",
      message:
        'Failed to load https://app.test/cb?code=abc&state=x and "/app/search?q=dear%20diary" too',
    };

    expect(scrubLog(log).message).toBe(
      'Failed to load https://app.test/cb and "/app/search" too',
    );
  });

  it("leaves a message without a query alone", () => {
    const log: Log = {
      level: "warn",
      message: "Failed to load release manifest",
    };

    expect(scrubLog(log).message).toBe("Failed to load release manifest");
  });

  it("drops the arguments the message was built from, and keeps the rest", () => {
    const log: Log = {
      level: "error",
      message: "Native link failed",
      attributes: {
        "sentry.message.template": "Native %s link failed",
        "sentry.message.parameter.0": "google",
        "user.id": "7",
      },
    };

    expect(scrubLog(log).attributes).toEqual({
      "sentry.message.template": "Native %s link failed",
      "user.id": "7",
    });
  });
});

describe("scrubSpan", () => {
  it("takes the query string out of the name and the URLs", () => {
    const span = scrubSpan({
      name: "GET http://webapi:8000/x?token=secret",
      attributes: {
        "url.full": "http://webapi:8000/x?token=secret",
        "http.url": "http://webapi:8000/x?token=secret#frag",
        "http.target": "/x?token=secret",
        "http.method": "GET",
      },
    });

    expect(span.name).toBe("GET http://webapi:8000/x");
    expect(span.attributes).toEqual({
      "url.full": "http://webapi:8000/x",
      "http.url": "http://webapi:8000/x",
      "http.target": "/x",
      "http.method": "GET",
    });
  });

  it("drops the attributes that are a query string and nothing else", () => {
    const span = scrubSpan({
      name: "navigation",
      attributes: {
        "url.query": "?code=abc",
        "http.query": "?code=abc",
        "url.fragment": "#x",
        "http.fragment": "#x",
        "http.status_code": 200,
      },
    });

    expect(span.attributes).toEqual({ "http.status_code": 200 });
  });

  it("scrubs an attribute that carries its type too", () => {
    const span = scrubSpan({
      name: "GET /x",
      attributes: { "url.full": { value: "http://a/b?c=d", type: "string" } },
    });

    expect(span.attributes?.["url.full"]).toEqual({
      value: "http://a/b",
      type: "string",
    });
  });

  it("leaves a span without attributes alone", () => {
    expect(scrubSpan({ name: "x" })).toEqual({ name: "x" });
  });
});

describe("buildSentryOptions", () => {
  it("has the SDK collect nothing by itself but the browser's name", () => {
    // Its defaults are to collect all of these, in the spans of a trace too,
    // which `scrubEvent` does not see.
    const { dataCollection } = buildSentryOptions({
      dsn: "https://k@o0.ingest.sentry.io/1",
      environment: "production",
      release: "1.2.3",
      universe: "thrive",
      instance: "Main",
      service: "webui",
    });

    expect(dataCollection).toMatchObject({
      userInfo: false,
      cookies: false,
      httpHeaders: { allow: ["user-agent"] },
      httpBodies: [],
      urlQueryParams: false,
      databaseQueryData: false,
      stackFrameVariables: false,
    });
  });

  const base = {
    dsn: "https://k@o0.ingest.sentry.io/1",
    environment: "production",
    release: "1.2.3",
    universe: "thrive",
    instance: "Main",
    service: "webui",
  };

  it("traces at the rate it is given, and scrubs the spans", () => {
    const options = buildSentryOptions({ ...base, tracesSampleRate: 0.02 });

    expect(options.tracesSampleRate).toBe(0.02);
    expect(options.beforeSendSpan).toBe(scrubSpan);
  });

  it("traces nothing without a rate", () => {
    expect("tracesSampleRate" in buildSentryOptions(base)).toBe(false);
  });

  it("tags what it came from: the service, the universe and the instance", () => {
    expect(buildSentryOptions(base).initialScope).toEqual({
      tags: { service: "webui", universe: "thrive", instance: "Main" },
    });
  });
});

class ApiError extends Error {
  public readonly status: number;
  public readonly request: { method: string; url: string };

  constructor(method: string, url: string, status: number) {
    super("Internal Server Error");
    this.name = "ApiError";
    this.status = status;
    this.request = { method, url };
  }
}

function event(): ErrorEvent {
  return { type: undefined, tags: { service: "webui" } };
}

describe("fingerprintEvent", () => {
  it("groups the failures of an API call by endpoint and status", () => {
    const grouped = fingerprintEvent(event(), {
      originalException: new ApiError("POST", "/inbox-task-find", 502),
    });

    expect(grouped.fingerprint).toEqual([
      "api-error",
      "POST",
      "/inbox-task-find",
      "502",
    ]);
    expect(grouped.tags).toEqual({
      service: "webui",
      api_endpoint: "/inbox-task-find",
      api_status: "502",
    });
  });

  it("keeps two endpoints, and two statuses, apart", () => {
    const one = fingerprintEvent(event(), {
      originalException: new ApiError("POST", "/a", 500),
    });
    const other = fingerprintEvent(event(), {
      originalException: new ApiError("POST", "/b", 500),
    });
    const status = fingerprintEvent(event(), {
      originalException: new ApiError("POST", "/a", 502),
    });

    expect(one.fingerprint).not.toEqual(other.fingerprint);
    expect(one.fingerprint).not.toEqual(status.fingerprint);
  });

  it("leaves any other error to Sentry's own grouping", () => {
    const untouched = fingerprintEvent(event(), {
      originalException: new TypeError("x is undefined"),
    });

    expect(untouched.fingerprint).toBeUndefined();
    expect(untouched.tags).toEqual({ service: "webui" });
  });

  it("copes with an event that has no original exception", () => {
    expect(fingerprintEvent(event()).fingerprint).toBeUndefined();
    expect(
      fingerprintEvent(event(), { originalException: "a string" }).fingerprint,
    ).toBeUndefined();
  });

  it("is not fooled by an error that only has the name", () => {
    const lookalike = new Error("nope");
    lookalike.name = "ApiError";

    expect(
      fingerprintEvent(event(), { originalException: lookalike }).fingerprint,
    ).toBeUndefined();
  });
});
