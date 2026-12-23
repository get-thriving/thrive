// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  Schedulability,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-todo-task";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-todo-task";

const FORM = {
  refId: "t",
  name: "Write",
  status: InboxTaskStatus.IN_PROGRESS,
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.MEDIUM,
};

describe("changing a todo from a time plan", () => {
  it("saves the todo with its aspect and dates", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          ...FORM,
          aspect: "2",
          goal: "g",
          actionableDate: "2026-06-01",
          dueDate: "2026-07-01",
          schedulability: Schedulability.NOT_SCHEDULABLE,
        },
        calls: "todo.todoTaskUpdate",
        with: {
          ref_id: "t",
          name: { should_change: true, value: "Write" },
          status: { should_change: true, value: InboxTaskStatus.IN_PROGRESS },
          aspect_ref_id: { should_change: true, value: "2" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: true, value: "g" },
          is_key: { should_change: true, value: false },
          eisen: { should_change: true, value: Eisen.IMPORTANT },
          difficulty: { should_change: true, value: Difficulty.MEDIUM },
          actionable_date: { should_change: true, value: "2026-06-01" },
          due_date: { should_change: true, value: "2026-07-01" },
          schedulability: {
            should_change: true,
            value: Schedulability.NOT_SCHEDULABLE,
          },
          scheduling_event_duration_mins: { should_change: true, value: null },
          scheduling_event_count: { should_change: true, value: null },
        },
        returns: {
          updated_todo_task: { ref_id: "t" },
          updated_inbox_task: { ref_id: "i" },
        },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        updated_todo_task: { ref_id: "t" },
        updated_inbox_task: { ref_id: "i" },
      },
    });
  });

  it("leaves the life plan alone when it is not sent", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "todo.todoTaskUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
        actionable_date: { should_change: true, value: null },
      }),
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.todo.todoTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
