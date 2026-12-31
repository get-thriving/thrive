import { describe, expect, it } from "vitest";

import { ErrorReason, describeReason, errorPageUrl } from "./errors.js";

function described(url) {
  return describeReason(new URL(url, "file:///app/").searchParams);
}

describe("the error page's query", () => {
  it("says only what was given", () => {
    expect(errorPageUrl({ reason: ErrorReason.HTTP, code: 502 })).toBe(
      "error.html?reason=http&code=502",
    );
    expect(
      errorPageUrl({
        reason: ErrorReason.TIMEOUT,
        detail: 10,
        url: "https://app.example.org/frontdoor?x=1",
      }),
    ).toBe(
      "error.html?reason=timeout&detail=10&url=https%3A%2F%2Fapp.example.org%2Ffrontdoor%3Fx%3D1",
    );
  });

  it.each([
    [
      { reason: ErrorReason.TIMEOUT, detail: 10 },
      "The server took longer than 10 seconds to respond.",
    ],
    [
      { reason: ErrorReason.LOAD_FAILED, detail: "no network" },
      "The app couldn't start loading the server: no network",
    ],
    [
      { reason: ErrorReason.LOAD_FAILED },
      "The app couldn't start loading the server.",
    ],
    [
      { reason: ErrorReason.HTTP, code: 503 },
      "The server ran into a problem and answered with an error (HTTP 503).",
    ],
    [
      {},
      "The server couldn't be loaded. It might be down, or you might be offline.",
    ],
  ])("tells the person why they are on it: %o", (failure, text) => {
    expect(described(errorPageUrl({ reason: "", ...failure }))).toBe(text);
  });

  it.each([
    ["ERR_INTERNET_DISCONNECTED", "You appear to be offline."],
    ["ERR_NAME_NOT_RESOLVED", "The server's address couldn't be found."],
    [
      "ERR_CONNECTION_REFUSED",
      "The server refused the connection. It might be down.",
    ],
    ["ERR_TIMED_OUT", "The server took too long to respond."],
    ["ERR_CONNECTION_RESET", "The connection to the server was interrupted."],
    [
      "ERR_ADDRESS_UNREACHABLE",
      "The server can't be reached from this network.",
    ],
    [
      "ERR_CERT_DATE_INVALID",
      "The server's secure connection couldn't be verified.",
    ],
    [
      "ERR_SSL_PROTOCOL_ERROR",
      "The server's secure connection couldn't be verified.",
    ],
    ["ERR_FAILED", "The server couldn't be loaded."],
  ])("puts a failed navigation's %s in words", (name, text) => {
    expect(
      described(
        errorPageUrl({
          reason: ErrorReason.NAVIGATION,
          detail: name,
          code: -1,
        }),
      ),
    ).toBe(`${text} (${name}, code -1)`);
  });
});
