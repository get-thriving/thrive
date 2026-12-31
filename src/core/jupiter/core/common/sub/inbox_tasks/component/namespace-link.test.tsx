import type { EntityLink, InboxTaskLoadResult } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InboxTaskNamespaceLink } from "#/core/common/sub/inbox_tasks/component/namespace-link";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";

const PARENTS = {
  time_plan: { ref_id: "11" },
  habit: { ref_id: "12" },
  chore: { ref_id: "13" },
  big_plan: { ref_id: "14" },
  journal: { ref_id: "15" },
  metric: { ref_id: "16" },
  person: { ref_id: "17" },
  occasion: { ref_id: "18" },
  slack_task: { ref_id: "19" },
  email_task: { ref_id: "20" },
  todo_task: { ref_id: "21" },
};

function result(owner: string, withParents = true): InboxTaskLoadResult {
  return {
    inbox_task: anInboxTask("1", { owner: `${owner}:1` as EntityLink }),
    ...(withParents ? PARENTS : {}),
  } as unknown as InboxTaskLoadResult;
}

// Where a task leads, back to what made it.
const WHERE: Array<[string, string, string]> = [
  [
    "WorkingMemCollection:std",
    "Working Mem",
    "/app/workspace/apps/working-mem",
  ],
  ["TimePlan:std", "Time Plan", "/app/workspace/apps/time-plans/11"],
  ["Habit:std", "Habit", "/app/workspace/apps/habits/habits/12"],
  ["Chore:std", "Chore", "/app/workspace/apps/chores/chores/13"],
  ["BigPlan:std", "Big Plan", "/app/workspace/apps/big-plans/14"],
  ["Journal:std", "Journal", "/app/workspace/apps/journals/15"],
  ["Metric:std", "Metric", "/app/workspace/apps/metrics/16/details"],
  ["Person:std", "Person", "/app/workspace/apps/prm/persons/17"],
  [
    "Occasion:std",
    "Occasion",
    "/app/workspace/apps/prm/persons/17/occasions/18",
  ],
  [
    "SlackTask:std",
    "Slack Task",
    "/app/workspace/push-integrations/slack-tasks/19",
  ],
  [
    "EmailTask:std",
    "Email Task",
    "/app/workspace/push-integrations/email-tasks/20",
  ],
  ["TodoTask:std", "Todo Task", "/app/workspace/apps/todos/21"],
  ["LifePlan:std", "Life Plan Eval", "/app/workspace/apps/life-plan"],
];

describe("InboxTaskNamespaceLink", () => {
  it.each(WHERE)(
    "leads a task of a %s back to it",
    async (owner, name, href) => {
      renderWithProviders(
        <InboxTaskNamespaceLink inboxTaskResult={result(owner)} />,
      );

      expect(
        (await screen.findByRole("link", { name })).getAttribute("href"),
      ).toBe(href);
    },
  );

  it("leads nowhere for a to-do it does not have, or a task of nothing known", async () => {
    renderWithProviders(
      <>
        <p>page</p>
        <InboxTaskNamespaceLink
          inboxTaskResult={result("TodoTask:std", false)}
        />
        <InboxTaskNamespaceLink inboxTaskResult={result("Note:std")} />
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByRole("link")).toBeNull();
  });
});
