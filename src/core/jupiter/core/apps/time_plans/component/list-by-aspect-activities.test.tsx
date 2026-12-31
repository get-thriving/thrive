import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanListByAspectActivities } from "#/core/apps/time_plans/component/list-by-aspect-activities";
import {
  ASPECTS,
  DONENESS,
  MUST_DO,
  NICE_TO_HAVE,
  STRETCH,
  targetMaps,
} from "#/core/apps/time_plans/testing/plan-world";
import { renderWithProviders } from "#/core/testing/render";

function show(showEmptyGroups?: boolean) {
  return renderWithProviders(
    <TimePlanListByAspectActivities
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
      showEmptyGroups={showEmptyGroups}
    />,
  );
}

const TITLES = ["Must Do", "Life", "Life / Health", "Life / Work"];

// The section titles, in the order they are on the page.
function sections(): string[] {
  return screen
    .getAllByText((content) => TITLES.includes(content))
    .map((title) => title.textContent ?? "");
}

describe("TimePlanListByAspectActivities", () => {
  it("lists the must dos, then the rest by the aspect they are of", () => {
    show();

    expect(sections()).toEqual(["Must Do", "Life / Health", "Life / Work"]);
    expect(screen.getByText("Move house")).toBeTruthy();
    expect(screen.getByText("Run")).toBeTruthy();
  });

  it("can show the aspects with nothing in them", () => {
    show(true);

    expect(sections()).toEqual([
      "Must Do",
      "Life",
      "Life / Health",
      "Life / Work",
    ]);
  });
});
