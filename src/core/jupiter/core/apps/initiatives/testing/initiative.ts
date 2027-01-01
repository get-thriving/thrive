// Initiatives, and their outcomes and efforts, for a test, as the WebAPI sends
// them (ADR 0027). Today is 15 June 2026 in the tests, and an initiative takes all
// of that year.
import type {
  ADate,
  EntityId,
  Initiative,
  InitiativeCheckpointProgress,
  InitiativeFindResultEntry,
  InitiativeLoadResult,
  InitiativeMeasure,
  InitiativeMeasureEntry,
  InitiativeMeasureProgress,
  InitiativeName,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  InitiativeBigPlanTarget,
  InitiativeCheckpointState,
  InitiativeMeasureRole,
  InitiativeMetricTarget,
  InitiativeProgressState,
  InitiativeShareTarget,
  InitiativeSmartListTarget,
  InitiativeStatus,
  InitiativeTargetSide,
  InitiativeTimesTarget,
  MetricDirection,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { aChoreOf } from "#/core/apps/chores/testing/chore";
import { aHabitOf } from "#/core/apps/habits/testing/habit";
import type { InitiativeTarget } from "#/core/apps/initiatives/sub/measure/target";
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import { aSmartList } from "#/core/apps/smart_lists/testing/smart-list";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aUser } from "#/core/users/testing/user";

export const TODAY: ADate = "2026-06-15";

const AN_ENTITY = {
  version: 1,
  archived: false,
  created_time: "2026-01-01T09:00:00Z" as Timestamp,
  last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
};

/** An initiative under the root aspect, 1, in progress through 2026. */
export function anInitiative(
  refId: string,
  name: string,
  overrides: Partial<Initiative> = {},
): Initiative {
  return {
    ...AN_ENTITY,
    ref_id: refId as EntityId,
    name: name as InitiativeName,
    initiative_collection_ref_id: "1",
    status: InitiativeStatus.IN_PROGRESS,
    is_key: false,
    start_date: "2026-01",
    end_date: "2026-12",
    aspect_ref_id: "1",
    chapter_ref_id: null,
    goal_ref_id: null,
    ...overrides,
  };
}

/** What is known of how something is going: on track, 40% of the way, 50% expected. */
export function aProgress(
  overrides: Partial<InitiativeMeasureProgress> = {},
): InitiativeMeasureProgress {
  return {
    state: InitiativeProgressState.ON_TRACK,
    percent: 40,
    expected_percent: 50,
    checkpoints: [],
    ...overrides,
  };
}

export function aCheckpointProgress(
  value: number,
  date: string,
  state: InitiativeCheckpointState,
  overrides: Partial<InitiativeCheckpointProgress> = {},
): InitiativeCheckpointProgress {
  return { value, date, state, ...overrides };
}

/** An outcome or an effort of initiative 1. */
export function aMeasure(
  refId: string,
  subject: string,
  target: InitiativeTarget,
  overrides: Partial<InitiativeMeasure> = {},
): InitiativeMeasure {
  return {
    ...AN_ENTITY,
    ref_id: refId as EntityId,
    name: "Measure",
    initiative_ref_id: "1",
    role: InitiativeMeasureRole.EFFORT,
    subject,
    target,
    ...overrides,
  };
}

/** What is changed of one of the entries below. */
export interface EntryOverrides {
  measure?: Partial<InitiativeMeasure>;
  progress?: Partial<InitiativeMeasureProgress>;
}

/** Weight as an outcome: 90 by March, which was reached, and 85 by September. */
export function aWeightEntry(
  overrides: EntryOverrides = {},
): InitiativeMeasureEntry {
  return {
    measure: aMeasure(
      "11",
      "Metric:std:21",
      {
        kind: InitiativeMetricTarget.kind.METRIC,
        side: InitiativeTargetSide.AT_MOST,
        checkpoints: [
          { value: 90, date: "2026-03-01" },
          { value: 85, date: "2026-09-01" },
        ],
        hold_for_months: 3,
      },
      { role: InitiativeMeasureRole.OUTCOME, ...overrides.measure },
    ),
    metric: aMetric("21", {
      name: "Weight",
      metric_direction: MetricDirection.DOWN_IS_GOOD,
    }),
    progress: aProgress({
      percent: 70,
      expected_percent: 60,
      start_value: 95,
      current: 88,
      checkpoints: [
        aCheckpointProgress(
          90,
          "2026-03-01",
          InitiativeCheckpointState.REACHED,
          { actual: 89.5, actual_on: "2026-02-22" },
        ),
        aCheckpointProgress(85, "2026-09-01", InitiativeCheckpointState.NEXT),
      ],
      ...overrides.progress,
    }),
  };
}

/** Going to the gym as an effort: three times a week, 90% of them by the end. */
export function aGymEntry(
  overrides: EntryOverrides = {},
): InitiativeMeasureEntry {
  return {
    measure: aMeasure(
      "12",
      "Habit:std:22",
      {
        kind: InitiativeShareTarget.kind.SHARE,
        checkpoints: [{ value: 90, date: null }],
      },
      overrides.measure,
    ),
    habit: aHabitOf("22", "Go to the gym", RecurringTaskPeriod.WEEKLY, {
      repeats_in_period_count: 3,
    }),
    progress: aProgress({
      current: 80,
      done_cnt: 8,
      total_cnt: 10,
      checkpoints: [
        aCheckpointProgress(90, "2026-12-31", InitiativeCheckpointState.NEXT),
      ],
      ...overrides.progress,
    }),
  };
}

/** Planning the meals as an effort: 30 times by the end. */
export function aMealsEntry(
  overrides: EntryOverrides = {},
): InitiativeMeasureEntry {
  return {
    measure: aMeasure(
      "13",
      "Chore:std:23",
      {
        kind: InitiativeTimesTarget.kind.TIMES,
        checkpoints: [{ value: 30, date: null }],
      },
      overrides.measure,
    ),
    chore: aChoreOf("23", "Plan the meals", RecurringTaskPeriod.WEEKLY),
    progress: aProgress({
      current: 12,
      checkpoints: [
        aCheckpointProgress(30, "2026-12-31", InitiativeCheckpointState.NEXT),
      ],
      ...overrides.progress,
    }),
  };
}

/** A medical check as an effort: a big plan done by the end of June. */
export function aCheckEntry(
  overrides: EntryOverrides = {},
): InitiativeMeasureEntry {
  return {
    measure: aMeasure(
      "14",
      "BigPlan:std:24",
      { kind: InitiativeBigPlanTarget.kind.BIG_PLAN, date: "2026-06-30" },
      overrides.measure,
    ),
    big_plan: aBigPlan("24", "Medical check"),
    progress: aProgress({
      done_cnt: 1,
      total_cnt: 4,
      ...overrides.progress,
    }),
  };
}

/** The famous plays as an outcome: half of the list by June, all of it by the end. */
export function aPlaysEntry(
  overrides: EntryOverrides = {},
): InitiativeMeasureEntry {
  return {
    measure: aMeasure(
      "15",
      "SmartList:std:25",
      {
        kind: InitiativeSmartListTarget.kind.SMART_LIST,
        checkpoints: [
          { value: 50, date: "2026-06-30" },
          { value: 100, date: null },
        ],
      },
      { role: InitiativeMeasureRole.OUTCOME, ...overrides.measure },
    ),
    smart_list: aSmartList("25", { name: "Famous plays" }),
    progress: aProgress({
      current: 40,
      done_cnt: 4,
      total_cnt: 10,
      checkpoints: [
        aCheckpointProgress(50, "2026-06-30", InitiativeCheckpointState.NEXT),
        aCheckpointProgress(100, "2026-12-31", InitiativeCheckpointState.LATER),
      ],
      ...overrides.progress,
    }),
  };
}

/** An initiative as it is found for the list of them. */
export function anInitiativeFound(
  initiative: Initiative,
  overrides: Partial<InitiativeFindResultEntry> = {},
): InitiativeFindResultEntry {
  return {
    initiative,
    measures: [],
    tags: [],
    contacts: [],
    owner: aUser() as InitiativeFindResultEntry["owner"],
    access_status: anAccessStatus(`Initiative:std:${initiative.ref_id}`),
    ...overrides,
  };
}

/** An initiative as it is loaded for its page. */
export function anInitiativeLoad(
  initiative: Initiative,
  overrides: Partial<InitiativeLoadResult> = {},
): InitiativeLoadResult {
  return {
    initiative,
    measures: [],
    aspect: {
      ...AN_ENTITY,
      ...anAspect("1", "Life", null),
      life_plan_ref_id: "1",
    },
    tags: [],
    contacts: [],
    owner: aUser() as InitiativeLoadResult["owner"],
    ...overrides,
  };
}
