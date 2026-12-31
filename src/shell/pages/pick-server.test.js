import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as adapter from "#adapter";

import { openPage, settled, stubLocation } from "../testing/page.js";

const SELF_HOSTED = "https://thrive.example.net";

function byId(id) {
  return document.getElementById(id);
}

async function submit(url) {
  byId("server-url").value = url;
  byId("pick-server-form").dispatchEvent(
    new Event("submit", { cancelable: true }),
  );
  await settled();
}

describe("the server picker", () => {
  beforeEach(() => {
    adapter.reset();
    stubLocation();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("starts empty on the official server", async () => {
    await openPage("pick-server");

    expect(byId("server-url").value).toBe("");
  });

  it("starts on the server picked before", async () => {
    adapter.reset({ serverUrl: SELF_HOSTED });

    await openPage("pick-server");

    expect(byId("server-url").value).toBe(SELF_HOSTED);
  });

  it("picks the server asked for, busy while it is checked", async () => {
    let answer;
    adapter.pickServer.mockReturnValue(
      new Promise((done) => {
        answer = done;
      }),
    );
    await openPage("pick-server");

    await submit(SELF_HOSTED);

    expect(adapter.pickServer).toHaveBeenCalledWith(SELF_HOSTED);
    expect(byId("connect").textContent).toBe("Checking…");
    expect(byId("server-url").disabled).toBe(true);
    answer({ result: "ok", serverUrl: SELF_HOSTED });
  });

  it("says what is wrong with a server it cannot pick, until it is edited", async () => {
    adapter.pickServer.mockResolvedValue({
      result: "error",
      errorMsg: "That is not a Thrive server.",
    });
    await openPage("pick-server");

    await submit("https://example.org");

    expect(byId("server-url-error").textContent).toBe(
      "That is not a Thrive server.",
    );
    expect(byId("server-url-field").classList.contains("invalid")).toBe(true);
    expect(byId("server-url").getAttribute("aria-invalid")).toBe("true");
    expect(byId("connect").textContent).toBe("Pick Server");
    expect(byId("server-url").disabled).toBe(false);

    byId("server-url").dispatchEvent(new Event("input"));

    expect(byId("server-url-error").textContent).toBe("");
    expect(byId("server-url").getAttribute("aria-invalid")).toBe("false");
  });

  it("fills in the official server", async () => {
    await openPage("pick-server");

    byId("use-global").click();

    expect(byId("server-url").value).toBe(adapter.OFFICIAL);
  });

  it("goes back to the loader", async () => {
    const location = stubLocation();
    await openPage("pick-server");

    byId("go-back").click();

    expect(location.href).toBe("index.html");
  });
});
