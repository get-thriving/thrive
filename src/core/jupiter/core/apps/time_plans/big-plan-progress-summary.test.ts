import type { BigPlan, BigPlanStats } from "@jupiter/webapi-client";
import {
  TimePlanActivityDoneness,
  TimePlanActivityFeasability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { computeBigPlanProgressSummary } from "#/core/apps/time_plans/big-plan-progress-summary";
import { anActivity } from "#/core/apps/time_plans/testing/activity";

function bigPlan(refId: string): BigPlan {
  return { ref_id: refId } as BigPlan;
}

function stats(all: number, completed: number): BigPlanStats {
  return {
    all_inbox_tasks_cnt: all,
    completed_inbox_tasks_cnt: completed,
  } as BigPlanStats;
}

const { MUST_DO, NICE_TO_HAVE, STRETCH } = TimePlanActivityFeasability;
const { DONE, WORKING, NOT_DONE } = TimePlanActivityDoneness;

describe("computeBigPlanProgressSummary", () => {
  it("counts what was planned and what was achieved, by feasability", () => {
    const summary = computeBigPlanProgressSummary({
      timePlanActivities: [
        anActivity("a1", "BigPlan:std:1"),
        anActivity("a2", "BigPlan:std:2", { feasability: NICE_TO_HAVE }),
        anActivity("a3", "BigPlan:std:3", { feasability: STRETCH }),
        anActivity("a4", "TodoTask:std:9"),
        anActivity("a5", "BigPlan:std:404"),
      ],
      targetBigPlansByRefId: new Map(
        ["1", "2", "3"].map((refId) => [refId, bigPlan(refId)]),
      ),
      bigPlanStatsByRefId: new Map([
        ["1", stats(4, 4)],
        ["2", stats(10, 3)],
        ["3", stats(0, 0)],
        ["7", stats(5, 5)],
      ]),
      activityDoneness: { a1: DONE, a2: WORKING },
      completedNontargetBigPlans: [bigPlan("7"), bigPlan("8")],
    });

    expect(summary.planned).toEqual({
      totalPlans: 3,
      plansByFeasability: { [MUST_DO]: 1, [NICE_TO_HAVE]: 1, [STRETCH]: 1 },
      totalInboxTasks: 14,
      inboxTasksByFeasability: {
        [MUST_DO]: 4,
        [NICE_TO_HAVE]: 10,
        [STRETCH]: 0,
      },
    });
    expect(summary.achieved).toEqual({
      totalPlansByDoneness: { [DONE]: 1, [WORKING]: 1, [NOT_DONE]: 1 },
      plansByFeasabilityByDoneness: {
        [DONE]: { [MUST_DO]: 1, [NICE_TO_HAVE]: 0, [STRETCH]: 0 },
        [WORKING]: { [MUST_DO]: 0, [NICE_TO_HAVE]: 1, [STRETCH]: 0 },
        [NOT_DONE]: { [MUST_DO]: 0, [NICE_TO_HAVE]: 0, [STRETCH]: 1 },
      },
      completedInboxTasks: 7,
      completedInboxTasksByFeasability: {
        [MUST_DO]: 4,
        [NICE_TO_HAVE]: 3,
        [STRETCH]: 0,
      },
      completedNontargetPlans: 2,
      completedNontargetInboxTasks: 5,
      completedNontargetAllInboxTasks: 5,
    });
  });

  it("is all zeros with nothing planned", () => {
    const summary = computeBigPlanProgressSummary({
      timePlanActivities: [],
      targetBigPlansByRefId: new Map(),
      bigPlanStatsByRefId: new Map(),
      activityDoneness: {},
      completedNontargetBigPlans: [],
    });

    expect(summary.planned.totalPlans).toBe(0);
    expect(summary.achieved.completedNontargetPlans).toBe(0);
    expect(summary.achieved.totalPlansByDoneness[NOT_DONE]).toBe(0);
  });
});
