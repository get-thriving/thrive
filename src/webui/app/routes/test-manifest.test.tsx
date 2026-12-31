// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";

import { loader } from "~/routes/test-manifest";

const { globalProperties } = vi.hoisted(() => ({
  globalProperties: {
    env: "local",
    authProvider: "local",
    emailVerificationStrategy: "none",
    locationResolver: "fake",
    hosting: "local",
    commerceBackend: "none",
  },
}));

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: globalProperties,
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    webApiUrl: "http://webapi",
    apiUrl: "http://api",
    mcpUrl: "http://mcp",
    webUiUrl: "http://webui",
    publishedUrl: "http://published",
    docsUrl: "http://docs",
  },
}));

describe("what the integration tests are told of the instance", () => {
  afterEach(() => {
    globalProperties.env = "local";
  });

  it("says where its services are and how it is set up", async () => {
    expect(await (await loader()).json()).toEqual({
      webApiUrl: "http://webapi",
      apiUrl: "http://api",
      mcpUrl: "http://mcp",
      webUiUrl: "http://webui",
      publishedUrl: "http://published",
      docsUrl: "http://docs",
      authStrategy: "local",
      emailVerificationStrategy: "none",
      locationResolver: "fake",
      hosting: "local",
      commerceBackend: "none",
    });
  });

  it("is not there in production", async () => {
    globalProperties.env = "production";

    await expect(loader()).rejects.toMatchObject({ status: 404 });
  });
});
