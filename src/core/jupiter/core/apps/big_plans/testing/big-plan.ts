// Big plans, their milestones and their stats for a test, as the WebAPI
// sends them (ADR 0027).
import type {
  ADate,
  Aspect,
  BigPlan,
  BigPlanLoadResult,
  BigPlanMilestone,
  BigPlanName,
  BigPlanStats,
  BigPlanSummary,
  EntityId,
  EntityName,
  Timestamp,
  UserLight,
} from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  Difficulty,
  Eisen,
  Schedulability,
} from "@jupiter/webapi-client";

/** A big plan under the root aspect, 1, not started, with no dates. */
export function aBigPlan(
  refId: string,
  name: string,
  overrides: Partial<BigPlan> = {},
): BigPlan {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as BigPlanName,
    big_plan_collection_ref_id: "1",
    aspect_ref_id: "1" as EntityId,
    chapter_ref_id: null,
    goal_ref_id: null,
    status: BigPlanStatus.NOT_STARTED,
    is_key: false,
    eisen: Eisen.REGULAR,
    difficulty: Difficulty.EASY,
    actionable_date: null,
    due_date: null,
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    dependency_ref_ids: [],
    ...overrides,
  };
}

/** What a picker of big plans is given of a big plan. */
export function aBigPlanSummary(bigPlan: BigPlan): BigPlanSummary {
  return {
    ref_id: bigPlan.ref_id,
    name: bigPlan.name,
    aspect_ref_id: bigPlan.aspect_ref_id,
    chapter_ref_id: bigPlan.chapter_ref_id,
    goal_ref_id: bigPlan.goal_ref_id,
    is_key: bigPlan.is_key,
  };
}

/** A milestone of big plan `bigPlanRefId`, on `date`. */
export function aBigPlanMilestone(
  refId: string,
  name: string,
  bigPlanRefId: string,
  date: string,
): BigPlanMilestone {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as EntityName,
    big_plan_ref_id: bigPlanRefId,
    date: date as ADate,
  };
}

/** How many of a big plan's tasks there are, and how many are done. */
export function someBigPlanStats(
  bigPlanRefId: string,
  all: number,
  completed: number,
): BigPlanStats {
  return {
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    big_plan_ref_id: bigPlanRefId,
    all_inbox_tasks_cnt: all,
    completed_inbox_tasks_cnt: completed,
  };
}

/** What loading a big plan gives, with nothing hanging off it. */
export function aBigPlanLoad(
  bigPlan: BigPlan,
  overrides: Partial<BigPlanLoadResult> = {},
): BigPlanLoadResult {
  return {
    big_plan: bigPlan,
    aspect: { ref_id: bigPlan.aspect_ref_id, name: "Life" } as Aspect,
    chapter: null,
    goal: null,
    milestones: [],
    inbox_tasks: [],
    inbox_tasks_total_cnt: 0,
    inbox_tasks_page_size: 20,
    tags: [],
    contacts: [],
    location: null,
    note: null,
    time_event_blocks: [],
    stats: someBigPlanStats(bigPlan.ref_id, 0, 0),
    owner: {
      ref_id: "1" as EntityId,
      name: "Ada" as UserLight["name"],
      email_address: "ada@example.com" as UserLight["email_address"],
    },
    ...overrides,
  };
}
