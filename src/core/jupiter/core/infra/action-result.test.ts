import { describe, expect, it } from "vitest";

import {
  aFieldError,
  aGlobalError,
  getFieldError,
  isNoErrorNoData,
  isNoErrorSomeData,
  noErrorNoData,
  noErrorSomeData,
  validationErrorToUIErrorInfo,
} from "#/core/infra/action-result";

describe("action results", () => {
  it("tells the kinds apart", () => {
    expect(isNoErrorSomeData(noErrorSomeData(1))).toBe(true);
    expect(isNoErrorSomeData(noErrorNoData())).toBe(false);
    expect(isNoErrorNoData(noErrorNoData())).toBe(true);
    expect(isNoErrorNoData(aGlobalError("No"))).toBe(false);
    expect(noErrorSomeData({ a: 1 })).toEqual({
      theType: "no-error-some-data",
      data: { a: 1 },
    });
  });

  it("makes global and field errors", () => {
    expect(aGlobalError("Down")).toEqual({
      theType: "some-error-no-data",
      globalError: "Down",
      fieldErrors: {},
    });
    expect(aFieldError("/name", "Too short")).toEqual({
      theType: "some-error-no-data",
      globalError: null,
      fieldErrors: { "/name": "Too short" },
    });
  });

  it("finds the error of a field by its prefix", () => {
    const errors = aFieldError("/name/first", "Too short");

    expect(getFieldError(errors, "/name")).toBe("Too short");
    expect(getFieldError(errors, "/email")).toBeUndefined();
    expect(getFieldError(undefined, "/name")).toBeUndefined();
  });

  it("turns the WebAPI's validation errors into errors for the form", () => {
    expect(
      validationErrorToUIErrorInfo(
        {
          detail: [
            { loc: ["body"], msg: "Bad request" },
            { loc: ["body", "name"], msg: "Too short" },
            { loc: ["body", "items", 0, "body_text"], msg: "Empty" },
          ],
        },
        "create",
      ),
    ).toEqual({
      theType: "some-error-no-data",
      intent: "create",
      globalError: "Bad request",
      fieldErrors: { "/name": "Too short", "/items/0/body_text": "Empty" },
    });
  });

  it("refuses a body that is not a validation error", () => {
    expect(() => validationErrorToUIErrorInfo({ detail: "nope" })).toThrow();
  });
});
