import { InboxTaskStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  inboxTaskStatusIcon,
  inboxTaskStatusName,
  isCompleted,
  isWorking,
  isWorkingOrMore,
} from "#/core/common/sub/inbox_tasks/status";

const ALL = Object.values(InboxTaskStatus);

describe("inbox task statuses", () => {
  it("names each status and gives it an icon", () => {
    expect(ALL.map(inboxTaskStatusName)).toEqual([
      "Not Started",
      "In Progress",
      "Blocked",
      "Not Done",
      "Done",
    ]);
    expect(ALL.map(inboxTaskStatusIcon)).toEqual([
      "📥",
      "🚧",
      "🚧",
      "⛔",
      "✅",
    ]);
  });

  it("tells finished, worked on and untouched tasks apart", () => {
    expect(ALL.filter(isCompleted)).toEqual([
      InboxTaskStatus.NOT_DONE,
      InboxTaskStatus.DONE,
    ]);
    expect(ALL.filter(isWorking)).toEqual([
      InboxTaskStatus.IN_PROGRESS,
      InboxTaskStatus.BLOCKED,
    ]);
    expect(ALL.filter(isWorkingOrMore)).toEqual(
      ALL.filter((status) => status !== InboxTaskStatus.NOT_STARTED),
    );
  });
});
