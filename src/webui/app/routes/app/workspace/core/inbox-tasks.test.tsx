import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  type ADate,
  type EntityLink,
  InboxTaskStatus,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  CHORE,
  HABIT,
} from "@jupiter/core/common/sub/inbox_tasks/parent-link-namespace";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/core/inbox-tasks";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the inbox", () => {
  it("loads the inbox tasks that are not archived", async () => {
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [{ inbox_task: { ref_id: "t" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/core/inbox-tasks")),
    ).toEqual({
      entries: [{ inbox_task: { ref_id: "t" } }],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false }),
    );
  });
});

const INBOX = "/app/workspace/core/inbox-tasks";
const MOVES = "/app/workspace/core/inbox-tasks/update-status-and-eisen";

const WALK = {
  inbox_task: anInboxTask("1", {
    name: "Walk the dog" as never,
    due_date: "2026-06-15" as ADate,
    owner: `${HABIT}:5` as EntityLink,
  }),
  habit: {
    ref_id: "5",
    name: "Walk",
    gen_params: { period: RecurringTaskPeriod.DAILY },
  },
  owner: { ref_id: "1" },
};
const DISHES = {
  inbox_task: anInboxTask("2", {
    name: "Do the dishes" as never,
    due_date: "2026-06-15" as ADate,
    owner: `${CHORE}:6` as EntityLink,
  }),
  chore: {
    ref_id: "6",
    name: "Dishes",
    gen_params: { period: RecurringTaskPeriod.DAILY },
  },
  owner: { ref_id: "1" },
};
const CALL = {
  inbox_task: anInboxTask("3", { name: "Call mom" as never }),
  todo_task: { ref_id: "3" },
  owner: { ref_id: "1" },
};

function done(refId: string) {
  return {
    inbox_task: anInboxTask(refId, { status: InboxTaskStatus.DONE }),
    todo_task: { ref_id: refId },
    owner: { ref_id: "1" },
  };
}

describe("the inbox, shown", () => {
  function showInbox(
    entries: unknown[],
    options: {
      query?: string;
      phone?: boolean;
      closed?: WorkspaceFeature[];
    } = {},
  ) {
    const moves = recordPosts();
    const rendered = renderRoute(page, {
      path: `${INBOX}${options.query ?? ""}`,
      pattern: INBOX,
      loaderData: { entries },
      phone: options.phone,
      topLevelInfo: { workspace: aWorkspace(options.closed ?? []) },
      routes: [{ path: MOVES, action: moves.action }],
    });
    return { moves, ...rendered };
  }

  it("sorts the tasks into habits, chores and the rest", async () => {
    showInbox([WALK, DISHES, CALL]);

    expect(await screen.findByText("💪 Habits")).toBeTruthy();
    expect(screen.getByText("♻️ Chores")).toBeTruthy();
    expect(screen.getByText("🌍 Other Tasks")).toBeTruthy();
    expect(screen.getByText("Walk the dog")).toBeTruthy();
    expect(screen.getByText("Do the dishes")).toBeTruthy();
    expect(screen.getByText("Call mom")).toBeTruthy();
  });

  it("leaves out the habits and the chores where they are off", async () => {
    showInbox([CALL], {
      closed: [WorkspaceFeature.HABITS, WorkspaceFeature.CHORES],
    });

    expect(await screen.findByText("Call mom")).toBeTruthy();
    expect(screen.queryByText("💪 Habits")).toBeNull();
    expect(screen.queryByText("♻️ Chores")).toBeNull();
  });

  it("offers to make a habit or a chore where there are none", async () => {
    showInbox([CALL]);

    expect(
      await screen.findByRole("link", { name: /New Habit/u }),
    ).toHaveAttribute("href", "/app/workspace/apps/habits/habits/new");
    expect(screen.getByRole("link", { name: /New Chore/u })).toHaveAttribute(
      "href",
      "/app/workspace/apps/chores/chores/new",
    );
  });

  it("marks a task done and not done", async () => {
    const { moves, user } = showInbox([CALL]);

    await user.click(await screen.findByRole("button", { name: "Mark done" }));
    await expect
      .poll(() => moves.last())
      .toEqual({ id: "3", status: InboxTaskStatus.DONE });
  });

  it("marks a task not done", async () => {
    const { moves, user } = showInbox([CALL]);

    await user.click(
      await screen.findByRole("button", { name: "Mark not done" }),
    );
    await expect
      .poll(() => moves.last())
      .toEqual({ id: "3", status: InboxTaskStatus.NOT_DONE });
  });

  it("does not mark someone else's task", async () => {
    const { moves, user } = showInbox([{ ...CALL, owner: { ref_id: "2" } }]);

    const button = screen.queryByRole("button", { name: "Mark done" });
    if (button !== null) {
      await user.click(button);
    }
    expect(await screen.findByText("Call mom")).toBeTruthy();
    expect(moves.all).toEqual([]);
  });

  it("says when there is nothing at all to do", async () => {
    showInbox([]);

    expect(await screen.findByText("You have to start somewhere")).toBeTruthy();
    expect(screen.queryByText("🌍 Other Tasks")).toBeNull();
  });

  it("suggests a GC when many tasks are finished", async () => {
    showInbox(Array.from({ length: 21 }, (_, i) => done(`${10 + i}`)));

    expect(await screen.findByRole("link", { name: "GC" })).toHaveAttribute(
      "href",
      "/app/workspace/tools/gc",
    );
  });

  it("puts the kinds of task in tabs on a phone", async () => {
    const { user } = showInbox([WALK, DISHES, CALL], { phone: true });

    expect(await screen.findByText("Walk the dog")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: /Chores/u }));
    expect(await screen.findByText("Do the dishes")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: /Rest/u }));
    expect(await screen.findByText("Call mom")).toBeTruthy();
  });

  it("opens on the first tab with tasks on a phone", async () => {
    showInbox([CALL], { phone: true });

    expect(await screen.findByText("Call mom")).toBeTruthy();
  });

  it.each([
    ["list", "list"],
    ["kanban by eisen", "kanban-by-eisen"],
    ["kanban", "kanban"],
  ])("shows the tasks as a %s", async (_, view) => {
    showInbox([CALL], { query: `?inbox-tasks%5Bview%5D=${view}` });

    expect(await screen.findByText("Call mom")).toBeTruthy();
  });

  it.each([
    ["kanban by eisen", "kanban-by-eisen"],
    ["kanban", "kanban"],
  ])("shows the tasks as a %s on a phone", async (_, view) => {
    showInbox([CALL], { query: `?inbox-tasks%5Bview%5D=${view}`, phone: true });

    expect(await screen.findAllByRole("tab")).not.toHaveLength(0);
  });

  it("opens the swift view from a link spelled as it once was", async () => {
    showInbox([WALK], { query: "?inbox-tasks%5Bview%5D=siwiftview" });

    expect(await screen.findByText("💪 Habits")).toBeTruthy();
  });

  it("picks the view and how far ahead to look", async () => {
    const { user } = showInbox([CALL]);

    await user.click(await screen.findByRole("combobox", { name: "View" }));
    await user.click(screen.getByRole("option", { name: "List" }));
    await expect.poll(() => screen.queryByText("🌍 Other Tasks")).toBeNull();
    expect(screen.getByText("Call mom")).toBeTruthy();
    await user.click(screen.getByRole("combobox", { name: "Actionable" }));
    await user.click(screen.getByRole("option", { name: "From One Week" }));
    // The compact filter shows only an icon: the menu says what is picked.
    await user.click(screen.getByRole("combobox", { name: "Actionable" }));
    expect(
      await screen.findByRole("option", { name: "From One Week" }),
    ).toHaveAttribute("aria-selected", "true");
  });

  it("opens on the chores on a phone when there are no habits to do", async () => {
    const { user } = showInbox([DISHES], { phone: true });

    expect(await screen.findByText("Do the dishes")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: /Rest/u }));
    expect(
      await screen.findByText(/There are no inbox tasks to show/u),
    ).toBeTruthy();
  });

  it.each(["list", "kanban-by-eisen", "kanban"])(
    "says there is nothing in the %s view",
    async (view) => {
      showInbox([], { query: `?inbox-tasks%5Bview%5D=${view}` });

      expect(
        await screen.findByText(/There are no inbox tasks to show/u),
      ).toBeTruthy();
    },
  );

  itExplainsLoadErrors(page, {
    path: INBOX,
    error: "There was an error loading the inbox tasks! Please try again!",
  });
});
