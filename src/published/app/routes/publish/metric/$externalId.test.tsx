import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aMetric } from "@jupiter/core/apps/metrics/testing/metric";
import { aMetricEntry } from "@jupiter/core/apps/metrics/testing/metric-entry";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";

import * as page from "~/routes/publish/metric/$externalId";
import {
  itIsAPublishedPage,
  renderPublishedPage,
} from "~/testing/published-page";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const work = { ref_id: "t1", name: "work" };
const home = { ref_id: "t2", name: "home" };
const ada = { ref_id: "c1", name: "Ada" };
const bob = { ref_id: "c2", name: "Bob" };

function load() {
  return loader(loaderArgs("/publish/metric/ext", { externalId: "ext" }));
}

describe("the published metric", () => {
  it("loads the entries with their tags and contacts, each tag and contact once", async () => {
    apiClient.metrics.metricLoadPublic.mockResolvedValue({
      metric: { name: "Weight", last_modified_time: "2026-06-15T09:00:00Z" },
      metric_entries: [{ ref_id: "e1" }, { ref_id: "e2" }],
      metric_entry_tags: [
        { metric_entry_ref_id: "e1", tags: [work, home] },
        { metric_entry_ref_id: "e2", tags: [work] },
      ],
      metric_entry_contacts: { e1: [ada], e2: [ada, bob] },
    } as never);

    const result = await load();

    expect(apiClient.metrics.metricLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
      include_entry_tags_and_contacts: true,
    });
    expect(result).toMatchObject({
      externalId: "ext",
      tagsByMetricEntryRefId: { e1: [work, home], e2: [work] },
      metricEntryContactsByRefId: { e1: [ada], e2: [ada, bob] },
      allEntryTags: [work, home],
      allContacts: [ada, bob],
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Weight",
      summary: "2 entries",
      ogType: "website",
    });
  });

  it("has no contacts when no entry names any", async () => {
    apiClient.metrics.metricLoadPublic.mockResolvedValue({
      metric: { name: "Weight", last_modified_time: "2026-06-15T09:00:00Z" },
      metric_entries: [],
      metric_entry_tags: [],
    } as never);

    expect(await load()).toMatchObject({
      metricEntryContactsByRefId: {},
      allContacts: [],
      allEntryTags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.metrics.metricLoadPublic.mockRejectedValue(makeApiError(404));

    await expect(load()).rejects.toMatchObject({ status: 404 });
  });
});

describe("the published metric, shown", () => {
  const SHOWN = {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.METRIC,
    loaderData: {
      externalId: "ext",
      metric: aMetric("1"),
      metricEntries: [
        aMetricEntry("e1", { collection_time: "2026-06-12" as never }),
        aMetricEntry("e2", {
          collection_time: "2026-06-10" as never,
          value: 74,
        }),
      ],
      tagsByMetricEntryRefId: { e1: [work] },
      metricEntryContactsByRefId: { e2: [ada] },
      allEntryTags: [work],
      allContacts: [ada],
    },
    shows: "72.5 at 2026-06-12",
    notFound: "Could not find published metric ext!",
    error: "There was an error loading published metric ext! Please try again!",
  };

  itIsAPublishedPage(page, SHOWN);

  it("links each entry to its own page in the metric, newest first", async () => {
    renderPublishedPage(page, SHOWN);

    const links = await screen.findAllByRole("link", { name: /at 2026/u });
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/metric/ext/e1",
      "/metric/ext/e2",
    ]);
    expect(links[1]).toHaveTextContent("Ada");
  });

  it("shows only the entries with the tags picked", async () => {
    renderPublishedPage(page, {
      ...SHOWN,
      path: "/publish/ext?published-metric[tags]=t1",
    });

    expect(await screen.findByText(/72\.5 at 2026-06-12/u)).toBeTruthy();
    expect(screen.queryByText(/74 at 2026-06-10/u)).toBeNull();
  });

  it("says so when no entry has the contacts picked", async () => {
    renderPublishedPage(page, {
      ...SHOWN,
      path: "/publish/ext?published-metric[contacts]=c2",
    });

    expect(await screen.findByText("Nothing To Show")).toBeTruthy();
  });
});
