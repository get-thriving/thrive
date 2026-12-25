import { screen } from "@testing-library/react";
import {
  RecurringTaskPeriod,
  Schedulability,
  InboxTaskStatus,
} from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { UPDATE_STATUS_AND_EISEN_PATH } from "#/core/common/sub/inbox_tasks/use-mark-inbox-task";
import * as page from "#/core/apps/working_mem/routes/working-mem/settings";
import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { locationOf } from "#/core/testing/route-cases";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/working-mem/settings";

describe("the working mem settings", () => {
  it("loads how often the working mem is cleaned up", async () => {
    apiClient.workingMem.workingMemLoadSettings.mockResolvedValue({
      generation_period: RecurringTaskPeriod.WEEKLY,
      cleanup_task_scheduling_params: { schedulability: "x" },
      clean_up_inbox_tasks: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      generationPeriod: RecurringTaskPeriod.WEEKLY,
      cleanupTaskSchedulingParams: { schedulability: "x" },
      cleanUpInboxTasks: [],
    });
  });

  it("saves the period and the scheduling of the clean up", async () => {
    apiClient.workingMem.workingMemUpdateSettings.mockResolvedValue(
      {} as never,
    );

    const result = await page.action(
      actionArgs(PATH, {
        intent: "update",
        generationPeriod: RecurringTaskPeriod.DAILY,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }),
    );

    expect(apiClient.workingMem.workingMemUpdateSettings).toHaveBeenCalledWith(
      expect.objectContaining({
        generation_period: {
          should_change: true,
          value: RecurringTaskPeriod.DAILY,
        },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
      }),
    );
    expect(locationOf(result)).toBe(PATH);
  });

  it("fails the page when the WebAPI fails", async () => {
    apiClient.workingMem.workingMemUpdateSettings.mockRejectedValue(
      makeApiError(500),
    );

    await expect(
      page.action(
        actionArgs(PATH, {
          intent: "update",
          generationPeriod: RecurringTaskPeriod.DAILY,
        }),
      ),
    ).rejects.toMatchObject({ status: 500 });
  });
});

describe("the working mem settings, shown", () => {
  function show() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {
        generationPeriod: RecurringTaskPeriod.WEEKLY,
        cleanupTaskSchedulingParams: {
          schedulability: Schedulability.NOT_SCHEDULABLE,
        },
        cleanUpInboxTasks: [
          anInboxTask("5", { name: "Clean up the working mem" } as never),
        ],
      },
      action: posts.action,
      routes: [{ path: UPDATE_STATUS_AND_EISEN_PATH, action: posts.action }],
    });
    return { ...rendered, posts };
  }

  it("saves how often the working mem is cleaned up", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Daily" }));
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        generationPeriod: RecurringTaskPeriod.DAILY,
      });
  });

  it("marks a clean up task done", async () => {
    const { user, posts } = show();

    expect(await screen.findByText("Clean up the working mem")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ id: "5", status: InboxTaskStatus.DONE });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the working memory settings!",
    error:
      "There was an error loading the working memory settings! Please try again!",
  });
});
