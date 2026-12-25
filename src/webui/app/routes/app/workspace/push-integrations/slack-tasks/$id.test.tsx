import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  Schedulability,
} from "@jupiter/webapi-client";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  aGenerationExtraInfo,
  aSlackTask,
} from "@jupiter/core/push_integrations/testing/push-task";
import type { ADate } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/push-integrations/slack-tasks/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/push-integrations/slack-tasks/t";
const PARAMS = { id: "t" };
const FORM = {
  intent: "update",
  user: "Ada",
  channel: "general",
  message: "Hello",
  generationName: "Reply",
  generationStatus: InboxTaskStatus.NOT_STARTED,
  generationEisen: Eisen.IMPORTANT,
  generationDifficulty: Difficulty.EASY,
  generationActionableDate: "2026-06-15",
  generationDueDate: "2026-06-20",
  schedulability: Schedulability.SCHEDULABLE,
  schedulingEventDurationMins: "30",
  schedulingEventCount: "1",
};

function changed(value: unknown) {
  return { should_change: true, value };
}

describe("a push slack task", () => {
  it("loads it with its inbox task, archived or not", async () => {
    apiClient.pushIntegrations.slackTaskLoad.mockResolvedValue({
      slack_task: { ref_id: "t" },
      inbox_task: { ref_id: "i" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      slackTask: { ref_id: "t" },
      inboxTask: { ref_id: "i" },
    });
    expect(apiClient.pushIntegrations.slackTaskLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it("saves it and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "pushIntegrations.slackTaskUpdate",
      with: {
        ref_id: "t",
        user: changed("Ada"),
        channel: changed("general"),
        message: changed("Hello"),
        generation_name: changed("Reply"),
        generation_status: changed(InboxTaskStatus.NOT_STARTED),
        generation_eisen: changed(Eisen.IMPORTANT),
        generation_difficulty: changed(Difficulty.EASY),
        generation_actionable_date: changed("2026-06-15"),
        generation_due_date: changed("2026-06-20"),
        schedulability: changed(Schedulability.SCHEDULABLE),
        scheduling_event_duration_mins: changed(30),
        scheduling_event_count: changed(1),
      },
      to: "/app/workspace/push-integrations/slack-tasks",
    });
  });

  it("clears the generated task's name and dates left blank", async () => {
    apiClient.pushIntegrations.slackTaskUpdate.mockResolvedValue({} as never);
    await page.action(
      actionArgs(
        PATH,
        {
          ...FORM,
          generationName: "",
          generationActionableDate: "",
          generationDueDate: "",
        },
        PARAMS,
      ),
    );

    expect(apiClient.pushIntegrations.slackTaskUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        generation_name: changed(undefined),
        generation_actionable_date: changed(undefined),
        generation_due_date: changed(undefined),
      }),
    );
  });

  it.each([
    ["archive", "pushIntegrations.slackTaskArchive"],
    ["remove", "pushIntegrations.slackTaskRemove"],
  ])("does %s and goes back to the list", async (intent, calls) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "t" },
      to: "/app/workspace/push-integrations/slack-tasks",
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.pushIntegrations.slackTaskLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("a push slack task, shown", () => {
  const PATTERN = "/app/workspace/push-integrations/slack-tasks/:id";
  const UPDATE = "/app/workspace/core/inbox-tasks/update-status-and-eisen";

  it("saves what it says and what the task made from it is to be like", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        slackTask: aSlackTask("t", {
          generation_extra_info: aGenerationExtraInfo({
            due_date: "2026-06-20" as ADate,
          }),
        }),
        inboxTask: null,
      },
      action: posts.action,
    });

    expect(await screen.findByLabelText("User")).toHaveValue("ann");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        user: "ann",
        channel: "general",
        generationName: "",
        generationStatus: InboxTaskStatus.NOT_STARTED,
        generationEisen: Eisen.REGULAR,
        generationDifficulty: Difficulty.EASY,
        generationActionableDate: "",
        generationDueDate: "2026-06-20",
      });
  });

  it("marks the task made from it done", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        slackTask: aSlackTask("t", { has_generated_task: true }),
        inboxTask: anInboxTask("9"),
      },
      routes: [{ path: UPDATE, action: posts.action }],
    });

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        id: "9",
        status: InboxTaskStatus.DONE,
      });
  });

  it("locks an archived one", async () => {
    renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        slackTask: aSlackTask("t", { archived: true }),
        inboxTask: null,
      },
    });

    expect(await screen.findByLabelText("User")).toBeDisabled();
    expect(screen.getByLabelText("Generation Name")).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find slack task #t!",
    error: "There was an error loading slack task #t! Please try again!",
  });
});
