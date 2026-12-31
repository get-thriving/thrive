import {
  type ADate,
  Eisen,
  type InboxTask,
  InboxTaskStatus,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  SmallScreenKanban,
  SmallScreenKanbanByEisen,
} from "#/core/common/sub/inbox_tasks/component/small-screen-kanban";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { ActionableTime } from "#/core/infra/actionable-time";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function props(
  inboxTasks: InboxTask[],
): ComponentProps<typeof SmallScreenKanban> {
  return {
    topLevelInfo: makeTopLevelInfo(),
    inboxTasks,
    optimisticUpdates: {},
    moreInfoByRefId: {},
    actionableTime: ActionableTime.NOW,
    emptyParent: "habits",
    emptyParentLabel: "New Habit",
  };
}

async function waitForShown(ids: string[]) {
  await vi.waitFor(() => expect(shown()).toEqual(ids));
}

function shown(): string[] {
  return Array.from(document.querySelectorAll("[id^='inbox-task-']")).map(
    (card) => card.id,
  );
}

// What is actionable now is by the clock.
beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-06-15T12:00:00Z"));
});

afterEach(() => {
  vi.useRealTimers();
});

describe("SmallScreenKanban", () => {
  it("opens on the first status with tasks in it, and moves between them", async () => {
    const { user } = renderWithProviders(
      <SmallScreenKanban
        {...props([
          anInboxTask("1", { status: InboxTaskStatus.IN_PROGRESS }),
          anInboxTask("2", { status: InboxTaskStatus.IN_PROGRESS }),
          anInboxTask("3", { status: InboxTaskStatus.DONE }),
          anInboxTask("4", {
            status: InboxTaskStatus.IN_PROGRESS,
            archived: true,
          }),
          // Not yet actionable.
          anInboxTask("5", {
            status: InboxTaskStatus.IN_PROGRESS,
            actionable_date: "2026-07-01" as ADate,
          }),
        ])}
      />,
    );

    expect(
      await screen.findByRole("tab", { name: /In Progress/u }),
    ).toHaveAttribute("aria-selected", "true");
    expect(shown()).toEqual(["inbox-task-1", "inbox-task-2"]);

    await user.click(screen.getByRole("tab", { name: /(?<!Not )Done$/u }));
    await waitForShown(["inbox-task-3"]);

    await user.click(screen.getByRole("tab", { name: /Blocked/u }));
    expect(await screen.findByText("You have to start somewhere")).toBeTruthy();
  });

  it("asks for tasks when there are none at all", async () => {
    renderWithProviders(<SmallScreenKanban {...props([])} />);

    expect(
      await screen.findByRole("tab", { name: /Not Started/u }),
    ).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("You have to start somewhere")).toBeTruthy();
  });
});

describe("SmallScreenKanbanByEisen", () => {
  it("splits the board by how important and urgent tasks are", async () => {
    const { user } = renderWithProviders(
      <SmallScreenKanbanByEisen
        {...props([
          anInboxTask("1", { eisen: Eisen.IMPORTANT_AND_URGENT }),
          anInboxTask("2", { eisen: Eisen.REGULAR }),
        ])}
      />,
    );

    await screen.findByText("Task 1");
    expect(shown()).toEqual(["inbox-task-1"]);
    await user.click(screen.getByRole("tab", { name: /Regular/u }));
    await waitForShown(["inbox-task-2"]);
  });
});
