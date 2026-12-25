// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/metrics/routes/metrics/$id/entries/$entryId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/metrics/1/entries/5";
const PARAMS = { id: "1", entryId: "5" };
const METRIC = "/app/workspace/apps/metrics/1";

describe("the metric entry page", () => {
  it("loads the entry, its note and its tags", async () => {
    noTagsOrContacts();
    apiClient.metrics.metricEntryLoad.mockResolvedValue({
      metric_entry: { ref_id: "5" },
      contacts: [],
      note: null,
      tags: [],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      metricEntry: { ref_id: "5" },
      contacts: [],
      publishEntity: null,
    });
  });

  it("saves the entry and goes back to the metric", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", collectionTime: "2026-06-15", value: "72" },
      calls: "metrics.metricEntryUpdate",
      with: {
        ref_id: "5",
        collection_time: { should_change: true, value: "2026-06-15" },
        value: { should_change: true, value: 72 },
      },
      to: METRIC,
    });
  });

  it("adds a note to the entry", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "MetricEntry:std:5", content: [] },
      to: PATH,
    });
  });

  it.each([
    ["archive", "metricEntryArchive"],
    ["remove", "metricEntryRemove"],
  ])("does %s and goes back to the metric", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `metrics.${method}`,
      with: { ref_id: "5" },
      to: METRIC,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
