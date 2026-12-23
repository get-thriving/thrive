import type { ADate, EntityLink } from "@jupiter/webapi-client";
import {
  RecurringTaskPeriod,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { aChore } from "#/core/apps/chores/testing/chore";
import { TimePlanTimelineActivityBars } from "#/core/apps/time_plans/sub/activity/component/timeline";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  ACTIVITIES,
  BIG_PLAN_STATS,
  DONENESS,
  PLAN,
  targetMaps,
} from "#/core/apps/time_plans/testing/plan-world";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderWithProviders } from "#/core/testing/render";

type Props = ComponentProps<typeof TimePlanTimelineActivityBars>;

function show(overrides: Partial<Props> = {}) {
  const maps = targetMaps();
  return renderWithProviders(
    <TimePlanTimelineActivityBars
      timePlan={PLAN}
      activities={ACTIVITIES}
      inboxTasksByRefId={maps.targetInboxTasksByRefId}
      bigPlansByRefId={maps.targetBigPlansByRefId}
      bigPlanStatsByRefId={BIG_PLAN_STATS}
      todoTasksByRefId={maps.targetTodoTasksByRefId}
      habitsByRefId={maps.targetHabitsByRefId}
      choresByRefId={maps.targetChoresByRefId}
      activityDoneness={DONENESS}
      timeEventsByRefId={new Map()}
      topLevelToday="2026-06-17"
      {...overrides}
    />,
  );
}

function bars(): HTMLAnchorElement[] {
  return screen.getAllByRole("link") as HTMLAnchorElement[];
}

function percent(value: string): number {
  return parseFloat(value.replace("%", ""));
}

describe("TimePlanTimelineActivityBars", () => {
  it("draws a bar for each activity, by when it starts and then ends, with the habit's tasks in the habit's", () => {
    show();

    expect(bars().map((bar) => bar.textContent)).toEqual([
      "🚧 Move house",
      "Run",
      "🚧 Write the report",
    ]);
    expect(bars()[2].getAttribute("href")).toBe(
      "/app/workspace/apps/time-plans/9/21",
    );
    expect(screen.getByText("2026-06-15")).toBeTruthy();
    expect(screen.getByText("2026-06-21")).toBeTruthy();
  });

  it("puts a bar from the day its target starts to the day it is due", () => {
    show();

    // The week is 6 days long, from Monday the 15th; the report runs from
    // the 16th to the 18th.
    const report = getComputedStyle(bars()[2]);
    expect(percent(report.left)).toBeCloseTo(100 / 6, 3);
    expect(percent(report.width)).toBeCloseTo(200 / 6, 3);
    // A target with no dates is a sliver at the start.
    const move = getComputedStyle(bars()[0]);
    expect(percent(move.left)).toBe(0);
    expect(percent(move.width)).toBeCloseTo(2, 3);
    // A habit spans the plan, its tasks being in it.
    const run = getComputedStyle(bars()[1]);
    expect(percent(run.left)).toBe(0);
    expect(percent(run.width)).toBeCloseTo(100, 3);
  });

  it("names a chore's bar after the chore, over the whole plan", () => {
    const maps = targetMaps();
    show({
      activities: [anActivity("30", "Chore:std:7", { time_plan_ref_id: "9" })],
      choresByRefId: new Map([["7", aChore("7", "Water the plants")]]),
      inboxTasksByRefId: new Map([
        ...maps.targetInboxTasksByRefId,
        [
          "70",
          anInboxTask("70", {
            name: "Water the plants on Friday" as never,
            owner: "Chore:std:7" as EntityLink,
            due_date: "2026-06-19" as ADate,
          }),
        ],
      ]),
    });

    const [bar] = bars();
    expect(bar.textContent).toBe("Water the plants");
    expect(percent(getComputedStyle(bar).width)).toBeCloseTo(100, 3);
  });

  it("shows nothing when no activity is left by the filters", () => {
    const { container } = show({
      filterKind: [TimePlanActivityKind.MAKE_PROGRESS],
    });

    expect(container.textContent).toBe("");
  });

  it("drops the activities that are not done when only the done ones are asked for", () => {
    show({ filterDoneness: [true] });

    // The habit's task is done, and with the habit gone it shows itself.
    expect(bars().map((bar) => bar.textContent)).toEqual(["✅ Run on Tuesday"]);
  });

  it("marks every month that starts in a quarter, the last one too", () => {
    show({
      timePlan: aTimePlan("9", {
        period: RecurringTaskPeriod.QUARTERLY,
        start_date: "2026-04-01" as ADate,
        end_date: "2026-06-30" as ADate,
      }),
    });

    expect(screen.getByText("May")).toBeTruthy();
    expect(screen.getByText("Jun")).toBeTruthy();
    expect(screen.queryByText("Apr")).toBeNull();
  });

  it("marks no months in a week", () => {
    show();

    expect(screen.queryByText("Jun")).toBeNull();
  });
});
