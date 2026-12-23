// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-chore-stack";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-chore-stack";

describe("changing a chore stack from a time plan", () => {
  it("saves the stack with its chores and aspect", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          refId: "s",
          name: "Morning",
          choreRefIds: "a, b,",
          aspect: "2",
          goal: "g",
        },
        calls: "chores.choreStackUpdate",
        with: {
          ref_id: "s",
          name: { should_change: true, value: "Morning" },
          chore_ref_ids: { should_change: true, value: ["a", "b"] },
          aspect_ref_id: { should_change: true, value: "2" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: true, value: "g" },
        },
        returns: { updated_chore_stack: { ref_id: "s" }, updated_chores: [] },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_chore_stack: { ref_id: "s" }, updated_chores: [] },
    });
  });

  it("empties the stack and leaves the life plan when they are not sent", async () => {
    await expectPost(action, {
      path: PATH,
      form: { refId: "s", name: "Morning" },
      calls: "chores.choreStackUpdate",
      with: expect.objectContaining({
        chore_ref_ids: { should_change: true, value: [] },
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
      }),
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.chores.choreStackUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { refId: "s", name: "Morning" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
