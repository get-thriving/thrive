// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/metric/$externalId/$entryId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext/e";
const PARAMS = { externalId: "ext", entryId: "e" };

describe("the published page of a metric entry", () => {
  it("loads what was shared", async () => {
    apiClient.metrics.metricEntryLoadPublicFromMetric.mockResolvedValue({
      contacts: { k: "contacts" },
      metric_entry: {
        k: "metric_entry",
        value: 3,
        collection_time: "2026-06-15",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      note: { k: "note" },
      tags: { k: "tags" },
    } as never);

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(
      apiClient.metrics.metricEntryLoadPublicFromMetric,
    ).toHaveBeenCalledWith({ external_id: "ext", ref_id: "e" });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
      externalId: "ext",
      metricEntry: {
        k: "metric_entry",
        value: 3,
        collection_time: "2026-06-15",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      note: { k: "note" },
      tags: { k: "tags" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "3 at 2026-06-15",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.metrics.metricEntryLoadPublicFromMetric.mockResolvedValue({
      metric_entry: {
        k: "metric_entry",
        value: 3,
        collection_time: "2026-06-15",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      contacts: [],
      note: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.metrics.metricEntryLoadPublicFromMetric.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
