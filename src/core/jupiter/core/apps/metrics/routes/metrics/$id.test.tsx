// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/metrics/routes/metrics/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/metrics/1";
const PARAMS = { id: "1" };

describe("the metric page", () => {
  it("loads the metric, its entries and their tags and contacts", async () => {
    noTagsOrContacts();
    apiClient.metrics.metricLoad.mockResolvedValue({
      metric: { ref_id: "1" },
      metric_entries: [{ ref_id: "5" }],
      metric_entry_tags: {},
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      metric: { ref_id: "1" },
      metricEntries: [{ ref_id: "5" }],
      metricEntryContactsByRefId: {},
      publishEntity: null,
      accessStatus: null,
    });
  });

  it("is not found for a metric that is not there", async () => {
    noTagsOrContacts();
    apiClient.metrics.metricLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["archive", "metricArchive"],
    ["remove", "metricRemove"],
  ])("does %s and goes back to the metrics", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `metrics.${method}`,
      with: { ref_id: "1" },
      to: "/app/workspace/apps/metrics",
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
