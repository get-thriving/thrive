// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  HabitRepeatsStrategy,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-habit";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-habit";

const FORM = {
  refId: "h",
  name: "Run",
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("changing a habit from a time plan", () => {
  it("saves the habit with its schedule and repeats", async () => {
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
          suspended: "on",
          repeatsStrategy: HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
          repeatsInPeriodCount: "3",
        },
        calls: "habits.habitUpdate",
        with: expect.objectContaining({
          ref_id: "h",
          name: { should_change: true, value: "Run" },
          aspect_ref_id: { should_change: true, value: "2" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: true, value: "g" },
          stack_ref_id: { should_change: true, value: "s" },
          suspended: { should_change: true, value: true },
          skip_rule: { should_change: true, value: "even" },
          repeats_strategy: {
            should_change: true,
            value: HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
          },
          repeats_in_period_count: { should_change: true, value: 3 },
        }),
        returns: { updated_habit: { ref_id: "h" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_habit: { ref_id: "h" } },
    });
  });

  it.each([undefined, "none"])(
    "has the habit not repeat with the strategy %s",
    async (repeatsStrategy) => {
      await expectPost(action, {
        path: PATH,
        form:
          repeatsStrategy === undefined ? FORM : { ...FORM, repeatsStrategy },
        calls: "habits.habitUpdate",
        with: expect.objectContaining({
          aspect_ref_id: { should_change: false },
          chapter_ref_id: { should_change: false },
          goal_ref_id: { should_change: false },
          repeats_strategy: { should_change: true, value: null },
          repeats_in_period_count: { should_change: true, value: null },
        }),
        to: null,
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
