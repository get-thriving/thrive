// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import {
  requireStore,
  selfHostedStoreUrl,
} from "~/routes/app/public/store/store.server";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const { globalProperties } = vi.hoisted(() => ({
  globalProperties: { commerceBackend: "stripe" },
}));

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: globalProperties,
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "https://app.example.com/" },
}));

describe("the self-hosted store", () => {
  it("is there where commerce runs on Stripe", () => {
    expect(() => requireStore()).not.toThrow();
  });

  it("is not there anywhere else", () => {
    globalProperties.commerceBackend = "none";

    expect(() => requireStore()).toThrow(Response);
    globalProperties.commerceBackend = "stripe";
  });

  it.each([
    ["", "https://app.example.com/app/public/store/self-hosted"],
    [
      "/success",
      "https://app.example.com/app/public/store/self-hosted/success",
    ],
  ])("gives the whole address of its page %j", (subPath, url) => {
    expect(selfHostedStoreUrl(subPath)).toBe(url);
  });
});
