import { OccasionKind, Schedulability } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  OCCASION_ROWS,
  OccasionRowFormSchema,
  SYNCED_OCCASION_ROWS,
  occasionDateProblem,
  occasionNameProblem,
  occasionNoUpdateArgs,
  occasionRowFields,
  occasionRowUpdateArgs,
  occasionRowValues,
} from "#/core/apps/prm/sub/person/sub/occasion/inline-rows";
import { anOccasion } from "#/core/apps/prm/testing/prm";

describe("occasionRowValues", () => {
  it("shows the occasion", () => {
    expect(occasionRowValues(anOccasion("o1", "20 Jun"))).toEqual({
      name: "Occasion o1",
      kind: OccasionKind.BIRTHDAY,
      date: "20 Jun",
      calendar: {
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: null,
      },
    });
  });
});

describe("occasionRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(occasionRowFields.name("Wedding")).toEqual({ name: "Wedding" });
    expect(occasionRowFields.kind(OccasionKind.HOLIDAY)).toEqual({
      kind: OccasionKind.HOLIDAY,
    });
    expect(occasionRowFields.date("1 Nov")).toEqual({ date: "1 Nov" });
    expect(
      occasionRowFields.calendar({
        schedulability: Schedulability.SCHEDULABLE,
        eventDurationMins: null,
        eventCount: 2,
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "",
      schedulingEventCount: "2",
    });
  });
});

describe("the occasion's problems", () => {
  it("refuses an empty name or no day", () => {
    expect(occasionNameProblem(" ")).toBe("An occasion needs a name");
    expect(occasionNameProblem("Wedding")).toBeNull();
    expect(occasionDateProblem("")).toBe("An occasion needs a day");
    expect(occasionDateProblem("1 Nov")).toBeNull();
  });
});

describe("the occasion rows", () => {
  it("are synced for what the tasks copy only", () => {
    expect(
      OCCASION_ROWS.filter((row) => SYNCED_OCCASION_ROWS.has(row)),
    ).toEqual(["name", "kind", "date"]);
  });
});

describe("occasionRowUpdateArgs", () => {
  const update = (form: Record<string, string>) =>
    occasionRowUpdateArgs("o1", OccasionRowFormSchema.parse(form));

  it("changes only what the row posts", () => {
    expect(update({ row: "name", name: "Wedding" })).toEqual({
      ...occasionNoUpdateArgs("o1"),
      name: { should_change: true, value: "Wedding" },
    });
    expect(update({ row: "kind", kind: OccasionKind.OTHER }).kind).toEqual({
      should_change: true,
      value: OccasionKind.OTHER,
    });
    expect(update({ row: "date", date: "1 Nov" }).date).toEqual({
      should_change: true,
      value: "1 Nov",
    });
    expect(
      update({ row: "calendar", schedulability: Schedulability.SCHEDULABLE })
        .schedulability,
    ).toEqual({ should_change: true, value: Schedulability.SCHEDULABLE });
  });
});
