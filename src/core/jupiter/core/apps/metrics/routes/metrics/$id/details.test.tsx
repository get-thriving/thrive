// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { MetricDirection, RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/metrics/routes/metrics/$id/details";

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

    const data = await loader(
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
    await expectPost(action, {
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
        collection_period: { should_change: true, value: undefined },
        collection_due_at_day: { should_change: true, value: undefined },
      }),
      to: METRIC,
    });
  });

  it("saves when the metric is collected", async () => {
    await expectPost(action, {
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
        collection_due_at_month: { should_change: true, value: undefined },
      }),
      to: METRIC,
    });
  });

  it("makes the collection tasks again", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "regen" },
      calls: "metrics.metricRegen",
      with: { ref_id: "1" },
      to: PATH,
    });
  });

  it("adds a note and stays on the details", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Metric:std:1", content: [] },
      to: PATH,
    });
  });

  it("archives the metric and goes to it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "metrics.metricArchive",
      with: { ref_id: "1" },
      to: METRIC,
    });
  });

  it("removes the metric and goes back to the metrics", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "metrics.metricRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/apps/metrics",
    });
  });
});
