import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as adapter from "#adapter";

import { openPage, settled, stubLocation } from "../testing/page.js";

const SELF_HOSTED = "https://thrive.example.net";

function byId(id) {
  return document.getElementById(id);
}

describe("the error page", () => {
  beforeEach(() => {
    adapter.reset();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("says why it is shown, reports it, and checks the server again", async () => {
    stubLocation("?reason=http&code=502");

    await openPage("error");

    expect(byId("message").textContent).toBe(
      "The server ran into a problem and answered with an error (HTTP 502).",
    );
    expect(adapter.report).toHaveBeenCalledWith(
      expect.objectContaining({ type: "failure", reason: "http", code: "502" }),
    );
    expect(adapter.checkServer).toHaveBeenCalledWith(adapter.OFFICIAL);
    expect(byId("problem").classList.contains("pending")).toBe(false);
    expect(byId("problem").textContent).toMatch(/^None found now/u);
  });

  it("names the official server as such, and offers no way to it", async () => {
    stubLocation();

    await openPage("error");

    expect(byId("server").textContent).toBe(`${adapter.OFFICIAL} (official)`);
    expect(byId("use-global").hidden).toBe(true);
  });

  it("checks the server that failed, and offers the official one", async () => {
    stubLocation(`?reason=timeout&detail=10&url=${SELF_HOSTED}/frontdoor`);
    adapter.reset({ serverUrl: SELF_HOSTED });
    adapter.checkServer.mockResolvedValue({
      result: "error",
      errorMsg: "The server is not answering.",
    });

    await openPage("error");

    expect(byId("server").textContent).toBe(SELF_HOSTED);
    expect(byId("use-global").hidden).toBe(false);
    expect(adapter.checkServer).toHaveBeenCalledWith(SELF_HOSTED);
    expect(byId("problem").classList.contains("problem")).toBe(true);
    expect(byId("problem").textContent).toBe("The server is not answering.");
  });

  it("tries again, picks another server or goes to the official one", async () => {
    const location = stubLocation();
    adapter.reset({ serverUrl: SELF_HOSTED });
    await openPage("error");

    byId("retry").click();
    expect(location.href).toBe("index.html");
    byId("change-server").click();
    expect(location.href).toBe("pick-server.html");
    byId("use-global").click();
    expect(location.href).toBe("index.html?hostedGlobal=true");
  });

  it("can quit the app only where the app can be quit", async () => {
    stubLocation();
    await openPage("error");
    expect(byId("exit").hidden).toBe(true);

    adapter.reset({ exitable: true });
    await openPage("error");
    expect(byId("exit").hidden).toBe(false);
    byId("exit").click();
    await settled();
    expect(adapter.exit).toHaveBeenCalled();
  });
});
