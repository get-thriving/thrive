// @vitest-environment node
import { ApiError } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";
import { z } from "zod";

import {
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL,
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON,
} from "#/core/infra/errors";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";

function apiError(status: number, body: unknown = {}): ApiError {
  return new ApiError(
    { method: "POST", url: "/" },
    { url: "/", ok: false, status, statusText: "", body },
    "Something broke",
  );
}

function thrownBy(fn: () => unknown): unknown {
  try {
    fn();
  } catch (error) {
    return error;
  }
  throw new Error("Expected it to throw");
}

const VALIDATION = { detail: [{ loc: ["body", "name"], msg: "Too short" }] };

describe("handleLoaderApiError", () => {
  it("passes a response through", () => {
    const response = new Response("x", { status: 418 });

    expect(thrownBy(() => handleLoaderApiError(response))).toBe(response);
  });

  it("keeps why access was refused", () => {
    const thrown = thrownBy(() =>
      handleLoaderApiError(
        apiError(401, { reason: USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON }),
      ),
    ) as { data: unknown; init: ResponseInit };

    expect(thrown.data).toEqual({
      reason: USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON,
    });
    expect(thrown.init.status).toBe(401);
    expect(thrown.init.statusText).toBe(
      USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL,
    );
  });

  it("reads a missing or unparseable entity as not found", () => {
    for (const error of [
      apiError(404),
      apiError(422),
      z.string().safeParse(1).error,
    ]) {
      expect(
        (thrownBy(() => handleLoaderApiError(error)) as Response).status,
      ).toBe(404);
    }
  });

  it("reads a place that is off for the user as not found", () => {
    // What a member gets for an admin page, or anyone for an app that is off.
    const thrown = thrownBy(() =>
      handleLoaderApiError(apiError(406)),
    ) as Response;

    expect(thrown.status).toBe(404);
  });

  it("makes any other failure of the WebAPI a server error", () => {
    const thrown = thrownBy(() =>
      handleLoaderApiError(apiError(500)),
    ) as Response;

    expect(thrown.status).toBe(500);
    expect(thrown.statusText).toBe("Something broke");
  });

  it("lets other errors through, and wraps what is not one", () => {
    const error = new TypeError("bug");

    expect(thrownBy(() => handleLoaderApiError(error))).toBe(error);
    expect(
      (thrownBy(() => handleLoaderApiError("what")) as Response).status,
    ).toBe(500);
  });
});

describe("handleActionApiError", () => {
  it("gives back what the user can fix on the form", () => {
    for (const status of [409, 402, 422]) {
      expect(
        handleActionApiError(apiError(status, VALIDATION), "save"),
      ).toEqual({
        theType: "some-error-no-data",
        intent: "save",
        globalError: null,
        fieldErrors: { "/name": "Too short" },
      });
    }
  });

  it("throws the rest as a loader would", () => {
    expect(
      (thrownBy(() => handleActionApiError(apiError(500))) as Response).status,
    ).toBe(500);
    expect(
      (
        thrownBy(() =>
          handleActionApiError(
            apiError(401, { reason: USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON }),
          ),
        ) as { init: ResponseInit }
      ).init.status,
    ).toBe(401);
  });
});
