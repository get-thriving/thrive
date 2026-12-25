// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { loader } from "~/routes/pwa-manifest";

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    publicName: "Thrive",
    hosting: "hosted-global",
    instance: "x",
    version: "1.2.3",
  },
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { pwaStartUrl: "/app/frontdoor?appShell=pwa" },
}));

const IPHONE =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148";

describe("the PWA's manifest", () => {
  it("starts the app at the front door, saying which version and platform it is", async () => {
    const response = await loader({
      request: new Request("http://localhost/pwa-manifest", {
        headers: { "User-Agent": IPHONE },
      }),
    } as never);

    expect(await response.json()).toEqual({
      name: "Thrive",
      short_name: "Thrive",
      start_url:
        "/app/frontdoor?appShell=pwa&clientVersion=1.2.3&appPlatform=mobile-ios",
      display: "standalone",
      icons: [{ src: "logo.png", type: "image/png", sizes: "512x512" }],
    });
  });
});
