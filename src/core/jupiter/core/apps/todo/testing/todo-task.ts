// Todo tasks for a test, as the WebAPI sends them (ADR 0027).
import type {
  EntityId,
  InboxTask,
  Timestamp,
  TodoTask,
  TodoTaskName,
} from "@jupiter/webapi-client";
import { Schedulability } from "@jupiter/webapi-client";

import type { InboxTaskParent } from "#/core/common/sub/inbox_tasks/root";

/** A todo task under the root aspect, 1. */
export function aTodoTask(
  refId: string,
  overrides: Partial<TodoTask> = {},
): TodoTask {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: `Todo ${refId}` as TodoTaskName,
    todo_domain_ref_id: "1",
    aspect_ref_id: "1" as EntityId,
    chapter_ref_id: null,
    goal_ref_id: null,
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    ...overrides,
  };
}

/** What the board and widgets know of each task: the todo it is of. */
export function todoEntriesOf(
  inboxTasks: InboxTask[],
): Record<string, InboxTaskParent> {
  return Object.fromEntries(
    inboxTasks.map((inboxTask) => [
      inboxTask.ref_id,
      { todoTask: aTodoTask(inboxTask.ref_id) },
    ]),
  );
}
