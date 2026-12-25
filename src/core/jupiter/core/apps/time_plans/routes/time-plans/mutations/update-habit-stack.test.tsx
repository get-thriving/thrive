// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-habit-stack";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-habit-stack";

describe("changing a habit stack from a time plan", () => {
  it("saves the stack with its habits and aspect", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          refId: "s",
          name: "Morning",
          habitRefIds: "a, b,",
          aspect: "2",
          goal: "g",
        },
        calls: "habits.habitStackUpdate",
        with: {
          ref_id: "s",
          name: { should_change: true, value: "Morning" },
          habit_ref_ids: { should_change: true, value: ["a", "b"] },
          aspect_ref_id: { should_change: true, value: "2" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: true, value: "g" },
        },
        returns: { updated_habit_stack: { ref_id: "s" }, updated_habits: [] },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_habit_stack: { ref_id: "s" }, updated_habits: [] },
    });
  });

  it("empties the stack and leaves the life plan when they are not sent", async () => {
    await expectPost(action, {
      path: PATH,
      form: { refId: "s", name: "Morning" },
      calls: "habits.habitStackUpdate",
      with: expect.objectContaining({
        habit_ref_ids: { should_change: true, value: [] },
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
      }),
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitStackUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { refId: "s", name: "Morning" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
