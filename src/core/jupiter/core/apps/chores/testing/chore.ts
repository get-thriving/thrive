// Chores and chore stacks for a test, as the WebAPI sends them (ADR 0027).
import type {
  ADate,
  Chore,
  ChoreName,
  ChoreStack,
  ChoreStackName,
  EntityId,
  EntityLink,
  InboxTask,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";

import { CHORE } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import type { InboxTaskParent } from "#/core/common/sub/inbox_tasks/root";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

/** A daily chore under the root aspect, 1, in no stack, its tasks in sync. */
export function aChore(
  refId: string,
  name: string,
  overrides: Partial<Chore> = {},
): Chore {
  const chore: Omit<Chore, "synced"> = {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as ChoreName,
    chore_collection_ref_id: "1",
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
    must_do: false,
    start_at_date: "2026-06-01" as ADate,
    end_at_date: null,
    sync_pending_since: null,
    ...overrides,
  };
  return {
    synced: {
      name: chore.name,
      is_key: chore.is_key,
      gen_params: chore.gen_params,
      synced_time: chore.last_modified_time,
    },
    ...chore,
  };
}

/** A chore of a period other than daily. */
export function aChoreOf(
  refId: string,
  name: string,
  period: RecurringTaskPeriod,
  overrides: Partial<Chore> = {},
): Chore {
  const genParams = aChore(refId, name, overrides).gen_params;
  return aChore(refId, name, {
    ...overrides,
    gen_params: { ...genParams, period },
  });
}

/** A stack of chores of a period, under the root aspect, 1. */
export function aChoreStack(
  refId: string,
  name: string,
  period: RecurringTaskPeriod = RecurringTaskPeriod.DAILY,
  overrides: Partial<ChoreStack> = {},
): ChoreStack {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: name as ChoreStackName,
    chore_collection_ref_id: "1",
    period,
    aspect_ref_id: "1" as EntityId,
    chapter_ref_id: null,
    goal_ref_id: null,
    ...overrides,
  };
}

/** A task of chore `refId`, as the chore generates it. */
export function aChoreTask(
  refId: string,
  overrides: Partial<InboxTask> = {},
): InboxTask {
  return anInboxTask(refId, {
    owner: `${CHORE}:${refId}` as EntityLink,
    ...overrides,
  });
}

/** What the widgets know of each task: the chore it is of, by its period. */
export function choreEntriesOf(
  periods: Record<string, RecurringTaskPeriod>,
): Record<string, InboxTaskParent> {
  return Object.fromEntries(
    Object.entries(periods).map(([refId, period]) => [
      refId,
      {
        chore: aChore(refId, `Chore ${refId}`, {
          gen_params: {
            period,
            eisen: Eisen.REGULAR,
            difficulty: Difficulty.EASY,
          },
        }),
      },
    ]),
  );
}
