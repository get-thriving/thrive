import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  MetricDirection,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/metrics/routes/metrics/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/metrics/new";

describe("the new metric page", () => {
  it("makes a metric collected every week", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        name: "Weight",
        isKey: "on",
        icon: "⚖️",
        metricDirection: MetricDirection.DOWN_IS_GOOD,
        collectionPeriod: RecurringTaskPeriod.WEEKLY,
        collectionEisen: Eisen.IMPORTANT,
        collectionDifficulty: Difficulty.EASY,
        collectionActionableFromDay: "2",
        collectionActionableFromMonth: "",
        collectionDueAtDay: "5",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "metrics.metricCreate",
      with: {
        name: "Weight",
        is_key: true,
        icon: "⚖️",
        metric_direction: MetricDirection.DOWN_IS_GOOD,
        collection_period: RecurringTaskPeriod.WEEKLY,
        collection_eisen: Eisen.IMPORTANT,
        collection_difficulty: Difficulty.EASY,
        collection_actionable_from_day: 2,
        collection_actionable_from_month: undefined,
        collection_due_at_day: 5,
        collection_due_at_month: undefined,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      returns: { new_metric: { ref_id: "1" } },
      to: "/app/workspace/apps/metrics/1",
    });
  });

  it("makes a metric that is not collected, dropping the collection's fields", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        name: "Weight",
        metricDirection: MetricDirection.DOWN_IS_GOOD,
        collectionPeriod: "none",
        collectionEisen: Eisen.IMPORTANT,
        collectionDueAtDay: "5",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "metrics.metricCreate",
      with: expect.objectContaining({
        collection_period: undefined,
        collection_eisen: undefined,
        collection_due_at_day: undefined,
      }),
      returns: { new_metric: { ref_id: "1" } },
      to: "/app/workspace/apps/metrics/1",
    });
  });

  it("goes back to the initiative it was made for, to set its target", async () => {
    await expectPost(page.action, {
      path: `${PATH}?forInitiative=3&initiativeRole=outcome`,
      form: {
        name: "Weight",
        metricDirection: MetricDirection.DOWN_IS_GOOD,
        collectionPeriod: "none",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "metrics.metricCreate",
      with: expect.objectContaining({ name: "Weight" }),
      returns: { new_metric: { ref_id: "7" } },
      to: "/app/workspace/apps/initiatives/3/measures/new?role=outcome&subject=Metric%3Astd%3A7",
    });
  });

  it("comes back to make another", async () => {
    apiClient.metrics.metricCreate.mockResolvedValue({
      new_metric: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, {
        intent: CREATE_AND_ANOTHER_INTENT,
        name: "Weight",
        metricDirection: MetricDirection.UP_IS_GOOD,
        collectionPeriod: "none",
      }),
    );

    expect(locationOf(result)).toMatch(/metrics\/new\?/u);
  });
});

describe("the new metric page, shown", () => {
  function show() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("makes a metric that is not collected", async () => {
    const { user, posts } = show();

    await user.type(await screen.findByLabelText("Name"), "Weight");
    expect(screen.queryByLabelText(/^Due At Day/u)).toBeNull();
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        name: "Weight",
        collectionPeriod: "none",
      });
  });

  it("asks how a metric collected every week is collected", async () => {
    const { user } = show();

    await user.click(await screen.findByLabelText("Collection Period"));
    await user.click(await screen.findByRole("option", { name: "Weekly" }));

    expect(await screen.findByLabelText(/^Due At Day/u)).toBeTruthy();
  });

  it("makes it and starts the next one on ↵, from the name, which has the focus", async () => {
    const { user, posts } = show();

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveFocus();
    await user.type(name, "Weight{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-and-another", name: "Weight" });
    expect(posts.all).toHaveLength(1);
  });

  it("makes it and opens it on ⌘↵", async () => {
    const { user, posts } = show();

    await user.type(await screen.findByLabelText("Name"), "Weight");
    await user.keyboard("{Control>}{Enter}{/Control}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Weight" });
  });

  it("keeps how it is shown and collected under More fields", async () => {
    const { user } = show();

    const more = await screen.findByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: null,
        fieldErrors: { "/collection_period": "Nope" },
      }).action,
    });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the metric! Please try again!",
  });
});
