import type { WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { TimePlanViewWidget } from "#/core/apps/time_plans/component/widget";
import {
  ACTIVITIES,
  DONENESS,
  PLAN,
  TARGETS,
} from "#/core/apps/time_plans/testing/plan-world";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const WEEK = {
  timePlan: PLAN,
  activities: ACTIVITIES,
  targetInboxTasks: TARGETS.inboxTasks,
  targetBigPlans: TARGETS.bigPlans,
  targetTodoTasks: TARGETS.todoTasks,
  targetHabits: TARGETS.habits,
  targetChores: [],
  activityDoneness: DONENESS,
};

function show(timePlans: object) {
  return renderWithProviders(
    <TimePlanViewWidget
      rightNow={DateTime.fromISO("2026-06-17T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      timePlans={timePlans as never}
    />,
  );
}

describe("TimePlanViewWidget", () => {
  it("asks for a plan when there is none for today or the week", () => {
    show({});

    expect(screen.getByText("You Have To Start Somewhere")).toBeTruthy();
    expect(screen.getByText(/There are no time plans to show/u)).toBeTruthy();
  });

  it("lists the week's plan by feasibility", () => {
    show({ timePlanForWeek: WEEK });

    expect(screen.getByText("Must Do")).toBeTruthy();
    expect(screen.getByText("Write the report")).toBeTruthy();
    expect(screen.getByText("Stretch")).toBeTruthy();
    expect(screen.getByText("Move house")).toBeTruthy();
  });

  it("asks for activities in a plan with none, from the tasks of its period", () => {
    show({
      timePlanForToday: {
        ...WEEK,
        timePlan: aTimePlan("7"),
        activities: [],
      },
    });

    expect(screen.getByText(/There are no activities to show/u)).toBeTruthy();
  });
});
