import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import * as page from "#/core/apps/metrics/routes/metrics/$id/entries/$entryId";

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      metricEntry: { ref_id: "5" },
      contacts: [],
      publishEntity: null,
    });
  });

  it("saves the entry and goes back to the metric", async () => {
    await expectPost(page.action, {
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
    await expectPost(page.action, {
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
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `metrics.${method}`,
      with: { ref_id: "5" },
      to: METRIC,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the metric entry page, shown", () => {
  const PATTERN = "/app/workspace/apps/metrics/:id/entries/:entryId";

  function show(archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        metricEntry: aMetricEntry("5", { archived }),
        note: null,
        tags: [],
        contacts: [],
        allTags: [],
        allContacts: [],
        publishEntity: null,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("adds a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("changes nothing of an archived entry", async () => {
    show(true);

    expect(await screen.findByLabelText("Value")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find entry 5 in metric 1!",
    error: "There was an error loading entry 5 in metric 1! Please try again!",
  });
});
