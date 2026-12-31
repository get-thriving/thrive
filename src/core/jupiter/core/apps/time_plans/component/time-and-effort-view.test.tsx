import {
  TimePlanActivityDoneness as Doneness,
  TimePlanActivityFeasability as Feasability,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimeAndEffortView } from "#/core/apps/time_plans/component/time-and-effort-view";
import { PLAN } from "#/core/apps/time_plans/testing/plan-world";
import type { TimeAndEffortSummary } from "#/core/apps/time_plans/time-and-effort-summary";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aUser } from "#/core/users/testing/user";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

function byFeasability(mustDo: number, niceToHave: number, stretch: number) {
  return {
    [Feasability.MUST_DO]: mustDo,
    [Feasability.NICE_TO_HAVE]: niceToHave,
    [Feasability.STRETCH]: stretch,
  };
}

// Four activities, one must do, two nice to have and one stretch; the must
// do is done and a nice to have is under way.
const SUMMARY: TimeAndEffortSummary = {
  planned: {
    totalActivities: 4,
    activitiesByFeasability: byFeasability(1, 2, 1),
    totalScore: 8,
    scoreByFeasability: byFeasability(2, 4, 2),
    totalHours: 5.5,
    hoursByFeasability: byFeasability(1.5, 3, 1),
  },
  achieved: {
    totalActivitiesByDoneness: {
      [Doneness.DONE]: 1,
      [Doneness.WORKING]: 1,
      [Doneness.NOT_DONE]: 2,
    },
    completedNontargetDoneActivities: 3,
    completedNontargetDoneScore: 6,
    activitiesByFeasabilityByDoneness: {
      [Doneness.DONE]: byFeasability(1, 0, 0),
      [Doneness.WORKING]: byFeasability(0, 1, 0),
      [Doneness.NOT_DONE]: byFeasability(0, 1, 1),
    },
    totalScoreByDoneness: {
      [Doneness.DONE]: 2,
      [Doneness.WORKING]: 2,
      [Doneness.NOT_DONE]: 4,
    },
    scoreByFeasabilityByDoneness: {
      [Doneness.DONE]: byFeasability(2, 0, 0),
      [Doneness.WORKING]: byFeasability(0, 2, 0),
      [Doneness.NOT_DONE]: byFeasability(0, 2, 2),
    },
    totalHours: 2.25,
    hoursByFeasability: byFeasability(1.5, 0.75, 0),
  },
};

function rows(): string[][] {
  return (screen.getAllByRole("row") as HTMLTableRowElement[]).map((row) =>
    [...row.cells].map((cell) => cell.textContent ?? ""),
  );
}

describe("TimeAndEffortView", () => {
  it("counts the activities, scores and hours planned and achieved", () => {
    renderWithProviders(
      <TimeAndEffortView
        topLevelInfo={makeTopLevelInfo()}
        timePlan={PLAN}
        timeAndEffortSummary={SUMMARY}
      />,
    );

    expect(rows()).toEqual([
      ["Category", "Planned", "Achieved"],
      ["Activities", "Scores", "Hours"],
      [
        "Activities",
        "Est. Score",
        "Est. Hours",
        "Finished",
        "Working",
        "Not Started",
        "Finished",
        "Working",
        "Not Started",
      ],
      [
        "Total",
        "4",
        "8",
        "5.50",
        "1 [25%]",
        "1 [25%]",
        "2 [50%]",
        "2 [25%]",
        "2 [25%]",
        "4 [50%]",
        "2.25",
      ],
      [
        "Must Do",
        "1",
        "2",
        "1.50",
        "1 [100%]",
        "0 [0%]",
        "0 [0%]",
        "2 [100%]",
        "0 [0%]",
        "0 [0%]",
        "1.50",
      ],
      [
        "Nice To Have",
        "2",
        "4",
        "3",
        "0 [0%]",
        "1 [50%]",
        "1 [50%]",
        "0 [0%]",
        "2 [50%]",
        "2 [50%]",
        "0.75",
      ],
      [
        "Stretch",
        "1",
        "2",
        "1",
        "0 [0%]",
        "0 [0%]",
        "1 [100%]",
        "0 [0%]",
        "0 [0%]",
        "2 [100%]",
        "0",
      ],
      ["Done outside time plan", "-", "3", "-", "-", "6", "-", "-", "-"],
    ]);
  });

  it("leaves out the scores and hours of the features that are off", () => {
    renderWithProviders(
      <TimeAndEffortView
        topLevelInfo={makeTopLevelInfo({
          user: aUser({
            feature_flags: { [UserFeature.GAMIFICATION]: false } as never,
          }),
          workspace: aWorkspace([WorkspaceFeature.SCHEDULE]),
        })}
        timePlan={PLAN}
        timeAndEffortSummary={SUMMARY}
      />,
    );

    expect(rows()).toEqual([
      ["Category", "Planned", "Achieved"],
      ["Activities"],
      ["Activities", "Finished", "Working", "Not Started"],
      ["Total", "4", "1 [25%]", "1 [25%]", "2 [50%]"],
      ["Must Do", "1", "1 [100%]", "0 [0%]", "0 [0%]"],
      ["Nice To Have", "2", "0 [0%]", "1 [50%]", "1 [50%]"],
      ["Stretch", "1", "0 [0%]", "0 [0%]", "1 [100%]"],
      ["Done outside time plan", "-", "3", "-", "-"],
    ]);
  });
});
