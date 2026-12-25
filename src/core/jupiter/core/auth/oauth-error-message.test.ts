import { ApiError } from "@jupiter/webapi-client";
import { StatusCodes } from "http-status-codes";
import { describe, expect, it } from "vitest";

import { oauthErrorMessage } from "#/core/auth/oauth-error-message";

function apiError(status: number, body: unknown): ApiError {
  return new ApiError(
    { method: "POST", url: "/google-login" },
    { url: "/google-login", ok: false, status, statusText: "", body },
    "Refused",
  );
}

describe("oauthErrorMessage", () => {
  it("is the backend's message for a refused sign in", () => {
    expect(
      oauthErrorMessage(
        apiError(StatusCodes.UNPROCESSABLE_ENTITY, {
          detail: [{ msg: "An account with this email already exists" }],
        }),
      ),
    ).toBe("An account with this email already exists");
  });

  it("is nothing for any other error", () => {
    expect(
      oauthErrorMessage(
        apiError(StatusCodes.INTERNAL_SERVER_ERROR, {
          detail: [{ msg: "Traceback" }],
        }),
      ),
    ).toBeUndefined();
    expect(
      oauthErrorMessage(apiError(StatusCodes.UNPROCESSABLE_ENTITY, {})),
    ).toBeUndefined();
    expect(
      oauthErrorMessage(
        apiError(StatusCodes.UNPROCESSABLE_ENTITY, { detail: [{ msg: 42 }] }),
      ),
    ).toBeUndefined();
    expect(oauthErrorMessage(new Error("offline"))).toBeUndefined();
  });
});
