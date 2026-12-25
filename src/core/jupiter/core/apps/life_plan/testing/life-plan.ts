// A life plan and its aspects, chapters, goals and milestones for a test, as
// the WebAPI sends them (ADR 0027).
import type {
  ADate,
  AspectName,
  AspectSummary,
  Birthday,
  BirthYear,
  ChapterName,
  ChapterSummary,
  EntityId,
  GoalName,
  GoalSummary,
  LifePlan,
  MilestoneName,
  MilestoneSummary,
  PartialDate,
  Timestamp,
} from "@jupiter/webapi-client";
import { LifePlanEvalApproach, Schedulability } from "@jupiter/webapi-client";

/** The life plan of someone born on 12 Mar 1990. */
export function aLifePlan(overrides: Partial<LifePlan> = {}): LifePlan {
  return {
    ref_id: "1" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    workspace_ref_id: "1",
    birthday: "12 Mar" as Birthday,
    birth_year: 1990 as BirthYear,
    max_age: 90,
    time_plan_max_life_plan_links: 3,
    eval_approach: LifePlanEvalApproach.NONE,
    eval_periods: [],
    eval_task_scheduling_params: {
      schedulability: Schedulability.NOT_SCHEDULABLE,
    },
    eval_task_generation_in_advance_days: {},
    ...overrides,
  } as LifePlan;
}

/** An aspect of life, under a parent one, with its children in order. */
export function anAspect(
  refId: string,
  name: string,
  parentRefId: string | null,
  childRefIds: string[] = [],
): AspectSummary {
  return {
    ref_id: refId as EntityId,
    parent_aspect_ref_id: parentRefId as EntityId | null,
    name: name as AspectName,
    order_of_child_aspects: childRefIds as EntityId[],
  };
}

/** A chapter of an aspect, from one partial date to another. */
export function aChapter(
  refId: string,
  name: string,
  aspectRefId: string,
  startDate: string,
  endDate: string,
): ChapterSummary {
  return {
    ref_id: refId as EntityId,
    name: name as ChapterName,
    aspect_ref_id: aspectRefId as EntityId,
    start_date: startDate as PartialDate,
    end_date: endDate as PartialDate,
  };
}

/** A goal of an aspect, under a parent goal or none. */
export function aGoal(
  refId: string,
  name: string,
  aspectRefId: string,
  parentGoalRefId: string | null = null,
): GoalSummary {
  return {
    ref_id: refId as EntityId,
    name: name as GoalName,
    aspect_ref_id: aspectRefId as EntityId,
    parent_goal_ref_id: parentGoalRefId as EntityId | null,
  };
}

/** A milestone of an aspect, on a day. */
export function aMilestone(
  refId: string,
  name: string,
  aspectRefId: string,
  date: string,
): MilestoneSummary {
  return {
    ref_id: refId as EntityId,
    name: name as MilestoneName,
    aspect_ref_id: aspectRefId as EntityId,
    date: date as ADate,
  };
}
