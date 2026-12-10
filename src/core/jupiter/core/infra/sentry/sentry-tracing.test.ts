import { describe, expect, it } from "vitest";

import { buildSentryOptions } from "#/core/infra/sentry/sentry-options.mjs";
import {
  DEFAULT_TRACES_SAMPLE_RATE,
  isHealthCheck,
  parseTracesSampleRate,
  scrubSpan,
  tracePropagationTargets,
} from "#/core/infra/sentry/sentry-tracing.mjs";

describe("parseTracesSampleRate", () => {
  it("is a small share unless the deployment says otherwise", () => {
    expect(parseTracesSampleRate(undefined)).toBe(DEFAULT_TRACES_SAMPLE_RATE);
    expect(parseTracesSampleRate("  ")).toBe(DEFAULT_TRACES_SAMPLE_RATE);
    expect(DEFAULT_TRACES_SAMPLE_RATE).toBeLessThanOrEqual(0.05);
  });

  it("takes what it is given, zero included", () => {
    expect(parseTracesSampleRate("0.1")).toBe(0.1);
    expect(parseTracesSampleRate("0")).toBe(0);
    expect(parseTracesSampleRate("1")).toBe(1);
  });

  it.each(["abc", "-0.1", "1.5", "NaN", "Infinity"])(
    "stops the start for %s, rather than guess",
    (raw) => {
      expect(() => parseTracesSampleRate(raw)).toThrow(
        /SENTRY_TRACES_SAMPLE_RATE/,
      );
    },
  );
});

describe("tracePropagationTargets", () => {
  it("is the WebAPI and no one else", () => {
    expect(
      tracePropagationTargets({
        WEBAPI_SERVER_HOST: "jupiter-webapi-srv",
        WEBAPI_URL: "https://webapi.infra.get-thriving.com",
      }),
    ).toEqual(["jupiter-webapi-srv", "https://webapi.infra.get-thriving.com"]);
  });

  it("is no one where there is no WebAPI to tell, rather than everyone", () => {
    expect(tracePropagationTargets({})).toEqual([]);
    expect(
      tracePropagationTargets({ WEBAPI_SERVER_HOST: " ", WEBAPI_URL: "" }),
    ).toEqual([]);
  });
});

describe("isHealthCheck", () => {
  it("is the health paths of both servers, query or not", () => {
    expect(isHealthCheck("/healthz")).toBe(true);
    expect(isHealthCheck("/publish/healthz")).toBe(true);
    expect(isHealthCheck("/healthz?probe=1")).toBe(true);
  });

  it("is not a page", () => {
    expect(isHealthCheck("/app/workspace")).toBe(false);
    expect(isHealthCheck("/healthzz")).toBe(false);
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
