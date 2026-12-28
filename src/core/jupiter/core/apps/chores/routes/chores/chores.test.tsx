import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ADate, EntityId, Timestamp } from "@jupiter/webapi-client";
import { InboxTaskStatus, RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import {
  aChore,
  aChoreOf,
  aChoreStack,
  aChoreTask,
} from "#/core/apps/chores/testing/chore";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/chores/routes/chores/chores";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the chores page", () => {
  it("loads the chores, their tasks and the life plan", async () => {
    withSummaries([], { aspects: [{ ref_id: "a" }] });
    noTagsOrContacts();
    apiClient.chores.choreFind.mockResolvedValue({
      entries: [{ chore: { ref_id: "1" } }],
    } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "40" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/chores/chores")),
    ).toEqual({
      chores: [{ chore: { ref_id: "1" } }],
      allAspects: [{ ref_id: "a" }],
      allGoals: [],
      allTags: [],
      allContacts: [],
      choreInboxTasks: [{ inbox_task: { ref_id: "40" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_namespace: ["Chore:std"] }),
    );
  });
});

describe("the chores page, shown", () => {
  const PATH = "/app/workspace/apps/chores/chores";
  const ME = { ref_id: "1", name: "Ada" };
  const LIFE = anAspect("1", "Life", null, ["2"]);
  const HEALTH = anAspect("2", "Health", "1");
  const TIDY = aGoal("g1", "A tidy home", "2");
  const TAG = aTag("t", "Focus");
  const CONTACT = { ref_id: "c", name: "Grace" };
  const STACK = aChoreStack("s", "Sunday", RecurringTaskPeriod.WEEKLY);

  const SWEEP = aChore("h1", "Sweep", {
    aspect_ref_id: "2" as EntityId,
    goal_ref_id: "g1" as EntityId,
  });
  // Edited since its tasks were made.
  const LAUNDRY = aChoreOf("h2", "Laundry", RecurringTaskPeriod.WEEKLY, {
    sync_pending_since: "2026-06-14T09:00:00Z" as Timestamp,
  });
  const TAXES = aChoreOf("h3", "Taxes", RecurringTaskPeriod.YEARLY, {
    aspect_ref_id: "9" as EntityId,
  });

  const ENTRIES = [
    {
      chore: SWEEP,
      aspect: HEALTH,
      goal: TIDY,
      tags: [TAG],
      contacts: [],
      owner: ME,
    },
    {
      chore: LAUNDRY,
      aspect: LIFE,
      stack: STACK,
      tags: [],
      contacts: [],
      owner: ME,
    },
    {
      chore: TAXES,
      aspect: { ref_id: "9", name: "Shared" },
      tags: [],
      contacts: [CONTACT],
      owner: { ref_id: "2", name: "Grace" },
    },
  ];

  function show(
    options: { path?: string; phone?: boolean; chores?: object[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      phone: options.phone,
      loaderData: {
        chores: options.chores ?? ENTRIES,
        allAspects: [LIFE, HEALTH],
        allGoals: [TIDY, aGoal("g2", "A calm garden", "2")],
        allTags: [TAG],
        allContacts: [CONTACT],
        choreInboxTasks: [
          {
            inbox_task: aChoreTask("7", { due_date: "2026-06-15" as ADate }),
            chore: aChore("h9", "Dust"),
            owner: ME,
          },
        ],
      },
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("groups the chores by aspect and goal, a column a period", async () => {
    show();

    expect(await screen.findByText("🎯 A tidy home")).toBeTruthy();
    expect(screen.queryByText("🎯 A calm garden")).toBeNull();
    expect(screen.getAllByText("🚫 No Goal").length).toBeGreaterThan(0);
    expect(screen.getByText("Shared")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Sunday/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/stacks/s");
    expect(screen.getByText("From @Grace")).toBeTruthy();
    expect(screen.getByText("Task 7")).toBeTruthy();
  });

  it("marks the chores edited since their tasks were made", async () => {
    show();

    await screen.findByText("🎯 A tidy home");
    expect(
      [...document.querySelectorAll("[data-chore-sync-pending]")].map((chip) =>
        chip.getAttribute("data-chore-sync-pending"),
      ),
    ).toEqual(["h2"]);
  });

  it("shows the goals with no chores too, when asked", async () => {
    show({ path: `${PATH}?chores[group-visibility]=show-all` });

    expect(await screen.findByText("🎯 A calm garden")).toBeTruthy();
    expect(screen.getAllByText("No chores.").length).toBeGreaterThan(0);
  });

  it.each([
    ["by-aspect", "by-period", false],
    ["by-aspect", "list", false],
    ["by-aspect-and-goal", "by-period", true],
    ["by-aspect-and-goal", "list", true],
    ["flat", "by-period", false],
    ["flat", "list", false],
  ])(
    "lays the chores out %s, %s",
    async (grouping, periodBreakdown, byGoal) => {
      show({
        path: `${PATH}?chores[grouping]=${grouping}&chores[period-breakdown]=${periodBreakdown}&chores[group-visibility]=show-all`,
      });

      expect(await screen.findByText("Sweep")).toBeTruthy();
      expect(screen.getByText("Laundry")).toBeTruthy();
      expect(screen.queryAllByText("🚫 No Goal").length > 0).toBe(byGoal);
      expect(screen.queryAllByText("Quarterly").length > 0).toBe(
        periodBreakdown === "by-period",
      );
    },
  );

  it.each([
    ["tags", "t", "Sweep", "Laundry"],
    ["contacts", "c", "Taxes", "Sweep"],
  ])(
    "shows only the chores with the %s picked",
    async (filter, refId, shown, hidden) => {
      show({ path: `${PATH}?chores[${filter}]=${refId}` });

      expect(await screen.findByText(shown)).toBeTruthy();
      expect(screen.queryByText(hidden)).toBeNull();
    },
  );

  it("marks a task done", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ id: "7", status: InboxTaskStatus.DONE });
  });

  it("says to make one when there are none", async () => {
    show({ chores: [] });

    expect(
      await screen.findByText(
        "There are no chores to show. You can create a new chore.",
      ),
    ).toBeTruthy();
  });

  it("shows the chores and the tasks in tabs on a phone", async () => {
    const { user } = show({ phone: true });

    expect(await screen.findByText("Sweep")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: "Tasks" }));
    expect(await screen.findByText("Task 7")).toBeTruthy();
  });

  it("says to make one on a phone when there are none", async () => {
    show({ phone: true, chores: [] });

    expect(
      await screen.findByText(
        "There are no chores to show. You can create a new chore.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the chores! Please try again!",
  });
});
