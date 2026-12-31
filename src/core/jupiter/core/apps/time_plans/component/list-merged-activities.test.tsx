import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanListMergedActivities } from "#/core/apps/time_plans/component/list-merged-activities";
import {
  BIG_PLAN_STATS,
  DONENESS,
  MUST_DO,
  NICE_TO_HAVE,
  STRETCH,
  targetMaps,
} from "#/core/apps/time_plans/testing/plan-world";
import { renderWithProviders } from "#/core/testing/render";

function show(overrides = {}) {
  return renderWithProviders(
    <TimePlanListMergedActivities
      mustDoActivities={MUST_DO}
      niceToHaveActivities={NICE_TO_HAVE}
      stretchActivities={STRETCH}
      {...targetMaps()}
      bigPlanStatsByRefId={BIG_PLAN_STATS}
      activityDoneness={DONENESS}
      timeEventsByRefId={new Map()}
      selectedKinds={Object.values(TimePlanActivityKind)}
      selectedFeasabilities={Object.values(TimePlanActivityFeasability)}
      selectedDoneness={[true, false]}
      {...overrides}
    />,
  );
}

const TITLES = ["Must Do", "Nice To Have", "Stretch"];

// The section titles, in the order they are on the page.
function sections(): string[] {
  return screen
    .getAllByText((content) => TITLES.includes(content))
    .map((title) => title.textContent ?? "");
}

describe("TimePlanListMergedActivities", () => {
  it("lists the activities by how feasible they are", () => {
    show();

    expect(sections()).toEqual(["Must Do", "Nice To Have", "Stretch"]);
    expect(screen.getByText("Write the report")).toBeTruthy();
    expect(screen.getByText("Run")).toBeTruthy();
    expect(screen.getByText("[25%]")).toBeTruthy();
    // The habit's task is under the habit, until it is opened.
    expect(screen.queryByText("Run on Tuesday")).toBeNull();
  });

  it("leaves out a group with nothing in it", () => {
    show({ stretchActivities: [] });

    expect(sections()).toEqual(["Must Do", "Nice To Have"]);
  });
});
