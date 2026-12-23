// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/metrics/routes/metrics";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/metrics";

function aMetric(refId: string, ownerRefId: string) {
  return { metric: { ref_id: refId }, owner: { ref_id: ownerRefId } };
}

describe("the metrics page", () => {
  it("loads the metrics and their tags", async () => {
    const entries = [aMetric("1", "bob")];
    apiClient.metrics.metricFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({ entries, allTags: [] });
  });

  it("opens the user's own first metric, else the first one", async () => {
    const entries = [aMetric("1", "bob"), aMetric("2", "ada")];
    apiClient.metrics.metricFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
    expect(pick("2026-06-15" as never, "carol")).toBe(`${PATH}/1`);
  });

  it("opens nothing when there are no metrics", async () => {
    apiClient.metrics.metricFind.mockResolvedValue({ entries: [] } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });
});
