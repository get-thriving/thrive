import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanTimelineByAspectAndGoalActivities } from "#/core/apps/time_plans/component/timeline-by-aspect-and-goal-activities";
import {
  ASPECTS,
  DONENESS,
  GOALS,
  MUST_DO,
  NICE_TO_HAVE,
  PLAN,
  STRETCH,
  targetMaps,
} from "#/core/apps/time_plans/testing/plan-world";
import { renderWithProviders } from "#/core/testing/render";

function show(showEmptyGroups?: boolean) {
  return renderWithProviders(
    <TimePlanTimelineByAspectAndGoalActivities
      timePlan={PLAN}
      mustDoActivities={MUST_DO}
      otherActivities={[...NICE_TO_HAVE, ...STRETCH]}
      {...targetMaps()}
      activityDoneness={DONENESS}
      timeEventsByRefId={new Map()}
      selectedKinds={Object.values(TimePlanActivityKind)}
      selectedFeasabilities={Object.values(TimePlanActivityFeasability)}
      selectedDoneness={[true, false]}
      aspects={ASPECTS}
      aspectsByRefId={new Map(ASPECTS.map((a) => [a.ref_id, a]))}
      goals={GOALS}
      goalsByRefId={new Map(GOALS.map((g) => [g.ref_id, g]))}
      showEmptyGroups={showEmptyGroups}
    />,
  );
}

const TITLES = [
  "Must Do",
  "Life",
  "Life / Health",
  "Life / Work",
  "Get fit",
  "Get fit / Run a marathon",
  "No Goal",
];

// The section titles, in the order they are on the page.
function sections(): string[] {
  return screen
    .getAllByText((content) => TITLES.includes(content))
    .map((title) => title.textContent ?? "");
}

describe("TimePlanTimelineByAspectAndGoalActivities", () => {
  it("lists the rest by aspect, and in an aspect by goal, its parents named", () => {
    show();

    expect(sections()).toEqual([
      "Must Do",
      "Life / Health",
      "Get fit / Run a marathon",
      "Life / Work",
      "No Goal",
    ]);
  });

  it("can show the groups with nothing in them", () => {
    show(true);

    expect(sections()).toEqual([
      "Must Do",
      "Life",
      "No Goal",
      "Life / Health",
      "Get fit",
      "Get fit / Run a marathon",
      "No Goal",
      "Life / Work",
      "No Goal",
    ]);
  });
});
