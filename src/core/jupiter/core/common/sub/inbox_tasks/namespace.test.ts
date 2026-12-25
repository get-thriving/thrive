import { describe, expect, it } from "vitest";

import { inboxTaskNamespaceName } from "#/core/common/sub/inbox_tasks/namespace";
import { ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES } from "#/core/common/sub/inbox_tasks/parent-link-namespace";

describe("inbox task namespaces", () => {
  it("names every source", () => {
    expect(
      ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES.map(inboxTaskNamespaceName),
    ).toEqual([
      "To-do",
      "Working Mem Cleanup",
      "Time Plan",
      "Habit",
      "Chore",
      "Big Plan",
      "Journal",
      "Metric",
      "Person Catch Up",
      "Person Occasion",
      "Slack Task",
      "Email Task",
      "Life Plan Eval",
    ]);
    expect(inboxTaskNamespaceName("Other:std")).toBe("Other:std");
  });
});
