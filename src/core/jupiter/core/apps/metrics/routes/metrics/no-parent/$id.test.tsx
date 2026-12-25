// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/metrics/routes/metrics/no-parent/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/metrics/no-parent/5";

describe("the address of an entry without its metric", () => {
  it("goes to the entry inside its metric", async () => {
    apiClient.metrics.metricEntryLoad.mockResolvedValue({
      metric_entry: { ref_id: "5", metric_ref_id: "1" },
    } as never);

    expect(locationOf(await loader(loaderArgs(PATH, { id: "5" })))).toBe(
      "/app/workspace/apps/metrics/1/entries/5",
    );
  });

  it("is not found for an entry that is not there", async () => {
    apiClient.metrics.metricEntryLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, { id: "5" }))).rejects.toMatchObject({
      status: 404,
    });
  });
});
