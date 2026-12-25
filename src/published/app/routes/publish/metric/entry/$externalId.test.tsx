import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aMetricEntry } from "@jupiter/core/apps/metrics/testing/metric-entry";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/metric/entry/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext";
const PARAMS = { externalId: "ext" };

describe("the published page of a metric entry", () => {
  it("loads what was shared", async () => {
    apiClient.metrics.metricEntryLoadPublic.mockResolvedValue({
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

    expect(apiClient.metrics.metricEntryLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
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
    apiClient.metrics.metricEntryLoadPublic.mockResolvedValue({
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
    apiClient.metrics.metricEntryLoadPublic.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a metric entry, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.METRIC_ENTRY,
    loaderData: {
      metricEntry: aMetricEntry("1"),
      tags: [],
      contacts: [],
      note: aNote(),
    },
    shows: "72.5",
    notFound: "Could not find published metric entry ext!",
    error:
      "There was an error loading published metric entry ext! Please try again!",
  });
});
