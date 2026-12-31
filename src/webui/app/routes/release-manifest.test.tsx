// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { loader } from "~/routes/release-manifest";

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    appsStorageUrl: "https://apps.example.com",
    version: "1.2.3",
  },
}));

const fetchMock = vi.fn();

describe("the release manifest", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    fetchMock.mockReset();
  });

  it("says which apps are out for this version", async () => {
    fetchMock.mockResolvedValue(Response.json({ web: "ready" }));

    expect(await (await loader()).json()).toEqual({
      ok: true,
      res: { latestServerVersion: "1.2.3", manifest: { web: "ready" } },
    });
    expect(fetchMock).toHaveBeenCalledWith(
      "https://apps.example.com/v1.2.3/release-manifest.json",
      { cache: "no-store" },
    );
  });

  it.each([
    [
      "one it cannot read",
      () => fetchMock.mockResolvedValue(Response.json({ web: "nope" })),
    ],
    ["none", () => fetchMock.mockRejectedValue(new Error("offline"))],
  ])("says it has none when it gets %s", async (_what, arrange) => {
    const quiet = vi
      .spyOn(console, "error")
      .mockImplementation(() => undefined);
    arrange();

    expect(await (await loader()).json()).toEqual({ ok: false });
    quiet.mockRestore();
  });
});
