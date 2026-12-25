// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-chore";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-chore";

const FORM = {
  refId: "c",
  name: "Sweep",
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("changing a chore from a time plan", () => {
  it("saves the chore with its schedule", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          ...FORM,
          aspect: "2",
          goal: "g",
          stack: "s",
          isKey: "on",
          actionableFromDay: "2",
          dueAtDay: "5",
          skipRule: "even",
          mustDo: "on",
          startAtDate: "2026-06-01",
          endAtDate: "2026-12-31",
        },
        calls: "chores.choreUpdate",
        with: {
          ref_id: "c",
          name: { should_change: true, value: "Sweep" },
          aspect_ref_id: { should_change: true, value: "2" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: true, value: "g" },
          stack_ref_id: { should_change: true, value: "s" },
          is_key: { should_change: true, value: true },
          eisen: { should_change: true, value: Eisen.REGULAR },
          difficulty: { should_change: true, value: Difficulty.EASY },
          actionable_from_day: { should_change: true, value: 2 },
          actionable_from_month: { should_change: true, value: null },
          due_at_day: { should_change: true, value: 5 },
          due_at_month: { should_change: true, value: null },
          must_do: { should_change: true, value: true },
          suspended: { should_change: true, value: false },
          skip_rule: { should_change: true, value: "even" },
          start_at_date: { should_change: true, value: "2026-06-01" },
          end_at_date: { should_change: true, value: "2026-12-31" },
          schedulability: { should_change: false },
          scheduling_event_duration_mins: { should_change: false },
          scheduling_event_count: { should_change: false },
        },
        returns: { updated_chore: { ref_id: "c" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_chore: { ref_id: "c" } },
    });
  });

  it("keeps the start date and clears the rest when they are not sent", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "chores.choreUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
        stack_ref_id: { should_change: true, value: null },
        skip_rule: { should_change: true, value: null },
        start_at_date: { should_change: false },
        end_at_date: { should_change: true, value: null },
      }),
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.chores.choreUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
