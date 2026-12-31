// Habits and habit stacks for a test, as the WebAPI sends them (ADR 0027).
import type {
  EntityId,
  EntityLink,
  Habit,
  HabitName,
  HabitStack,
  HabitStackName,
  HabitSummary,
  InboxTask,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";

import { HABIT } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import type { InboxTaskParent } from "#/core/common/sub/inbox_tasks/root";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

/** A daily habit under the root aspect, 1, in no stack, its tasks in sync. */
export function aHabit(
  refId: string,
  name: string,
  overrides: Partial<Habit> = {},
): Habit {
  const habit: Omit<Habit, "synced"> = {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as HabitName,
    habit_collection_ref_id: "1",
    aspect_ref_id: "1" as EntityId,
    chapter_ref_id: null,
    goal_ref_id: null,
    stack_ref_id: null,
    is_key: false,
    gen_params: {
      period: RecurringTaskPeriod.DAILY,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
    },
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    suspended: false,
    repeats_strategy: null,
    repeats_in_period_count: null,
    sync_pending_since: null,
    ...overrides,
  };
  return {
    synced: {
      name: habit.name,
      is_key: habit.is_key,
      gen_params: habit.gen_params,
      repeats_strategy: habit.repeats_strategy,
      repeats_in_period_count: habit.repeats_in_period_count,
      synced_time: habit.last_modified_time,
    },
    ...habit,
  };
}

/** A habit of another period. */
export function aHabitOf(
  refId: string,
  name: string,
  period: RecurringTaskPeriod,
  overrides: Partial<Habit> = {},
): Habit {
  const genParams = aHabit(refId, name, overrides).gen_params;
  return aHabit(refId, name, {
    ...overrides,
    gen_params: { ...genParams, period },
  });
}

/** What a picker of habits is given of a habit. */
export function aHabitSummary(habit: Habit): HabitSummary {
  return {
    ref_id: habit.ref_id,
    name: habit.name,
    is_key: habit.is_key,
    period: habit.gen_params.period,
    aspect_ref_id: habit.aspect_ref_id,
  };
}

/** A stack of habits of a period, under the root aspect, 1. */
export function aHabitStack(
  refId: string,
  name: string,
  period: RecurringTaskPeriod = RecurringTaskPeriod.DAILY,
  overrides: Partial<HabitStack> = {},
): HabitStack {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as HabitStackName,
    habit_collection_ref_id: "1",
    period,
    aspect_ref_id: "1" as EntityId,
    chapter_ref_id: null,
    goal_ref_id: null,
    ...overrides,
  };
}

/** A task of habit `refId`, as the habit generates it. */
export function aHabitTask(
  refId: string,
  overrides: Partial<InboxTask> = {},
): InboxTask {
  return anInboxTask(refId, {
    owner: `${HABIT}:${refId}` as EntityLink,
    ...overrides,
  });
}

/** What the widgets know of each task: the habit it is of, by its period. */
export function habitEntriesOf(
  periods: Record<string, RecurringTaskPeriod>,
): Record<string, InboxTaskParent> {
  return Object.fromEntries(
    Object.entries(periods).map(([refId, period]) => [
      refId,
      { habit: aHabitOf(refId, `Habit ${refId}`, period) },
    ]),
  );
}
