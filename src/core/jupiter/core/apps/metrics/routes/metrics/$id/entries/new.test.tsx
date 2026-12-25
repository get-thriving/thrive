import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import * as page from "#/core/apps/metrics/routes/metrics/$id/entries/new";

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      metric: { ref_id: "1" },
    });
  });

  it("adds the entry, its value a number, and opens it", async () => {
    await expectPost(page.action, {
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

    const result = await page.action(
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
      await page.action(
        actionArgs(PATH, { collectionTime: "2026-06-15", value: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the new metric entry page, shown", () => {
  const PATTERN = "/app/workspace/apps/metrics/:id/entries/new";

  it("adds an entry collected today", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { metric: aMetric("1") },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Value"), "71");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        collectionTime: "2026-06-15",
        value: "71",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    error: "There was an error creating the metric entry! Please try again!",
  });
});
