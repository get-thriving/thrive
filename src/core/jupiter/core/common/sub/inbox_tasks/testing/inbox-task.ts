// An inbox task for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  EntityLink,
  InboxTask,
  InboxTaskName,
  Timestamp,
} from "@jupiter/webapi-client";
import { Difficulty, Eisen, InboxTaskStatus } from "@jupiter/webapi-client";

import { TODO_TASK } from "#/core/common/sub/inbox_tasks/parent-link-namespace";

/** A todo's task, not started, with no dates; `overrides` say the rest. */
export function anInboxTask(
  refId: string,
  overrides: Partial<InboxTask> = {},
): InboxTask {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: `Task ${refId}` as InboxTaskName,
    inbox_task_collection_ref_id: "1",
    owner: `${TODO_TASK}:${refId}` as EntityLink,
    status: InboxTaskStatus.NOT_STARTED,
    is_key: false,
    eisen: Eisen.REGULAR,
    difficulty: Difficulty.EASY,
    ...overrides,
  };
}
