// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { serveImage } from "@jupiter/core/common/sub/images/serve-image.server";

import { loader } from "~/routes/images";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/common/sub/images/serve-image.server", () => ({
  serveImage: vi.fn(async () => new Response("png")),
}));

describe("an image the WebAPI keeps", () => {
  it("is served by the WebAPI, for anyone with the link", async () => {
    const response = await loader(
      loaderArgs("/images/avatar/a/b.png", { "*": "avatar/a/b.png" }),
    );

    expect(await response.text()).toBe("png");
    expect(serveImage).toHaveBeenCalledWith(apiClient, "avatar/a/b.png");
  });
});
