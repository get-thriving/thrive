// Where an inbox task dropped on a column of a kanban board goes, and what to
// post for it. A column's id says the Eisenhower box and the status it holds:
// `inbox-tasks-column:<eisen or "undefined">:<status>[:<group>]`.
import { Eisen, type InboxTask, InboxTaskStatus } from "@jupiter/webapi-client";
import { z } from "zod";

import { parentLinkNamespaceFromEntityLinkWire } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { isInboxTaskCoreFieldEditable } from "#/core/common/sub/inbox_tasks/root";

export interface KanbanMove {
  status: InboxTaskStatus;
  eisen: Eisen | undefined;
  /** What to post to update-status-and-eisen: "no-go" leaves the box be. */
  form: { id: string; eisen: string; status: InboxTaskStatus };
}

const EISEN = z
  .nativeEnum(Eisen)
  .or(z.literal("undefined").transform(() => undefined));
const STATUS = z.nativeEnum(InboxTaskStatus);

/**
 * The move of `inboxTask` onto the column `droppableId`, or null for a column
 * of another Eisenhower box than that of a task whose box is not its own to
 * change (one a habit or a chore makes).
 */
export function kanbanMoveOf(
  inboxTask: InboxTask,
  droppableId: string,
): KanbanMove | null {
  const [, eisenPart, statusPart] = droppableId.split(":");
  const eisen = EISEN.parse(eisenPart);
  const status = STATUS.parse(statusPart);
  const editable = isInboxTaskCoreFieldEditable(
    parentLinkNamespaceFromEntityLinkWire(inboxTask.owner),
  );

  if (!editable && eisen !== undefined && inboxTask.eisen !== eisen) {
    return null;
  }

  return {
    status,
    eisen,
    form: {
      id: inboxTask.ref_id,
      eisen: editable && eisen !== undefined ? eisen : "no-go",
      status,
    },
  };
}
