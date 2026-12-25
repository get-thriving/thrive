import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { aChore, aChoreOf } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/chores/routes/chores/stacks/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/chores/stacks/new";

describe("the new chore stack page", () => {
  it("loads the life plan and the chores to stack", async () => {
    withSummaries();
    apiClient.chores.choreFind.mockResolvedValue({
      entries: [{ chore: { ref_id: "1" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      allChores: [{ ref_id: "1" }],
      rootAspect: null,
    });
  });

  it("makes the stack of the chores picked and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        name: "Saturday",
        period: RecurringTaskPeriod.WEEKLY,
        choreRefIds: " 1, 2,,",
        aspect: "2",
        chapter: "",
        goal: "10",
      },
      calls: "chores.choreStackCreate",
      with: {
        name: "Saturday",
        period: RecurringTaskPeriod.WEEKLY,
        chore_ref_ids: ["1", "2"],
        aspect_ref_id: "2",
        chapter_ref_id: undefined,
        goal_ref_id: "10",
      },
      returns: { new_chore_stack: { ref_id: "s1" } },
      to: "/app/workspace/apps/chores/stacks/s1",
    });
  });

  it("makes an empty stack", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { name: "Saturday", period: RecurringTaskPeriod.WEEKLY },
      calls: "chores.choreStackCreate",
      with: expect.objectContaining({ chore_ref_ids: [] }),
      returns: { new_chore_stack: { ref_id: "s1" } },
      to: "/app/workspace/apps/chores/stacks/s1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.chores.choreStackCreate.mockResolvedValue({
      new_chore_stack: { ref_id: "s1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, {
        intent: CREATE_AND_ANOTHER_INTENT,
        name: "Saturday",
        period: RecurringTaskPeriod.WEEKLY,
      }),
    );

    expect(locationOf(result)).toMatch(/stacks\/new\?/u);
  });
});

describe("the new chore stack page, shown", () => {
  function show(without?: WorkspaceFeature[]) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allChores: [
          aChore("1", "Stretch"),
          aChoreOf("2", "Read", RecurringTaskPeriod.WEEKLY),
        ],
      },
      action: posts.action,
      topLevelInfo:
        without === undefined ? {} : { workspace: aWorkspace(without) },
    });
    return { ...rendered, posts };
  }

  it("posts the stack to make, of a week", async () => {
    const { user, posts } = show();

    await user.type(await screen.findByLabelText("Name"), "Evening");
    await user.click(screen.getByRole("button", { name: "Weekly" }));
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        name: "Evening",
        period: RecurringTaskPeriod.WEEKLY,
        aspect: "1",
      });
  });

  it("asks nothing of the life plan when it is off", async () => {
    const { user, posts } = show([WorkspaceFeature.LIFE_PLAN]);

    await user.click(await screen.findByRole("button", { name: "Create" }));

    await expect.poll(() => posts.last()?.intent).toBe("create");
    expect(posts.last()).not.toHaveProperty("aspect");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the chore stack!",
    error: "There was an error creating the chore stack! Please try again!",
  });
});
