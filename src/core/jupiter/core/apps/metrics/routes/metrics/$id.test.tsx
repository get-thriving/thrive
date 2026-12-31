import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate, MetricEntry } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
} from "#/core/testing/route-cases";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/metrics/routes/metrics/$id";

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["archive", "metricArchive"],
    ["remove", "metricRemove"],
  ])("does %s and goes back to the metrics", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `metrics.${method}`,
      with: { ref_id: "1" },
      to: "/app/workspace/apps/metrics",
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the metric page, shown", () => {
  const PATTERN = "/app/workspace/apps/metrics/:id";
  const OLD = aMetricEntry("e1", {
    collection_time: "2026-06-01" as ADate,
    value: 74,
  });
  const NEW = aMetricEntry("e2", {
    collection_time: "2026-06-08" as ADate,
    value: 72.5,
  });

  function show(
    options: { path?: string; loaded?: object; entries?: MetricEntry[] } = {},
  ) {
    return renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATTERN,
      loaderData: {
        metric: aMetric("1"),
        metricEntries: options.entries ?? [OLD, NEW],
        metricEntryTags: [
          { metric_entry_ref_id: "e1", tags: [aTag("t1", "Morning")] },
        ],
        allTags: [aTag("t1", "Morning")],
        allContacts: [],
        metricEntryContactsByRefId: {},
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Metric:1"),
        ...options.loaded,
      },
    });
  }

  it("lists the entries newest first, with how each moved", async () => {
    show();

    expect(await screen.findByText("⬇ -1.50")).toBeTruthy();
    const entries = screen.getAllByRole("link", { name: /^7\d/u });
    expect(
      entries.map((link) => link.getAttribute("href")?.split("?")[0]),
    ).toEqual([
      "/app/workspace/apps/metrics/1/entries/e2",
      "/app/workspace/apps/metrics/1/entries/e1",
    ]);
    expect(entries[1]).toHaveTextContent("Morning");
  });

  it("keeps the entries with a tag picked", async () => {
    show({ path: `${PATH}?metric[tags]=t1` });

    expect(await screen.findByRole("link", { name: /^74/u })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /^72\.5/u })).toBeNull();
  });

  it("says to add an entry when there are none", async () => {
    show({ entries: [] });

    expect(
      await screen.findByText(
        "There are no metric entries to show. You can create a new metric entry.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find metric #1!",
    error: "There was an error loading metric #1! Please try again!",
  });
});
