// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { loadFrontDoorInfo } from "@jupiter/core/frontdoor.server";
import { tagRequestWithAppShell } from "@jupiter/core/infra/telemetry/sentry/sentry-tags";

import { loader, shouldRevalidate } from "~/routes/app";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "1.2.3" },
}));
vi.mock("@jupiter/core/config-client", async (importOriginal) => ({
  ...(await importOriginal<object>()),
  serverToClientGlobalProperties: vi.fn((props: object) => ({ client: props })),
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "https://app.example.com" },
  serverToClientServiceProperties: vi.fn(
    (props: object, frontDoor: object) => ({
      client: props,
      frontDoor,
    }),
  ),
}));
vi.mock("@jupiter/core/frontdoor.server", () => ({
  loadFrontDoorInfo: vi.fn(async () => ({ appShell: "browser" })),
}));
vi.mock("@jupiter/core/infra/telemetry/sentry/sentry-tags", () => ({
  tagRequestWithAppShell: vi.fn(),
  tagBrowserWithAppShell: vi.fn(),
}));

describe("the app", () => {
  it("hands the client the properties it may see, for the shell it runs in", async () => {
    const args = loaderArgs("/app");
    args.request.headers.set("Cookie", "frontdoor=x");
    args.request.headers.set("User-Agent", "Firefox");

    expect(await loader(args)).toEqual({
      globalProperties: { client: { version: "1.2.3" } },
      serviceProperties: {
        client: { webUiUrl: "https://app.example.com" },
        frontDoor: { appShell: "browser" },
      },
    });
    expect(loadFrontDoorInfo).toHaveBeenCalledWith(
      "1.2.3",
      "frontdoor=x",
      "Firefox",
    );
    expect(tagRequestWithAppShell).toHaveBeenCalledWith({
      appShell: "browser",
    });
  });

  it("never loads again", () => {
    expect(shouldRevalidate({} as never)).toBe(false);
  });
});
