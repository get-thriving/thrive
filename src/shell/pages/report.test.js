import { beforeEach, describe, expect, it } from "vitest";

import * as adapter from "#adapter";

import { installErrorReporting, reportFailure } from "./report.js";

describe("reporting from a shell page", () => {
  beforeEach(() => {
    adapter.reset();
  });

  it("reports an error the page does not catch", () => {
    installErrorReporting();
    const error = new TypeError("x is undefined");

    window.dispatchEvent(new ErrorEvent("error", { error, message: "m" }));

    expect(adapter.report).toHaveBeenCalledWith({
      type: "error",
      name: "TypeError",
      message: "x is undefined",
      stack: error.stack,
    });
  });

  it("reports a promise the page lets fail", () => {
    installErrorReporting();
    const event = new Event("unhandledrejection");
    event.reason = "it broke";

    window.dispatchEvent(event);

    expect(adapter.report).toHaveBeenCalledWith({
      type: "error",
      name: undefined,
      message: "it broke",
      stack: undefined,
    });
  });

  it("reports why the error page is shown", () => {
    reportFailure(new URLSearchParams("reason=http&code=502"));

    expect(adapter.report).toHaveBeenCalledWith({
      type: "failure",
      reason: "http",
      code: "502",
      detail: null,
    });
  });

  it("never breaks the page, whatever the adapter does", async () => {
    adapter.report.mockImplementation(() => {
      throw new Error("no SDK");
    });
    expect(() => reportFailure(new URLSearchParams())).not.toThrow();

    adapter.report.mockRejectedValue(new Error("offline"));
    expect(() => reportFailure(new URLSearchParams())).not.toThrow();
    await Promise.resolve();
  });
});
