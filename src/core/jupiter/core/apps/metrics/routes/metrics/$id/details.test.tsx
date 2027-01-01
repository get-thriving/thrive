import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  AccessLevel,
  InboxTaskStatus,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  aWeightEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/metrics/routes/metrics/$id/details";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/metrics/1/details";
const PARAMS = { id: "1" };
const METRIC = "/app/workspace/apps/metrics/1";

describe("the metric details", () => {
  it("loads the metric and the page of its collection tasks asked for", async () => {
    withSummaries();
    apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
      entries: [{ initiative: { ref_id: "4" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.metrics.metricLoad.mockResolvedValue({
      metric: { ref_id: "1" },
      collection_tasks: [],
      collection_tasks_total_cnt: 30,
      collection_tasks_page_size: 10,
    } as never);

    const data = await page.loader(
      loaderArgs(`${PATH}?collectionTasksRetrieveOffset=10`, PARAMS),
    );

    expect(apiClient.metrics.metricLoad).toHaveBeenCalledWith(
      expect.objectContaining({
        ref_id: "1",
        collection_task_retrieve_offset: 10,
      }),
    );
    expect(data).toMatchObject({
      collectionTasksTotalCnt: 30,
      collectionTasksPageSize: 10,
      accessStatus: null,
      initiatives: [{ initiative: { ref_id: "4" } }],
    });
    expect(
      apiClient.initiatives.initiativeMeasureFindForSubject,
    ).toHaveBeenCalledWith({ subject: "Metric:std:1" });
  });

  it("saves one row, changing only its fields, and stays on the details", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "name", name: "Body weight" },
      calls: "metrics.metricUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Body weight" },
        is_key: { should_change: false },
        collection_period: { should_change: false },
      }),
      to: null,
    });
  });

  it("starts collecting on a new period, its window cleared", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "row",
        row: "collection",
        collectionPeriod: RecurringTaskPeriod.WEEKLY,
      },
      calls: "metrics.metricUpdate",
      with: expect.objectContaining({
        collection_period: {
          should_change: true,
          value: RecurringTaskPeriod.WEEKLY,
        },
        collection_due_at_day: { should_change: true, value: null },
        collection_eisen: { should_change: false },
      }),
      to: null,
    });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.metrics.metricUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("syncs the collection tasks and stays", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "gen" },
      calls: "metrics.metricRegen",
      with: { ref_id: "1" },
      to: null,
    });
  });

  it("puts the metric back as its tasks have it", async () => {
    apiClient.metrics.metricLoad.mockResolvedValue({
      metric: aMetric("1", {
        name: "Body weight" as never,
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
      }),
    } as never);
    apiClient.metrics.metricUpdate.mockResolvedValue({} as never);

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "put-back" },
      calls: "metrics.metricUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Body weight" },
        collection_period: { should_change: true, value: null },
      }),
      to: null,
    });
  });

  it("adds a note and stays on the details", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Metric:std:1", content: [] },
      to: null,
    });
  });

  it("archives the metric and goes to it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "metrics.metricArchive",
      with: { ref_id: "1" },
      to: METRIC,
    });
  });

  it("removes the metric and goes back to the metrics", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "metrics.metricRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/apps/metrics",
    });
  });
});

describe("the metric details, shown", () => {
  const PATTERN = "/app/workspace/apps/metrics/:id/details";

  function show(loaded: object = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        metric: aMetric("1"),
        initiatives: [
          {
            initiative: anInitiative("1", "Year of health"),
            measure: aWeightEntry(),
          },
        ],
        note: null,
        tags: [],
        collectionTasks: [anInboxTask("5", { name: "Weigh in" } as never)],
        collectionTasksTotalCnt: 1,
        collectionTasksPageSize: 10,
        allTags: [],
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Metric:1"),
        ...loaded,
      },
      action: posts.action,
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  it("saves the name as its row alone, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Body weight{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Body weight" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("says what a sync would change, once the metric has moved on", async () => {
    show({
      metric: aMetric("1", {
        collection_params: {
          period: RecurringTaskPeriod.WEEKLY,
        } as never,
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
        synced: {
          name: "Weight" as never,
          collection_params: null,
          synced_time: "2026-06-01T09:00:00Z" as never,
        },
      }),
    });

    expect(await screen.findByText(/Weekly · not synced/u)).toBeTruthy();
    expect(document.querySelector("#metric-sync-now")).toBeTruthy();
    expect(screen.getByText("Collected")).toBeTruthy();
  });

  it("adds a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("marks a collection task done", async () => {
    const { user, posts } = show();

    expect(await screen.findByText("Weigh in")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ id: "5", status: InboxTaskStatus.DONE });
  });

  it("changes nothing for a reader", async () => {
    show({ accessStatus: anAccessStatus("Metric:1", AccessLevel.READER) });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("says which initiatives it is in, and can go in another", async () => {
    show();

    const row = await screen.findByRole("link", { name: /Year of health/u });
    expect(row).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
    expect(row).toHaveTextContent("On track");
    expect(
      screen
        .getByRole("link", { name: "Add To Initiative" })
        .getAttribute("href"),
    ).toMatch("/app/workspace/apps/initiatives/add?subject=");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find metric details for #1!",
    error:
      "There was an error loading metric details for #1! Please try again!",
  });
});

describe("the metric details' revalidation", () => {
  const after = (form: Record<string, string>) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: {},
      nextParams: {},
      formMethod: "POST",
      formAction: PATH,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("loads it again after a row its tasks copy, for the Sync section", () => {
    expect(after({ intent: "row", row: "collection" })).toBe(true);
  });

  it("does not after another row, as the row shows it", () => {
    expect(after({ intent: "row", row: "direction" })).toBe(false);
  });
});
