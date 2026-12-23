// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  Schedulability,
} from "@jupiter/webapi-client";

import {
  action,
  loader,
} from "~/routes/app/workspace/push-integrations/slack-tasks/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      slackTask: { ref_id: "t" },
      inboxTask: { ref_id: "i" },
    });
    expect(apiClient.pushIntegrations.slackTaskLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it("saves it and goes back to the list", async () => {
    await expectPost(action, {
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
    await action(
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
    await expectPost(action, {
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
