import type { ErrorEvent } from "@sentry/react-router";
import { describe, expect, it } from "vitest";

import { fingerprintEvent } from "#/core/infra/sentry/sentry-fingerprint.mjs";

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
