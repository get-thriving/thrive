import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  AccessLevel,
  InboxTaskStatus,
  MetricDirection,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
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
    });
  });

  it("saves the metric, its collection left off", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Weight",
        metricDirection: MetricDirection.DOWN_IS_GOOD,
        collectionPeriod: "none",
        collectionDueAtDay: "5",
      },
      calls: "metrics.metricUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Weight" },
        is_key: { should_change: true, value: false },
        collection_period: { should_change: true, value: null },
        collection_due_at_day: { should_change: true, value: null },
      }),
      to: METRIC,
    });
  });

  it("saves when the metric is collected", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Weight",
        metricDirection: MetricDirection.DOWN_IS_GOOD,
        collectionPeriod: RecurringTaskPeriod.MONTHLY,
        collectionDueAtDay: "5",
        collectionDueAtMonth: "",
      },
      calls: "metrics.metricUpdate",
      with: expect.objectContaining({
        collection_period: {
          should_change: true,
          value: RecurringTaskPeriod.MONTHLY,
        },
        collection_due_at_day: { should_change: true, value: 5 },
        collection_due_at_month: { should_change: true, value: null },
      }),
      to: METRIC,
    });
  });

  it("makes the collection tasks again", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "regen" },
      calls: "metrics.metricRegen",
      with: { ref_id: "1" },
      to: PATH,
    });
  });

  it("adds a note and stays on the details", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Metric:std:1", content: [] },
      to: PATH,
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

  it("saves the metric's name", async () => {
    const { user, posts } = show();

    const name = await screen.findByLabelText("Name");
    await user.clear(name);
    await user.type(name, "Body weight");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "update", name: "Body weight" });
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

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find metric details for #1!",
    error:
      "There was an error loading metric details for #1! Please try again!",
  });
});
