import { ApiError } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  isUserNotAllowedAccessToEntityApiError,
  isUserNotAllowedAccessToEntityError,
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL,
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON,
} from "#/core/infra/errors";

function apiError(status: number, body: unknown): ApiError {
  return new ApiError(
    { method: "POST", url: "/" },
    { url: "/", ok: false, status, statusText: "", body },
    "Refused",
  );
}

// What React Router hands an error boundary for a thrown response.
function routeError(status: number, statusText: string, data: unknown) {
  return { status, statusText, internal: false, data };
}

const NO_GRANT = { reason: USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON };

describe("errors for a missing grant", () => {
  it("is a 401 from the WebAPI with the reason", () => {
    expect(
      isUserNotAllowedAccessToEntityApiError(apiError(401, NO_GRANT)),
    ).toBe(true);
    expect(isUserNotAllowedAccessToEntityApiError(apiError(401, {}))).toBe(
      false,
    );
    expect(
      isUserNotAllowedAccessToEntityApiError(apiError(403, NO_GRANT)),
    ).toBe(false);
  });

  it("is also a route error that carries the reason or the label", () => {
    expect(isUserNotAllowedAccessToEntityError(apiError(401, NO_GRANT))).toBe(
      true,
    );
    expect(
      isUserNotAllowedAccessToEntityError(
        routeError(401, "Unauthorized", NO_GRANT),
      ),
    ).toBe(true);
    expect(
      isUserNotAllowedAccessToEntityError(
        routeError(401, USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL, null),
      ),
    ).toBe(true);
  });

  it("is not a session that ran out, or anything else", () => {
    expect(
      isUserNotAllowedAccessToEntityError(
        routeError(401, "Unauthorized", null),
      ),
    ).toBe(false);
    expect(
      isUserNotAllowedAccessToEntityError(
        routeError(404, "Not Found", NO_GRANT),
      ),
    ).toBe(false);
    expect(isUserNotAllowedAccessToEntityError(new Error("x"))).toBe(false);
  });
});
