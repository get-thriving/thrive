import { describe, expect, it } from "vitest";

import {
  describeExpectedRouteError,
  isExpectedRouteError,
} from "#/core/infra/telemetry/sentry/sentry-route-errors";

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

describe("describeExpectedRouteError", () => {
  const request = new Request("https://app.test/.env?token=secret");

  it("is one line with the path and the status", () => {
    expect(
      describeExpectedRouteError(
        { ...response(404), statusText: "Not Found" },
        request,
      ),
    ).toBe("GET /.env: 404 Not Found");
    expect(describeExpectedRouteError(response(426), request)).toBe(
      "GET /.env: 426",
    );
  });

  it("says a URL no route matches is not found", () => {
    expect(
      describeExpectedRouteError(
        new Error('No route matches URL "/.env"'),
        request,
      ),
    ).toBe("GET /.env: 404 Not Found");
  });

  it("leaves out what was thrown", () => {
    expect(
      describeExpectedRouteError(
        { ...response(403), data: "Ada's journal" },
        request,
      ),
    ).not.toContain("Ada");
  });
});
