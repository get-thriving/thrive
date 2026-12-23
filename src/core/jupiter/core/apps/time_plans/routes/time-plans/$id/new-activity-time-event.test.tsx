import type {
  ChoreStack,
  HabitStack,
  TimePlanActivity,
} from "@jupiter/webapi-client";
import { render, screen } from "@testing-library/react";
import { SnackbarProvider } from "notistack";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import TimePlanActivityTimeEventNew from "#/core/apps/time_plans/routes/time-plans/$id/new-activity-time-event";
import { TimePlanStoreProvider } from "#/core/apps/time_plans/store/context";
import type { TimePlanEntitySnapshot } from "#/core/apps/time_plans/store/store";
import { Providers } from "#/core/testing/render";

const PLAN = "/app/workspace/apps/time-plans/tp";

function anActivity(target: string): TimePlanActivity {
  return {
    ref_id: "a",
    time_plan_ref_id: "tp",
    archived: false,
    target,
  } as unknown as TimePlanActivity;
}

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

function renderPage(snapshot: TimePlanEntitySnapshot) {
  const Stub = createRoutesStub([
    {
      path: "/app/workspace/apps/time-plans/:id/new-activity-time-event",
      Component: () => (
        <Providers>
          <SnackbarProvider>
            <TimePlanStoreProvider sources={{ plan: snapshot }}>
              <TimePlanActivityTimeEventNew />
            </TimePlanStoreProvider>
          </SnackbarProvider>
        </Providers>
      ),
    },
  ]);
  render(
    <Stub
      initialEntries={[
        `${PLAN}/new-activity-time-event?timePlanActivityRefId=a&date=2026-06-15`,
      ]}
    />,
  );
}

describe("the page that places an activity in the calendar", () => {
  it.each([
    [
      "HabitStack:std:s",
      { habitStacks: [{ ref_id: "s", name: "Morning" } as HabitStack] },
      "Morning",
    ],
    [
      "ChoreStack:std:s",
      { choreStacks: [{ ref_id: "s", name: "Saturday" } as ChoreStack] },
      "Saturday",
    ],
  ])(
    "names the event of a %s activity after the stack",
    (target, rest, name) => {
      renderPage({ activities: [anActivity(target)], ...rest });

      expect(field("name")).toHaveValue(name);
    },
  );

  it("starts on the day asked for", () => {
    renderPage({
      activities: [anActivity("ChoreStack:std:s")],
      choreStacks: [{ ref_id: "s", name: "Saturday" } as ChoreStack],
    });

    expect(field("startDate")).toHaveValue("2026-06-15");
  });

  it("names the duration's box by its label", () => {
    renderPage({
      activities: [anActivity("ChoreStack:std:s")],
      choreStacks: [{ ref_id: "s", name: "Saturday" } as ChoreStack],
    });

    expect(screen.getByLabelText("Duration (Mins)")).toBe(
      field("durationMins"),
    );
  });
});
