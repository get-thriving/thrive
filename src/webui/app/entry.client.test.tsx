import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { decodeRenderFixReturnTo } from "@jupiter/core/infra/render-fix-return-to";

const mocks = vi.hoisted(() => ({
  hydrateRoot: vi.fn(),
  initSentryClient: vi.fn(),
}));

vi.mock("react-dom/client", () => ({ hydrateRoot: mocks.hydrateRoot }));
vi.mock("react-router/dom", () => ({ HydratedRouter: () => null }));
vi.mock("@jupiter/core/infra/telemetry/sentry/sentry-client", () => ({
  initSentryClient: mocks.initSentryClient,
}));

const replace = vi.fn();

async function start(path: string) {
  window.history.replaceState(null, "", path);
  vi.stubGlobal("location", {
    pathname: window.location.pathname,
    search: window.location.search,
    replace,
  });
  vi.resetModules();
  await import("~/entry.client");
}

function sentTo(): string {
  const url = new URL(replace.mock.calls[0][0], "http://localhost");
  return decodeRenderFixReturnTo(url.searchParams.get("returnTo")!);
}

describe("the browser's entry to the WebUI", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    document.body.innerHTML = "";
  });

  it("reports to Sentry and hydrates the page when the browser is idle", async () => {
    await start("/app/workspace/calendar");

    expect(mocks.initSentryClient).toHaveBeenCalledWith(document);
    await vi.runAllTimersAsync();
    expect(mocks.hydrateRoot).toHaveBeenCalledWith(document, expect.anything());
  });

  it("takes out what browser extensions put in the page", async () => {
    document.body.innerHTML =
      '<link rel="x-injected" href="chrome-extension://x/a.css" /><p>kept</p>';

    await start("/app/workspace/calendar");

    expect(document.body.innerHTML).toBe("<p>kept</p>");
  });

  it("sends a page that fails to hydrate to be mended, and back to it", async () => {
    await start("/app/workspace/calendar?date=2026-06-15");

    expect(window.onerror!("Hydration failed because ...")).toBe(true);

    expect(replace).toHaveBeenCalledWith(
      expect.stringMatching(/^\/app\/render-fix\?returnTo=/u),
    );
    expect(sentTo()).toBe("/app/workspace/calendar?date=2026-06-15");
  });

  it("does not send the page that mends pages to itself", async () => {
    await start("/app/render-fix?returnTo=abc");

    expect(window.onerror!("Minified React error #418")).toBe(true);

    expect(replace).not.toHaveBeenCalled();
  });

  it("leaves any other error alone", async () => {
    await start("/app/workspace/calendar");

    expect(window.onerror!("TypeError: x is undefined")).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });
});
