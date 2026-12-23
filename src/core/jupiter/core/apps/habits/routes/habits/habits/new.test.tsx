// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action, loader } from "#/core/apps/habits/routes/habits/habits/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/habits/new";
const FORM = {
  name: "Run",
  period: RecurringTaskPeriod.WEEKLY,
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("the new habit page", () => {
  it("loads the life plan and the stacks", async () => {
    withSummaries([], { root_aspect: { ref_id: "1" } });
    apiClient.habits.habitStackFind.mockResolvedValue({
      entries: [{ habit_stack: { ref_id: "s1" } }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      rootAspect: { ref_id: "1" },
      allStacks: [{ ref_id: "s1" }],
      timePlan: null,
    });
  });

  it("makes the habit and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "habits.habitCreate",
      with: expect.objectContaining({
        name: "Run",
        period: RecurringTaskPeriod.WEEKLY,
      }),
      returns: { new_habit: { ref_id: "1" } },
      to: "/app/workspace/apps/habits/habits/1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.habits.habitCreate.mockResolvedValue({
      new_habit: { ref_id: "1" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/habits\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
