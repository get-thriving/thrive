import type { InitiativeFindResultEntry } from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  InitiativeProgressState,
  InitiativeStatus,
  NamedEntityTag,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aWeightEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import {
  dueInPlan,
  parsePlannable,
  plannableFromInitiatives,
  plannableTagsIn,
} from "#/core/apps/time_plans/from-initiatives";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const GYM = "Habit:std:22";
const MEALS = "Chore:std:23";
const CHECK = "BigPlan:std:24";

it("knows the links to what is something to do", () => {
  expect(parsePlannable(GYM)).toEqual({
    tag: NamedEntityTag.HABIT,
    refId: "22",
  });
  expect(parsePlannable("Metric:std:21")).toBeNull();
  expect(parsePlannable("nothing")).toBeNull();
});

describe("plannableTagsIn", () => {
  const quarterly = aTimePlan("1", { period: RecurringTaskPeriod.QUARTERLY });

  it("has habits and chores only in a plan that is short enough", () => {
    expect(plannableTagsIn(aTimePlan("1"), aWorkspace())).toEqual([
      NamedEntityTag.BIG_PLAN,
      NamedEntityTag.HABIT,
      NamedEntityTag.CHORE,
    ]);
    expect(plannableTagsIn(quarterly, aWorkspace())).toEqual([
      NamedEntityTag.BIG_PLAN,
    ]);
  });

  it("has nothing of an app that is turned off", () => {
    expect(
      plannableTagsIn(
        aTimePlan("1"),
        aWorkspace([WorkspaceFeature.BIG_PLANS, WorkspaceFeature.CHORES]),
      ),
    ).toEqual([NamedEntityTag.HABIT]);
  });
});

it("finds what is due in a plan, or still is from before", () => {
  const entry = (
    refId: string,
    suspended: boolean,
    generates: boolean,
    hasOld: boolean,
  ) => ({
    habit: { ref_id: refId, suspended },
    chore: { ref_id: refId, suspended },
    would_generate_in_time_plan: generates,
    has_uncompleted_historical_inbox_tasks: hasOld,
  });

  expect(
    dueInPlan(
      [
        entry("1", false, true, false),
        entry("2", false, false, false),
        entry("3", true, false, true),
      ] as never,
      [entry("4", false, false, true)] as never,
    ),
  ).toEqual(["Habit:std:1", "Chore:std:4"]);
});

describe("plannableFromInitiatives", () => {
  const plannable = (
    entries: InitiativeFindResultEntry[],
    options: { targets?: string[]; due?: string[] } = {},
  ) =>
    plannableFromInitiatives(entries, {
      timePlan: aTimePlan("1"),
      activities: (options.targets ?? []).map((target, index) =>
        anActivity(`${index}`, target),
      ),
      tags: plannableTagsIn(aTimePlan("1"), aWorkspace()),
      due: options.due ?? [GYM, MEALS],
    });
  const health = (
    measures: InitiativeFindResultEntry["measures"],
  ): InitiativeFindResultEntry =>
    anInitiativeFound(anInitiative("1", "Health"), { measures });

  it("offers what there is to do, with what is behind first", () => {
    const [group] = plannable([
      health([
        aWeightEntry(),
        aGymEntry({ progress: { state: InitiativeProgressState.REACHED } }),
        aMealsEntry(),
        aCheckEntry({ progress: { state: InitiativeProgressState.MISSED } }),
      ]),
    ]);

    expect(group.offered.map((it) => it.measure.subject)).toEqual([
      CHECK,
      MEALS,
      GYM,
    ]);
    expect(group.planned).toEqual([]);
    expect(group.notDue).toEqual([]);
  });

  it("says what the plan has already, by itself or in a stack", () => {
    const gym = aGymEntry();
    const meals = aMealsEntry();
    const [group] = plannable(
      [
        health([
          { ...gym, habit: { ...gym.habit!, stack_ref_id: "5" } },
          { ...meals, chore: { ...meals.chore!, stack_ref_id: "6" } },
          aCheckEntry(),
        ]),
      ],
      { targets: ["HabitStack:std:5", "ChoreStack:std:6", CHECK] },
    );

    expect(group.offered).toEqual([]);
    expect(group.planned).toEqual([
      "Go to the gym",
      "Plan the meals",
      aCheckEntry().big_plan!.name,
    ]);
  });

  it("offers something in a stack that the plan does not have", () => {
    const gym = aGymEntry();
    const [group] = plannable([
      health([{ ...gym, habit: { ...gym.habit!, stack_ref_id: "5" } }]),
    ]);

    expect(group.offered).toHaveLength(1);
  });

  it("says what has nothing to do in the period of the plan", () => {
    const [group] = plannable([health([aGymEntry(), aMealsEntry()])], {
      due: [MEALS],
    });

    expect(group.offered.map((it) => it.measure.subject)).toEqual([MEALS]);
    expect(group.notDue).toEqual(["Go to the gym"]);
  });

  it("leaves out what is done, archived or out of sight, and an initiative of only that", () => {
    const check = aCheckEntry();
    const gym = aGymEntry();

    expect(
      plannable([
        health([
          {
            ...check,
            big_plan: { ...check.big_plan!, status: BigPlanStatus.DONE },
          },
          { ...gym, habit: { ...gym.habit!, archived: true } },
          { ...aMealsEntry(), chore: null, progress: null },
        ]),
        health(null),
      ]),
    ).toEqual([]);
  });

  it("has those that go on in the period, the ones in progress and behind first", () => {
    const initiative = (
      name: string,
      overrides: Parameters<typeof anInitiative>[2],
      state = InitiativeProgressState.ON_TRACK,
    ) =>
      anInitiativeFound(anInitiative(name, name, overrides), {
        measures: [aGymEntry({ progress: { state } })],
      });

    expect(
      plannable([
        initiative("Later", { start_date: "2026-07" }),
        initiative("Over", { end_date: "2026-05" }),
        initiative("Done", { status: InitiativeStatus.FINISHED }),
        initiative(
          "To start",
          { status: InitiativeStatus.NOT_STARTED },
          InitiativeProgressState.BEHIND,
        ),
        initiative("A good one", {}),
        initiative("B good one", {
          start_date: "2026-Q2",
          end_date: "2026-06",
        }),
        initiative("Behind", {}, InitiativeProgressState.BEHIND),
      ]).map((group) => group.entry.initiative.name),
    ).toEqual(["Behind", "A good one", "B good one", "To start"]);
  });
});
