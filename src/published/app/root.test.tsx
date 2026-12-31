// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";

const globalProperties = vi.hoisted(() => ({
  publicName: "Thrive",
  hosting: "hosted-global",
  instance: "i",
  env: "production",
  version: "1.2.3",
  universe: "u",
  telemetry: "sentry",
  sentryDsn: "https://key@sentry.example.org/1",
  sentryTracesSampleRate: 0.1,
}));

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: globalProperties,
}));

import { links, loader, meta, shouldRevalidate } from "~/root";

function load(cookie?: string) {
  const args = loaderArgs("/publish/metric/ext");
  if (cookie) {
    args.request.headers.set("Cookie", cookie);
  }
  return loader(args);
}

describe("the root of the published site", () => {
  it("starts Sentry in the browser as the published site", async () => {
    expect((await load()).sentry).toMatchObject({
      dsn: "https://key@sentry.example.org/1",
      service: "published",
      release: "1.2.3",
    });
  });

  it("draws the color scheme the device said it prefers", async () => {
    expect((await load()).osColorScheme).toBeNull();
    expect(
      (await load("a=b; _jupiter_os_color_scheme=dark")).osColorScheme,
    ).toBe("dark");
  });

  it("is titled by the public name", async () => {
    const loaderData = await load();

    expect(meta({ loaderData })).toEqual([{ title: "Thrive" }]);
  });

  it("loads every font face the pages use", () => {
    expect(links()).toHaveLength(8);
    expect(links().every((link) => link.rel === "stylesheet")).toBe(true);
  });

  it("is never loaded again", () => {
    expect(shouldRevalidate({} as never)).toBe(false);
  });
});
