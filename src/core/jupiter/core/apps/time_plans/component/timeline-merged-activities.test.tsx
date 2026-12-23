import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanTimelineMergedActivities } from "#/core/apps/time_plans/component/timeline-merged-activities";
import {
  BIG_PLAN_STATS,
  DONENESS,
  MUST_DO,
  NICE_TO_HAVE,
  PLAN,
  STRETCH,
  targetMaps,
} from "#/core/apps/time_plans/testing/plan-world";
import { renderWithProviders } from "#/core/testing/render";

function show(overrides = {}) {
  return renderWithProviders(
    <TimePlanTimelineMergedActivities
      timePlan={PLAN}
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

describe("TimePlanTimelineMergedActivities", () => {
  it("draws the activities on a timeline for each feasibility", () => {
    show();

    expect(sections()).toEqual(["Must Do", "Nice To Have", "Stretch"]);
    expect(screen.getAllByRole("link").map((bar) => bar.textContent)).toEqual([
      "🚧 Write the report",
      "✅ Run on Tuesday",
      "🚧 Move house",
    ]);
  });

  it("leaves out a group with nothing in it", () => {
    show({ stretchActivities: [] });

    expect(sections()).toEqual(["Must Do", "Nice To Have"]);
  });
});
