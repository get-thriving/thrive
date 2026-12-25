import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it, vi } from "vitest";

import { UpcomingCatchUpsWidget } from "#/core/apps/prm/sub/person/component/upcoming-catch-ups-widget";
import {
  PERSON_CATCH_UP,
  PERSON_OCCASION,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function show(tasks: InboxTask[]) {
  return renderWithProviders(
    <UpcomingCatchUpsWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      personTasks={{
        personInboxTasks: tasks,
        personEntriesByRefId: {},
        optimisticUpdates: {},
        onCardMarkDone: vi.fn(),
        onCardMarkNotDone: vi.fn(),
      }}
    />,
  );
}

function catchUp(
  refId: string,
  dueDate: string,
  overrides: Partial<InboxTask> = {},
): InboxTask {
  return anInboxTask(refId, {
    owner: `${PERSON_CATCH_UP}:${refId}` as never,
    name: `Catch up ${refId}` as never,
    due_date: dueDate as ADate,
    ...overrides,
  });
}

describe("UpcomingCatchUpsWidget", () => {
  it("lists the catch ups of the next month that are not done", async () => {
    show([
      catchUp("1", "2026-07-01"),
      catchUp("2", "2026-08-01"),
      catchUp("3", "2026-06-20", { status: InboxTaskStatus.DONE }),
      anInboxTask("4", {
        owner: `${PERSON_OCCASION}:4` as never,
        due_date: "2026-07-01" as ADate,
      }),
    ]);

    expect(await screen.findByText("Upcoming Catch Ups")).toBeTruthy();
    expect(screen.getByText("Catch up 1")).toBeTruthy();
    expect(screen.queryByText("Catch up 2")).toBeNull();
    expect(screen.queryByText("Catch up 3")).toBeNull();
    expect(screen.queryByText("Task 4")).toBeNull();
  });

  it("offers to add a person when there is nothing coming up", async () => {
    show([]);

    expect(
      await screen.findByRole("link", { name: /New Person/u }),
    ).toBeTruthy();
  });
});
