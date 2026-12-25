import { DragDropContext } from "@hello-pangea/dnd";
import {
  AccessLevel,
  Eisen,
  type EntityLink,
  type InboxTask,
  InboxTaskStatus,
  type UserLight,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { anAccessStatus } from "#/core/common/sub/access/testing/access-routes";
import { InboxTaskKanbanBoard } from "#/core/common/sub/inbox_tasks/component/kanban-board";
import type { InboxTaskParent } from "#/core/common/sub/inbox_tasks/root";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { ActionableTime } from "#/core/infra/actionable-time";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const BOB = { ref_id: "2", name: "Bob" } as UserLight;

const TASKS = [
  anInboxTask("1"),
  anInboxTask("2"),
  anInboxTask("3", { status: InboxTaskStatus.IN_PROGRESS }),
  anInboxTask("4", { status: InboxTaskStatus.DONE, eisen: Eisen.URGENT }),
  anInboxTask("5", { archived: true }),
  // A habit's task keeps the eisen of its habit.
  anInboxTask("6", {
    owner: "Habit:std:6" as EntityLink,
    eisen: Eisen.URGENT,
  }),
];

// What is actionable now is by the clock.
beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-06-15T12:00:00Z"));
});

afterEach(() => {
  vi.useRealTimers();
});

function show(
  props: Partial<ComponentProps<typeof InboxTaskKanbanBoard>> = {},
  moreInfoByRefId: Record<string, InboxTaskParent> = {},
) {
  return renderWithProviders(
    <DragDropContext onDragEnd={() => {}}>
      <InboxTaskKanbanBoard
        topLevelInfo={makeTopLevelInfo()}
        inboxTasks={TASKS}
        optimisticUpdates={{}}
        inboxTasksByRefId={Object.fromEntries(
          TASKS.map((task: InboxTask) => [task.ref_id, task]),
        )}
        moreInfoByRefId={moreInfoByRefId}
        actionableTime={ActionableTime.NOW}
        {...props}
      />
    </DragDropContext>,
  );
}

function column(status: InboxTaskStatus, eisen?: Eisen): HTMLElement {
  return document.querySelector<HTMLElement>(
    `[data-rfd-droppable-id='inbox-tasks-column:${eisen}:${status}']`,
  )!;
}

function cardsIn(status: InboxTaskStatus, eisen?: Eisen): string[] {
  return Array.from(
    column(status, eisen).querySelectorAll("[id^='inbox-task-']"),
  ).map((card) => card.id);
}

function draggable(refId: string): boolean {
  return document
    .querySelector(`[data-rfd-draggable-id='${refId}']`)!
    .hasAttribute("data-rfd-drag-handle-draggable-id");
}

describe("InboxTaskKanbanBoard", () => {
  it("lays the tasks out in a column for each status, with a count", async () => {
    show();

    await screen.findByText("Task 1");
    expect(cardsIn(InboxTaskStatus.NOT_STARTED)).toEqual([
      "inbox-task-1",
      "inbox-task-2",
      "inbox-task-6",
    ]);
    expect(cardsIn(InboxTaskStatus.IN_PROGRESS)).toEqual(["inbox-task-3"]);
    expect(cardsIn(InboxTaskStatus.BLOCKED)).toEqual([]);
    expect(cardsIn(InboxTaskStatus.DONE)).toEqual(["inbox-task-4"]);
    expect(screen.getByText("3 tasks")).toBeTruthy();
    expect(screen.getAllByText("1 task")).toHaveLength(2);
    expect(screen.getAllByText("Urgent")).toHaveLength(2);
  });

  it("keeps to one eisen, which it no longer shows on each card", async () => {
    show({ allowEisen: Eisen.URGENT, groupId: "g" });

    await screen.findByText("Task 4");
    expect(
      document.querySelectorAll("[data-rfd-droppable-id$=':g']"),
    ).toHaveLength(5);
    expect(screen.queryByText("Task 1")).toBeNull();
    expect(screen.getByText("Task 6")).toBeTruthy();
    expect(screen.queryByText("Urgent")).toBeNull();
  });

  it("lets a task be moved only by one who may change it", async () => {
    show(
      {},
      {
        "1": { owner: BOB, writeRequiresOwner: true },
        "2": {
          owner: BOB,
          accessStatus: anAccessStatus("1", AccessLevel.READER),
        },
        "3": {
          owner: BOB,
          accessStatus: anAccessStatus("1", AccessLevel.WRITER),
        },
      },
    );

    await screen.findByText("Task 1");
    expect(draggable("1")).toBe(false);
    expect(draggable("2")).toBe(false);
    expect(draggable("3")).toBe(true);
    expect(draggable("4")).toBe(true);
  });

  it("moves nothing when moves are off", async () => {
    show({ allowMove: false });

    await screen.findByText("Task 1");
    expect(draggable("1")).toBe(false);
  });

  it("shows where a dragged task may go, and where it may not", async () => {
    // Task 6 is a habit's: it keeps its eisen, so it cannot go to Regular.
    const { unmount } = show({
      allowEisen: Eisen.REGULAR,
      draggedInboxTaskId: "6",
    });
    await screen.findByText("Task 1");
    const forbidden = getComputedStyle(
      column(InboxTaskStatus.IN_PROGRESS, Eisen.REGULAR),
    ).backgroundColor;
    unmount();

    show({ allowEisen: Eisen.REGULAR, draggedInboxTaskId: "1" });
    await screen.findByText("Task 1");
    const allowed = getComputedStyle(
      column(InboxTaskStatus.IN_PROGRESS, Eisen.REGULAR),
    ).backgroundColor;

    // Tinted red where it may not go, green where it may.
    expect(forbidden).toMatch(/^rgba\(229, 112, 107, 0\.22\)$/u);
    expect(allowed).not.toBe(forbidden);
    expect(allowed).toMatch(/0\.22\)$/u);
  });
});
