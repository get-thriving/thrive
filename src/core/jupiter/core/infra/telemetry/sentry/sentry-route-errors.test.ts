import { describe, expect, it } from "vitest";

import { isExpectedRouteError } from "#/core/infra/telemetry/sentry/sentry-route-errors";

function response(status: number) {
  return { status, statusText: "", internal: true, data: "" };
}

describe("isExpectedRouteError", () => {
  it("is true for a thrown response below 500", () => {
    expect(isExpectedRouteError(response(404))).toBe(true);
    expect(isExpectedRouteError(response(403))).toBe(true);
    expect(isExpectedRouteError(response(426))).toBe(true);
  });

  it("is false for a thrown 5xx, which is a failure", () => {
    expect(isExpectedRouteError(response(500))).toBe(false);
    expect(isExpectedRouteError(response(502))).toBe(false);
  });

  it("is true for a URL no route matches", () => {
    expect(
      isExpectedRouteError(new Error('No route matches URL "/wp-login.php"')),
    ).toBe(true);
  });

  it("is false for any other error", () => {
    expect(isExpectedRouteError(new Error("connect ECONNREFUSED"))).toBe(false);
    expect(isExpectedRouteError("boom")).toBe(false);
    expect(isExpectedRouteError(undefined)).toBe(false);
  });
});
