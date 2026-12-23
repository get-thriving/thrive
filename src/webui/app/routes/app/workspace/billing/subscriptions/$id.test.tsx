// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/billing/subscriptions/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/billing/subscriptions/s";
const PARAMS = { id: "s" };

describe("a subscription", () => {
  it("loads it", async () => {
    apiClient.commerce.subscriptionLoad.mockResolvedValue({
      subscription: { ref_id: "s" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      subscription: { ref_id: "s" },
    });
    expect(apiClient.commerce.subscriptionLoad).toHaveBeenCalledWith({
      ref_id: "s",
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.commerce.subscriptionLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
