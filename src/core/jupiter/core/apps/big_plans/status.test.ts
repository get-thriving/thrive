import { BigPlanStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  bigPlanStatusIcon,
  bigPlanStatusName,
  compareBigPlanStatus,
  isCompleted,
  isWorking,
  isWorkingOrMore,
} from "#/core/apps/big_plans/status";

const ALL = [
  BigPlanStatus.NOT_STARTED,
  BigPlanStatus.IN_PROGRESS,
  BigPlanStatus.BLOCKED,
  BigPlanStatus.NOT_DONE,
  BigPlanStatus.DONE,
];

describe("big plan statuses", () => {
  it("names each status and gives it an icon", () => {
    expect(ALL.map(bigPlanStatusName)).toEqual([
      "Not Started",
      "In Progress",
      "Blocked",
      "Not Done",
      "Done",
    ]);
    expect(ALL.map(bigPlanStatusIcon)).toEqual(["🔧", "🚧", "🚧", "⛔", "✅"]);
  });

  it("orders them from not started to done", () => {
    expect([...ALL].reverse().sort(compareBigPlanStatus)).toEqual(ALL);
  });

  it("tells finished, worked on and untouched plans apart", () => {
    expect(ALL.filter(isCompleted)).toEqual([
      BigPlanStatus.NOT_DONE,
      BigPlanStatus.DONE,
    ]);
    expect(ALL.filter(isWorking)).toEqual([
      BigPlanStatus.IN_PROGRESS,
      BigPlanStatus.BLOCKED,
    ]);
    expect(ALL.filter(isWorkingOrMore)).toEqual(ALL.slice(1));
  });
});
