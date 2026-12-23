// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action, loader } from "#/core/apps/habits/routes/habits/stacks/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/stacks/new";

describe("the new habit stack page", () => {
  it("loads the life plan and the habits to stack", async () => {
    withSummaries();
    apiClient.habits.habitFind.mockResolvedValue({
      entries: [{ habit: { ref_id: "1" } }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      allHabits: [{ ref_id: "1" }],
      rootAspect: null,
    });
  });

  it("makes the stack of the habits picked and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        name: "Morning",
        period: RecurringTaskPeriod.WEEKLY,
        habitRefIds: " 1, 2,,",
        aspect: "2",
        chapter: "",
        goal: "10",
      },
      calls: "habits.habitStackCreate",
      with: {
        name: "Morning",
        period: RecurringTaskPeriod.WEEKLY,
        habit_ref_ids: ["1", "2"],
        aspect_ref_id: "2",
        chapter_ref_id: undefined,
        goal_ref_id: "10",
      },
      returns: { new_habit_stack: { ref_id: "s1" } },
      to: "/app/workspace/apps/habits/stacks/s1",
    });
  });

  it("makes an empty stack", async () => {
    await expectPost(action, {
      path: PATH,
      form: { name: "Morning", period: RecurringTaskPeriod.WEEKLY },
      calls: "habits.habitStackCreate",
      with: expect.objectContaining({ habit_ref_ids: [] }),
      returns: { new_habit_stack: { ref_id: "s1" } },
      to: "/app/workspace/apps/habits/stacks/s1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.habits.habitStackCreate.mockResolvedValue({
      new_habit_stack: { ref_id: "s1" },
    } as never);

    const result = await action(
      actionArgs(PATH, {
        intent: CREATE_AND_ANOTHER_INTENT,
        name: "Morning",
        period: RecurringTaskPeriod.WEEKLY,
      }),
    );

    expect(locationOf(result)).toMatch(/stacks\/new\?/u);
  });
});
