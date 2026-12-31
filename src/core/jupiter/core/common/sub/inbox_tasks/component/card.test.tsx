import {
  AccessLevel,
  type ADate,
  type BigPlan,
  type Chore,
  type ChoreStack,
  type Contact,
  Difficulty,
  Eisen,
  type Habit,
  type HabitStack,
  InboxTaskStatus,
  type Metric,
  type TodoTask,
  type UserLight,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { anAccessStatus } from "#/core/common/sub/access/testing/access-routes";
import {
  InboxTaskCard,
  type InboxTaskCardProps,
} from "#/core/common/sub/inbox_tasks/component/card";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const BOB = {
  ref_id: "2",
  name: "Bob",
  email_address: "bob@example.com",
} as UserLight;

const EVERYTHING = {
  showStatus: true,
  showSource: true,
  showEisen: true,
  showDifficulty: true,
  showActionableDate: true,
  showDueDate: true,
  showParent: true,
  showHandleMarkDone: true,
  showHandleMarkNotDone: true,
};

function show(props: Partial<InboxTaskCardProps> = {}) {
  return renderWithProviders(
    <InboxTaskCard
      topLevelInfo={makeTopLevelInfo()}
      showOptions={EVERYTHING}
      inboxTask={anInboxTask("1", {
        name: "Water the plants" as never,
        status: InboxTaskStatus.IN_PROGRESS,
        eisen: Eisen.IMPORTANT,
        difficulty: Difficulty.HARD,
        actionable_date: "2026-06-10" as ADate,
        due_date: "2026-06-15" as ADate,
      })}
      {...props}
    />,
  );
}

function chip(text: string | RegExp): string {
  return screen.getByText(text).closest(".MuiChip-root")!.className;
}

describe("InboxTaskCard", () => {
  it("shows the task, what it is and when it is due", async () => {
    show();

    const link = await screen.findByRole("link", { name: /Water the plants/u });
    expect(link.getAttribute("href")).toBe("/app/workspace/core/inbox-tasks/1");
    expect(screen.getByText(/In Progress/u)).toBeTruthy();
    expect(screen.getByText(/Important/u)).toBeTruthy();
    expect(screen.getByText(/Hard/u)).toBeTruthy();
    expect(screen.getByText(/Actionable from/u)).toBeTruthy();
    // Due today is a warning.
    expect(chip(/Due at/u)).toContain("MuiChip-colorWarning");
    expect(screen.queryByText("Overdue")).toBeNull();
  });

  it("warns more the longer a task is overdue, and not once it is done", async () => {
    const { unmount } = show({
      inboxTask: anInboxTask("1", { due_date: "2026-06-11" as ADate }),
    });
    expect(await screen.findByText("Overdue")).toBeTruthy();
    expect(chip("Overdue")).toContain("MuiChip-colorError");
    expect(chip(/Due at/u)).toContain("MuiChip-colorError");
    unmount();

    const again = show({
      inboxTask: anInboxTask("1", { due_date: "2026-06-13" as ADate }),
    });
    await screen.findByText("Overdue");
    expect(chip("Overdue")).toContain("MuiChip-colorWarning");
    again.unmount();

    show({
      inboxTask: anInboxTask("1", {
        due_date: "2026-06-11" as ADate,
        status: InboxTaskStatus.DONE,
      }),
    });
    await screen.findByText(/Due at/u);
    expect(screen.queryByText("Overdue")).toBeNull();
    expect(chip(/Due at/u)).not.toContain("MuiChip-colorError");
  });

  it("marks a task done or not done", async () => {
    const onMarkDone = vi.fn();
    const onMarkNotDone = vi.fn();
    const { user } = show({ onMarkDone, onMarkNotDone });

    await user.click(await screen.findByRole("button", { name: "Mark done" }));
    await vi.waitFor(() => expect(onMarkDone).toHaveBeenCalledTimes(1));
    await user.click(screen.getByRole("button", { name: "Mark not done" }));
    await vi.waitFor(() => expect(onMarkNotDone).toHaveBeenCalledTimes(1));
    expect(onMarkDone.mock.calls[0][0].ref_id).toBe("1");
  });

  it("does not let an archived task, or one only read, be changed", async () => {
    const { unmount } = show({
      inboxTask: anInboxTask("1", { archived: true }),
    });
    expect(
      await screen.findByRole("button", { name: "Mark done" }),
    ).toBeDisabled();
    unmount();

    show({
      parent: {
        owner: BOB,
        accessStatus: anAccessStatus("1", AccessLevel.READER),
      },
    });
    expect(
      await screen.findByRole("button", { name: "Mark not done" }),
    ).toBeDisabled();
    expect(screen.getByText("From @Bob")).toBeTruthy();
  });

  it("lets only the owner change one that asks for that", async () => {
    show({ parent: { owner: BOB, writeRequiresOwner: true } });

    expect(
      await screen.findByRole("button", { name: "Mark done" }),
    ).toBeDisabled();
  });

  it("shows what the task comes from, for the apps that are on", async () => {
    const parent = {
      bigPlan: { name: "Move house" } as BigPlan,
      todoTask: { name: "Call mom" } as TodoTask,
      habit: { name: "Walk" } as Habit,
      habitStack: { name: "Mornings" } as HabitStack,
      chore: { name: "Laundry" } as Chore,
      choreStack: { name: "Weekend" } as ChoreStack,
      metric: { name: "Weight" } as Metric,
      contact: { name: "Grace" } as Contact,
    };
    const { unmount } = show({ parent });

    for (const name of [
      "Move house",
      "Call mom",
      "Walk",
      "Mornings",
      "Laundry",
      "Weekend",
      "Weight",
      "Grace",
    ]) {
      expect(await screen.findByText(name)).toBeTruthy();
    }
    unmount();

    show({
      parent,
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([
          WorkspaceFeature.BIG_PLANS,
          WorkspaceFeature.HABITS,
          WorkspaceFeature.CHORES,
        ]),
      }),
    });
    await screen.findByText("Call mom");
    for (const name of [
      "Move house",
      "Walk",
      "Mornings",
      "Laundry",
      "Weekend",
    ]) {
      expect(screen.queryByText(name)).toBeNull();
    }
  });

  it("is a plain row of a list when dense", async () => {
    show({
      dense: true,
      inboxTask: anInboxTask("1", {
        name: "Skipped" as never,
        status: InboxTaskStatus.NOT_DONE,
      }),
      parent: { owner: BOB },
    });

    const name = await screen.findByText("Skipped");
    expect(getComputedStyle(name).textDecoration).toContain("line-through");
    expect(screen.getByText("@Bob")).toBeTruthy();
    expect(screen.queryByText("From @Bob")).toBeNull();
  });

  it("leads where it is told, or nowhere", async () => {
    const { unmount } = show({
      linkResolver: (task) => `/somewhere/${task.ref_id}`,
    });
    expect((await screen.findByRole("link")).getAttribute("href")).toBe(
      "/somewhere/1",
    );
    unmount();

    show({ linksEnabled: false });
    await screen.findByText("Water the plants");
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("is picked by a click, and is no link then", async () => {
    const onClick = vi.fn();
    const { user } = show({ allowSelect: true, selected: true, onClick });

    const card = await vi.waitFor(() =>
      document.getElementById("inbox-task-1")!,
    );
    expect(card.hasAttribute("data-strata-selectable")).toBe(true);
    expect(screen.queryByRole("link")).toBeNull();
    await user.click(within(card).getByText("Water the plants"));
    expect(onClick).toHaveBeenCalled();
  });
});
