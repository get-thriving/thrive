import type { InboxTask } from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { useContext } from "react";

import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { useMarkInboxTask } from "#/core/common/sub/inbox_tasks/use-mark-inbox-task";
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
  const mark = useMarkInboxTask();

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
