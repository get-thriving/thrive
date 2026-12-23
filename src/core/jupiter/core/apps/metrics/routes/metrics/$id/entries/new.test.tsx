// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import {
  action,
  loader,
} from "#/core/apps/metrics/routes/metrics/$id/entries/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/metrics/1/entries/new";
const PARAMS = { id: "1" };

describe("the new metric entry page", () => {
  it("loads the metric the entry goes in", async () => {
    apiClient.metrics.metricLoad.mockResolvedValue({
      metric: { ref_id: "1" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      metric: { ref_id: "1" },
    });
  });

  it("adds the entry, its value a number, and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { collectionTime: "2026-06-15", value: "72.5" },
      calls: "metrics.metricEntryCreate",
      with: {
        metric_ref_id: "1",
        collection_time: "2026-06-15",
        value: 72.5,
      },
      returns: { new_metric_entry: { ref_id: "5" } },
      to: "/app/workspace/apps/metrics/1/entries/5",
    });
  });

  it("comes back to add another", async () => {
    apiClient.metrics.metricEntryCreate.mockResolvedValue({
      new_metric_entry: { ref_id: "5" },
    } as never);

    const result = await action(
      actionArgs(
        PATH,
        {
          intent: CREATE_AND_ANOTHER_INTENT,
          collectionTime: "2026-06-15",
          value: "1",
        },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toMatch(/entries\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.metrics.metricEntryCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("value", "Not a number")),
    );

    expect(
      await action(
        actionArgs(PATH, { collectionTime: "2026-06-15", value: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
