import type { InboxTask } from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { useContext } from "react";
import { useFetcher } from "react-router";

import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { SectionCard } from "#/core/infra/component/section-card";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface GeneratedInboxTaskProps {
  inboxTask: InboxTask | null | undefined;
}

/**
 * The task made from an email or a Slack message, if there is one yet, to
 * mark done or not done from here.
 */
export function GeneratedInboxTask(props: GeneratedInboxTaskProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const cardActionFetcher = useFetcher();

  function mark(it: InboxTask, status: InboxTaskStatus) {
    cardActionFetcher.submit(
      { id: it.ref_id, status },
      {
        method: "post",
        action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
      },
    );
  }

  return (
    <SectionCard title="Inbox Task">
      {props.inboxTask && (
        <InboxTaskStack
          topLevelInfo={topLevelInfo}
          showOptions={{
            showStatus: true,
            showDueDate: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          inboxTasks={[props.inboxTask]}
          onCardMarkDone={(it) => mark(it, InboxTaskStatus.DONE)}
          onCardMarkNotDone={(it) => mark(it, InboxTaskStatus.NOT_DONE)}
        />
      )}
    </SectionCard>
  );
}
