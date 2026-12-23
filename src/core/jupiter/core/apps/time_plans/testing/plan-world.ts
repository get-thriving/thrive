// A week's plan for a test, with the activities in it and what they are for,
// as the time plan views get them (ADR 0027).
//
// Life (1) has two aspects: Health (2), with the goal Run a marathon (10)
// under Get fit (11), and Work (3). On the plan:
//   21  must do       Write the report  a todo of Work, 16 to 18 June
//   22  nice to have  Run               a habit of Health, for the marathon
//   23  nice to have  Run on Tuesday    the habit's task of the 16th, done
//   24  stretch       Move house        a big plan of Work, 4 tasks, 1 done
import type {
  ADate,
  AspectSummary,
  BigPlanStats,
  EntityLink,
  GoalSummary,
  TimePlanActivity,
  TimePlanActivityDoneness,
} from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  InboxTaskStatus,
  TimePlanActivityDoneness as Doneness,
  TimePlanActivityFeasability,
} from "@jupiter/webapi-client";

import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { anAspect, aGoal } from "#/core/apps/life_plan/testing/life-plan";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

export const PLAN = aTimePlan("9");

export const ASPECTS: AspectSummary[] = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1"),
];

export const GOALS: GoalSummary[] = [
  aGoal("11", "Get fit", "2"),
  aGoal("10", "Run a marathon", "2", "11"),
];

const REPORT = aTodoTask("4", {
  name: "Write the report" as never,
  aspect_ref_id: "3" as never,
});
const REPORT_TASK = anInboxTask("40", {
  name: "Write the report" as never,
  owner: "TodoTask:std:4" as EntityLink,
  status: InboxTaskStatus.IN_PROGRESS,
  actionable_date: "2026-06-16" as ADate,
  due_date: "2026-06-18" as ADate,
});
const RUN = aHabit("5", "Run", {
  aspect_ref_id: "2" as never,
  goal_ref_id: "10" as never,
});
const RUN_TASK = anInboxTask("50", {
  name: "Run on Tuesday" as never,
  owner: "Habit:std:5" as EntityLink,
  status: InboxTaskStatus.DONE,
  due_date: "2026-06-16" as ADate,
});
const MOVE = aBigPlan("3", "Move house", {
  status: BigPlanStatus.IN_PROGRESS,
  aspect_ref_id: "3" as never,
});

function at(
  refId: string,
  target: string,
  feasability: TimePlanActivityFeasability,
): TimePlanActivity {
  return anActivity(refId, target, { time_plan_ref_id: "9", feasability });
}

export const MUST_DO = [
  at("21", "TodoTask:std:4", TimePlanActivityFeasability.MUST_DO),
];
export const NICE_TO_HAVE = [
  at("22", "Habit:std:5", TimePlanActivityFeasability.NICE_TO_HAVE),
  at("23", "InboxTask:std:50", TimePlanActivityFeasability.NICE_TO_HAVE),
];
export const STRETCH = [
  at("24", "BigPlan:std:3", TimePlanActivityFeasability.STRETCH),
];
export const ACTIVITIES = [...MUST_DO, ...NICE_TO_HAVE, ...STRETCH];

export const DONENESS: Record<string, TimePlanActivityDoneness> = {
  "21": Doneness.WORKING,
  "23": Doneness.DONE,
};

export const BIG_PLAN_STATS = new Map<string, BigPlanStats>([
  ["3", someBigPlanStats("3", 4, 1)],
]);

/** What the activities are for, by kind and ref id, as the views take them. */
export function targetMaps() {
  return {
    targetInboxTasksByRefId: new Map(
      [REPORT_TASK, RUN_TASK].map((task) => [task.ref_id as string, task]),
    ),
    targetBigPlansByRefId: new Map([["3", MOVE]]),
    targetTodoTasksByRefId: new Map([["4", REPORT]]),
    targetHabitsByRefId: new Map([["5", RUN]]),
    targetChoresByRefId: new Map(),
  };
}

export const TARGETS = {
  inboxTasks: [REPORT_TASK, RUN_TASK],
  bigPlans: [MOVE],
  todoTasks: [REPORT],
  habits: [RUN],
};
