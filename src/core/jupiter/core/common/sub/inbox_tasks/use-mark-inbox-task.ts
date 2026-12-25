import type { InboxTask, InboxTaskStatus } from "@jupiter/webapi-client";
import { useFetcher } from "react-router";

/** Where an inbox task's status is changed from a card. */
export const UPDATE_STATUS_AND_EISEN_PATH =
  "/app/workspace/core/inbox-tasks/update-status-and-eisen";

/**
 * A function that sets an inbox task's status from its card, done or not
 * done, without leaving the page.
 */
export function useMarkInboxTask(): (
  it: InboxTask,
  status: InboxTaskStatus,
) => void {
  const fetcher = useFetcher();
  return (it, status) =>
    fetcher.submit(
      { id: it.ref_id, status },
      { method: "post", action: UPDATE_STATUS_AND_EISEN_PATH },
    );
}
