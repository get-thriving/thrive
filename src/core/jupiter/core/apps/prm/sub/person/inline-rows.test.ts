import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  PERSON_ROWS,
  PersonRowFormSchema,
  SYNCED_PERSON_ROWS,
  personNameProblem,
  personNoUpdateArgs,
  personRowFields,
  personRowUpdateArgs,
  personRowValues,
} from "#/core/apps/prm/sub/person/inline-rows";
import { aPerson } from "#/core/apps/prm/testing/prm";

const GRACE = { ref_id: "c1", name: "Grace" } as never;

describe("personRowValues", () => {
  it("shows a person with no catch up with the defaults, by its contact", () => {
    expect(personRowValues(aPerson("1"), GRACE, ["c2"])).toMatchObject({
      name: "Grace",
      circles: ["c2"],
      catchUp: "none",
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      window: { dueAtDay: null },
      calendar: { schedulability: Schedulability.NOT_SCHEDULABLE },
    });
  });

  it("shows how often to catch up", () => {
    const values = personRowValues(
      aPerson("1", {
        catch_up_params: {
          period: RecurringTaskPeriod.MONTHLY,
          eisen: Eisen.IMPORTANT,
          difficulty: Difficulty.HARD,
          due_at_day: 3 as never,
        } as never,
      }),
      GRACE,
      [],
    );

    expect(values).toMatchObject({
      catchUp: RecurringTaskPeriod.MONTHLY,
      eisen: Eisen.IMPORTANT,
      difficulty: Difficulty.HARD,
    });
    expect(values.window.dueAtDay).toBe(3);
  });
});

describe("personRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(personRowFields.name("Ada")).toEqual({ name: "Ada" });
    expect(personRowFields.circles(["a", "b"])).toEqual({
      circleRefIds: "a,b",
    });
    expect(personRowFields.catchUp("none")).toEqual({ catchUpPeriod: "none" });
    expect(personRowFields.eisen(Eisen.URGENT)).toEqual({
      catchUpEisen: Eisen.URGENT,
    });
    expect(personRowFields.difficulty(Difficulty.MEDIUM)).toEqual({
      catchUpDifficulty: Difficulty.MEDIUM,
    });
    expect(
      personRowFields.window({
        actionableFromDay: 1 as never,
        actionableFromMonth: null,
        dueAtDay: 5 as never,
        dueAtMonth: null,
      }),
    ).toEqual({
      catchUpActionableFromDay: "1",
      catchUpActionableFromMonth: "",
      catchUpDueAtDay: "5",
      catchUpDueAtMonth: "",
    });
    expect(
      personRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: 30,
        eventCount: null,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "30",
      schedulingEventCount: "",
    });
  });
});

describe("personNameProblem", () => {
  it("refuses an empty name", () => {
    expect(personNameProblem("  ")).toBe("A person needs a name");
    expect(personNameProblem("Ada")).toBeNull();
  });
});

describe("the person rows", () => {
  it("are synced for what the tasks copy only", () => {
    expect(PERSON_ROWS.filter((row) => SYNCED_PERSON_ROWS.has(row))).toEqual([
      "name",
      "catch-up",
      "eisen",
      "difficulty",
      "window",
    ]);
  });
});

describe("personRowUpdateArgs", () => {
  const update = (form: Record<string, string>) =>
    personRowUpdateArgs("1", PersonRowFormSchema.parse(form));

  it("changes only what the row posts", () => {
    expect(update({ row: "name", name: "Ada" })).toEqual({
      ...personNoUpdateArgs("1"),
      name: { should_change: true, value: "Ada" },
    });
  });

  it("puts the person in the circles posted, or none", () => {
    expect(
      update({ row: "circles", circleRefIds: "a,b" }).circle_ref_ids,
    ).toEqual({ should_change: true, value: ["a", "b"] });
    expect(update({ row: "circles", circleRefIds: "" }).circle_ref_ids).toEqual(
      { should_change: true, value: [] },
    );
    expect(update({ row: "circles" }).circle_ref_ids).toEqual({
      should_change: true,
      value: [],
    });
  });

  it("clears the window on a new period, and stops on none", () => {
    const weekly = update({
      row: "catch-up",
      catchUpPeriod: RecurringTaskPeriod.WEEKLY,
    });
    expect(weekly.catch_up_period).toEqual({
      should_change: true,
      value: RecurringTaskPeriod.WEEKLY,
    });
    expect(weekly.catch_up_due_at_day).toEqual({
      should_change: true,
      value: null,
    });
    expect(
      update({ row: "catch-up", catchUpPeriod: "none" }).catch_up_period,
    ).toEqual({ should_change: true, value: null });
  });

  it("changes the catch up's eisenhower, difficulty and window", () => {
    expect(
      update({ row: "eisen", catchUpEisen: Eisen.URGENT }).catch_up_eisen,
    ).toEqual({ should_change: true, value: Eisen.URGENT });
    expect(
      update({ row: "difficulty", catchUpDifficulty: Difficulty.HARD })
        .catch_up_difficulty,
    ).toEqual({ should_change: true, value: Difficulty.HARD });
    const window = update({
      row: "window",
      catchUpActionableFromDay: "2",
      catchUpDueAtDay: "",
      catchUpDueAtMonth: "4",
    });
    expect(window.catch_up_actionable_from_day).toEqual({
      should_change: true,
      value: 2,
    });
    expect(window.catch_up_actionable_from_month).toEqual({
      should_change: true,
      value: null,
    });
    expect(window.catch_up_due_at_day).toEqual({
      should_change: true,
      value: null,
    });
    expect(window.catch_up_due_at_month).toEqual({
      should_change: true,
      value: 4,
    });
  });

  it("changes the calendar", () => {
    expect(
      update({
        row: "calendar",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }).schedulability,
    ).toEqual({ should_change: true, value: Schedulability.NOT_SCHEDULABLE });
  });
});
