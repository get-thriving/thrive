import type { EntityLink, TimePlanActivity } from "@jupiter/webapi-client";
import {
  InboxTaskStatus,
  TimePlanActivityDoneness,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { aHabit } from "#/core/apps/habits/testing/habit";
import { TimePlanActivityList } from "#/core/apps/time_plans/sub/activity/component/list";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof TimePlanActivityList>;

const TASKS = [
  anInboxTask("8", { name: "Call the bank" as never }),
  anInboxTask("9", { name: "Pay the rent" as never }),
  anInboxTask("81", {
    name: "Meditate on Monday" as never,
    owner: "Habit:std:5" as EntityLink,
  }),
  anInboxTask("82", {
    name: "Meditate on Tuesday" as never,
    owner: "Habit:std:5" as EntityLink,
    status: InboxTaskStatus.DONE,
  }),
];

function at(refId: string, target: string, overrides = {}): TimePlanActivity {
  return anActivity(refId, target, { time_plan_ref_id: "9", ...overrides });
}

const ACTIVITIES = [
  at("21", "InboxTask:std:8"),
  at("22", "InboxTask:std:9", {
    kind: TimePlanActivityKind.MAKE_PROGRESS,
    feasability: TimePlanActivityFeasability.STRETCH,
  }),
  at("23", "Habit:std:5"),
  at("24", "InboxTask:std:81"),
  at("25", "InboxTask:std:82"),
];

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <TimePlanActivityList
      topLevelInfo={makeTopLevelInfo()}
      activities={ACTIVITIES}
      timePlansByRefId={new Map()}
      inboxTasksByRefId={new Map(TASKS.map((task) => [task.ref_id, task]))}
      bigPlansByRefId={new Map()}
      todoTasksByRefId={new Map()}
      habitsByRefId={new Map([["5", aHabit("5", "Meditate")]])}
      choresByRefId={new Map()}
      activityDoneness={{ "21": TimePlanActivityDoneness.DONE }}
      timeEventsByRefId={new Map()}
      fullInfo
      {...overrides}
    />,
  );
}

function names(): string[] {
  return screen
    .getAllByRole("link")
    .map((link) => link.textContent ?? "")
    .filter((text) => text !== "")
    .map((text) => text.replace(/[^A-Za-z ].*$/u, "").trim());
}

describe("TimePlanActivityList", () => {
  it("folds a habit's tasks under the habit, and unfolds them", async () => {
    const { user } = show();

    expect(screen.queryByText("Meditate on Monday")).toBeNull();
    await user.click(screen.getByTitle("Show tasks"));

    expect(screen.getByText("Meditate on Monday")).toBeTruthy();
    expect(screen.getByText("Meditate on Tuesday")).toBeTruthy();
    await user.click(screen.getByTitle("Hide tasks"));
    expect(screen.queryByText("Meditate on Monday")).toBeNull();
  });

  it("keeps only the activities of the kinds, feasibilities and doneness asked for", () => {
    show({
      filterKind: [TimePlanActivityKind.MAKE_PROGRESS],
    });
    expect(screen.getByText("Pay the rent")).toBeTruthy();
    expect(screen.queryByText("Call the bank")).toBeNull();
  });

  it.each([
    [
      { filterFeasability: [TimePlanActivityFeasability.MUST_DO] },
      "Call the bank",
      "Pay the rent",
    ],
    [{ filterDoneness: [true] }, "Call the bank", "Pay the rent"],
    [{ filterDoneness: [false] }, "Pay the rent", "Call the bank"],
  ])("filters by %o", (filter, kept, dropped) => {
    show(filter);

    expect(screen.getByText(kept)).toBeTruthy();
    expect(screen.queryByText(dropped)).toBeNull();
  });

  it("shows a habit's tasks by themselves when the habit is filtered out", () => {
    show({ activities: ACTIVITIES.filter((a) => a.ref_id !== "23") });

    expect(screen.getByText("Meditate on Monday")).toBeTruthy();
    expect(names().length).toBe(4);
  });
});
