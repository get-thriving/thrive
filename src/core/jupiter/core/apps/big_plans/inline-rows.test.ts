import type { ADate, EntityId } from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  Difficulty,
  Eisen,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  BIG_PLAN_ROWS,
  BigPlanRowFormSchema,
  bigPlanDatesProblem,
  bigPlanNameProblem,
  bigPlanNoUpdateArgs,
  bigPlanRowFields,
  bigPlanRowUpdateArgs,
  bigPlanRowValues,
  bigPlanStatusMoves,
} from "#/core/apps/big_plans/inline-rows";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";

const update = (form: Record<string, string>) =>
  bigPlanRowUpdateArgs("3", BigPlanRowFormSchema.parse(form));

describe("bigPlanStatusMoves", () => {
  it.each([
    [
      BigPlanStatus.NOT_STARTED,
      ["Mark Done", "Mark Not Done", "Start", "Block"],
    ],
    [
      BigPlanStatus.IN_PROGRESS,
      ["Mark Done", "Mark Not Done", "Block", "Stop"],
    ],
    [BigPlanStatus.BLOCKED, ["Mark Done", "Mark Not Done", "Restart", "Stop"]],
    [BigPlanStatus.DONE, ["Reactivate"]],
    [BigPlanStatus.NOT_DONE, ["Reactivate"]],
  ])("moves a big plan on from %s", (status, texts) => {
    expect(bigPlanStatusMoves(status).map((move) => move.text)).toEqual(texts);
  });

  it("starts, restarts and stops where it says", () => {
    const to = (status: BigPlanStatus, text: string) =>
      bigPlanStatusMoves(status).find((move) => move.text === text)?.to;
    expect(to(BigPlanStatus.NOT_STARTED, "Start")).toBe(
      BigPlanStatus.IN_PROGRESS,
    );
    expect(to(BigPlanStatus.BLOCKED, "Restart")).toBe(
      BigPlanStatus.IN_PROGRESS,
    );
    expect(to(BigPlanStatus.IN_PROGRESS, "Stop")).toBe(
      BigPlanStatus.NOT_STARTED,
    );
    expect(to(BigPlanStatus.DONE, "Reactivate")).toBe(
      BigPlanStatus.NOT_STARTED,
    );
  });
});

describe("bigPlanRowValues", () => {
  it("shows each row of the big plan", () => {
    expect(
      bigPlanRowValues(
        aBigPlan("3", "Run a marathon", {
          chapter_ref_id: "c" as EntityId,
          dependency_ref_ids: ["8" as EntityId],
          due_date: "2026-09-01" as ADate,
        }),
      ),
    ).toEqual({
      name: "Run a marathon",
      key: false,
      status: BigPlanStatus.NOT_STARTED,
      lifePlan: { aspect: "1", chapter: "c", goal: null },
      dependencies: ["8"],
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      dates: { actionableDate: null, dueDate: "2026-09-01" },
      calendar: {
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      },
    });
  });
});

describe("bigPlanRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(bigPlanRowFields.name("Swim")).toEqual({ name: "Swim" });
    expect(bigPlanRowFields.key(true)).toEqual({ isKey: "true" });
    expect(bigPlanRowFields.key(false)).toEqual({ isKey: "false" });
    expect(bigPlanRowFields.status(BigPlanStatus.BLOCKED)).toEqual({
      status: BigPlanStatus.BLOCKED,
    });
    expect(
      bigPlanRowFields.lifePlan({ aspect: "1", chapter: null, goal: "g" }),
    ).toEqual({ aspect: "1", chapter: "", goal: "g" });
    expect(bigPlanRowFields.dependencies(["1", "2"])).toEqual({
      dependencyRefIds: "1,2",
    });
    expect(bigPlanRowFields.eisen(Eisen.URGENT)).toEqual({
      eisen: Eisen.URGENT,
    });
    expect(bigPlanRowFields.difficulty(Difficulty.HARD)).toEqual({
      difficulty: Difficulty.HARD,
    });
    expect(
      bigPlanRowFields.dates({
        actionableDate: "2026-06-01" as ADate,
        dueDate: null,
      }),
    ).toEqual({ actionableDate: "2026-06-01", dueDate: "" });
    expect(
      bigPlanRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 60,
        eventCount: null,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "60",
      schedulingEventCount: "",
    });
  });
});

describe("the row problems", () => {
  it("refuses an empty name, and dates that cross", () => {
    expect(bigPlanNameProblem(" ")).toBe("A big plan needs a name");
    expect(bigPlanNameProblem("Swim")).toBeNull();
    expect(
      bigPlanDatesProblem({
        actionableDate: "2026-09-02" as ADate,
        dueDate: "2026-09-01" as ADate,
      }),
    ).toBe("The actionable date is after the due date");
    expect(
      bigPlanDatesProblem({
        actionableDate: null,
        dueDate: "2026-09-01" as ADate,
      }),
    ).toBeNull();
  });
});

describe("bigPlanRowUpdateArgs", () => {
  it("changes only what the row posts", () => {
    expect(update({ row: "name", name: "Swim" })).toEqual({
      ...bigPlanNoUpdateArgs("3"),
      name: { should_change: true, value: "Swim" },
    });
    expect(update({ row: "key", isKey: "true" }).is_key).toEqual({
      should_change: true,
      value: true,
    });
    expect(
      update({ row: "status", status: BigPlanStatus.DONE }).status,
    ).toEqual({ should_change: true, value: BigPlanStatus.DONE });
    expect(update({ row: "eisen", eisen: Eisen.URGENT }).eisen).toEqual({
      should_change: true,
      value: Eisen.URGENT,
    });
    expect(
      update({ row: "difficulty", difficulty: Difficulty.HARD }).difficulty,
    ).toEqual({ should_change: true, value: Difficulty.HARD });
    expect(
      update({ row: "calendar", schedulability: Schedulability.SCHEDULABLE })
        .schedulability,
    ).toEqual({ should_change: true, value: Schedulability.SCHEDULABLE });
  });

  it("moves the aspect, chapter and goal together", () => {
    expect(
      update({ row: "life-plan", aspect: "2", chapter: "", goal: "g" }),
    ).toMatchObject({
      aspect_ref_id: { should_change: true, value: "2" },
      chapter_ref_id: { should_change: true, value: undefined },
      goal_ref_id: { should_change: true, value: "g" },
    });
  });

  it("depends on the plans posted, or none", () => {
    expect(
      update({ row: "dependencies", dependencyRefIds: "1, 2," })
        .dependency_ref_ids,
    ).toEqual({ should_change: true, value: ["1", "2"] });
    expect(update({ row: "dependencies" }).dependency_ref_ids).toEqual({
      should_change: true,
      value: [],
    });
  });

  it("sets the dates, an empty one cleared", () => {
    expect(
      update({ row: "dates", actionableDate: "", dueDate: "2026-09-01" }),
    ).toMatchObject({
      actionable_date: { should_change: true, value: undefined },
      due_date: { should_change: true, value: "2026-09-01" },
    });
  });

  it("has a row for each field of the update", () => {
    expect(BIG_PLAN_ROWS).toHaveLength(9);
  });
});
