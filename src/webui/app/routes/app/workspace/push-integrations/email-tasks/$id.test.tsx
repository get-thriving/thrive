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
} from "~/routes/app/workspace/push-integrations/email-tasks/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/push-integrations/email-tasks/t";
const PARAMS = { id: "t" };
const FORM = {
  intent: "update",
  fromAddress: "ada@example.com",
  fromName: "Ada",
  toAddress: "bob@example.com",
  subject: "Hi",
  body: "Hello",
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

describe("a push email task", () => {
  it("loads it with its inbox task, archived or not", async () => {
    apiClient.pushIntegrations.emailTaskLoad.mockResolvedValue({
      email_task: { ref_id: "t" },
      inbox_task: { ref_id: "i" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      emailTask: { ref_id: "t" },
      inboxTask: { ref_id: "i" },
    });
    expect(apiClient.pushIntegrations.emailTaskLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it("saves it and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "pushIntegrations.emailTaskUpdate",
      with: {
        ref_id: "t",
        from_address: changed("ada@example.com"),
        from_name: changed("Ada"),
        to_address: changed("bob@example.com"),
        subject: changed("Hi"),
        body: changed("Hello"),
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
      to: "/app/workspace/push-integrations/email-tasks",
    });
  });

  it("clears the generated task's name and dates left blank", async () => {
    apiClient.pushIntegrations.emailTaskUpdate.mockResolvedValue({} as never);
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

    expect(apiClient.pushIntegrations.emailTaskUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        generation_name: changed(undefined),
        generation_actionable_date: changed(undefined),
        generation_due_date: changed(undefined),
      }),
    );
  });

  it.each([
    ["archive", "pushIntegrations.emailTaskArchive"],
    ["remove", "pushIntegrations.emailTaskRemove"],
  ])("does %s and goes back to the list", async (intent, calls) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "t" },
      to: "/app/workspace/push-integrations/email-tasks",
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.pushIntegrations.emailTaskLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
