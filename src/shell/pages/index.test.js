import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as adapter from "#adapter";

import { openPage, stubLocation } from "../testing/page.js";

const FRONTDOOR = "https://app.example.org/frontdoor?clientVersion=1.2.3";

describe("the loader", () => {
  beforeEach(() => {
    adapter.reset();
    adapter.getWebUiUrl.mockResolvedValue(FRONTDOOR);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("goes to the picked server's front door, saying which it is", async () => {
    const location = stubLocation();

    await openPage("index");

    expect(adapter.init).toHaveBeenCalled();
    expect(adapter.getWebUiUrl).toHaveBeenCalledWith({ hostedGlobal: false });
    expect(document.getElementById("server").textContent).toBe(
      "https://app.example.org",
    );
    expect(location.href).toBe(FRONTDOOR);
  });

  it("goes to the official server when asked to", async () => {
    stubLocation("?hostedGlobal=true");

    await openPage("index");

    expect(adapter.getWebUiUrl).toHaveBeenCalledWith({ hostedGlobal: true });
  });

  it("shows the error page when it cannot even start", async () => {
    const location = stubLocation();
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    adapter.getWebUiUrl.mockRejectedValue(new Error("no config"));

    await openPage("index");

    expect(location.replace).toHaveBeenCalledWith(
      "error.html?reason=load-failed&detail=no+config",
    );
    expect(location.href).toBe("");
  });

  it("shows the error page when the server never answers", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout"] });
    const location = stubLocation();
    await openPage("index");
    expect(location.replace).not.toHaveBeenCalled();

    await vi.advanceTimersByTimeAsync(10_000);

    expect(location.replace).toHaveBeenCalledWith(
      `error.html?reason=timeout&detail=10&url=${encodeURIComponent(FRONTDOOR).replaceAll("%20", "+")}`,
    );
  });
});
