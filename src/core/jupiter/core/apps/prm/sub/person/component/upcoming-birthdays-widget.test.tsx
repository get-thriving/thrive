import type { ADate, InboxTask, WidgetGeometry } from "@jupiter/webapi-client";
import { InboxTaskStatus, OccasionKind } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { UpcomingBirthdaysWidget } from "#/core/apps/prm/sub/person/component/upcoming-birthdays-widget";
import { anOccasion } from "#/core/apps/prm/testing/prm";
import {
  PERSON_CATCH_UP,
  PERSON_OCCASION,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import type { InboxTaskParent } from "#/core/common/sub/inbox_tasks/root";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function show(
  tasks: InboxTask[],
  kinds: { [refId: string]: OccasionKind } = {},
) {
  const personEntriesByRefId: { [key: string]: InboxTaskParent } = {};
  for (const task of tasks) {
    personEntriesByRefId[task.ref_id] = {
      occasion: anOccasion(task.ref_id, "12 Mar", {
        kind: kinds[task.ref_id] ?? OccasionKind.BIRTHDAY,
      }),
    };
  }
  return renderWithProviders(
    <UpcomingBirthdaysWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      personTasks={{
        personInboxTasks: tasks,
        personEntriesByRefId,
        optimisticUpdates: {},
        onCardMarkDone: vi.fn(),
        onCardMarkNotDone: vi.fn(),
      }}
    />,
  );
}

function occasion(
  refId: string,
  dueDate: string,
  overrides: Partial<InboxTask> = {},
): InboxTask {
  return anInboxTask(refId, {
    owner: `${PERSON_OCCASION}:${refId}` as never,
    name: `Occasion task ${refId}` as never,
    due_date: dueDate as ADate,
    ...overrides,
  });
}

describe("UpcomingBirthdaysWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T09:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("lists the occasions of the next three months that are not done", async () => {
    show([
      occasion("1", "2026-07-01"),
      occasion("2", "2026-11-01"),
      occasion("3", "2026-07-02", { status: InboxTaskStatus.DONE }),
      occasion("4", "2026-07-03", { actionable_date: "2026-08-01" as ADate }),
      anInboxTask("5", {
        owner: `${PERSON_CATCH_UP}:5` as never,
        due_date: "2026-07-01" as ADate,
      }),
    ]);

    expect(await screen.findByText("Upcoming Birthdays")).toBeTruthy();
    expect(screen.getByText("Occasion task 1")).toBeTruthy();
    expect(screen.queryByText("Occasion task 2")).toBeNull();
    expect(screen.queryByText("Occasion task 3")).toBeNull();
    expect(screen.queryByText("Occasion task 4")).toBeNull();
    expect(screen.queryByText("Task 5")).toBeNull();
  });

  it("lists only birthdays, not the other occasions", async () => {
    show(
      [
        occasion("1", "2026-07-01"),
        occasion("2", "2026-07-02"),
        occasion("3", "2026-07-03"),
      ],
      { "2": OccasionKind.ANNIVERSARY, "3": OccasionKind.HOLIDAY },
    );

    expect(await screen.findByText("Occasion task 1")).toBeTruthy();
    expect(screen.queryByText("Occasion task 2")).toBeNull();
    expect(screen.queryByText("Occasion task 3")).toBeNull();
  });

  it("offers to add a person when there is nothing coming up", async () => {
    show([occasion("2", "2026-11-01")]);

    expect(
      (await screen.findByRole("link", { name: /New Person/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/prm/persons/new");
  });
});
