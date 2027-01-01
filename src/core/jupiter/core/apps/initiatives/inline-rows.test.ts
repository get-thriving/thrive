import { InitiativeStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  InitiativeRowFormSchema,
  initiativeDatesProblem,
  initiativeNameProblem,
  initiativeRowFields,
  initiativeRowUpdateArgs,
  initiativeRowValues,
} from "#/core/apps/initiatives/inline-rows";
import { anInitiative } from "#/core/apps/initiatives/testing/initiative";

const SAME = { should_change: false };
const NOTHING = {
  ref_id: "1",
  name: SAME,
  status: SAME,
  aspect_ref_id: SAME,
  chapter_ref_id: SAME,
  goal_ref_id: SAME,
  is_key: SAME,
  start_date: SAME,
  end_date: SAME,
};
const to = (value: unknown) => ({ should_change: true, value });

it("shows what an initiative has", () => {
  expect(
    initiativeRowValues(anInitiative("1", "Health", { goal_ref_id: "7" })),
  ).toEqual({
    name: "Health",
    key: false,
    status: InitiativeStatus.IN_PROGRESS,
    dates: { start: "2026-01", end: "2026-12" },
    lifePlan: { aspect: "1", chapter: null, goal: "7" },
  });
});

describe("initiativeRowUpdateArgs", () => {
  const { name, key, status, dates, lifePlan } = initiativeRowFields;
  it.each([
    ["name", name("Body"), { name: to("Body") }],
    ["key", key(true), { is_key: to(true) }],
    ["key", key(false), { is_key: to(false) }],
    [
      "status",
      status(InitiativeStatus.FINISHED),
      { status: to(InitiativeStatus.FINISHED) },
    ],
    [
      "dates",
      dates({ start: "2026-Q1", end: "2026-Q2" }),
      { start_date: to("2026-Q1"), end_date: to("2026-Q2") },
    ],
    [
      "life-plan",
      lifePlan({ aspect: "2", chapter: "3", goal: null }),
      {
        aspect_ref_id: to("2"),
        chapter_ref_id: to("3"),
        goal_ref_id: to(undefined),
      },
    ],
  ])("changes only what the %s row posts", (row, fields, changes) => {
    const form = InitiativeRowFormSchema.parse({ row, ...fields });
    expect(initiativeRowUpdateArgs("1", form)).toEqual({
      ...NOTHING,
      ...changes,
    });
  });

  it("takes away a chapter with none posted", () => {
    const form = InitiativeRowFormSchema.parse({
      row: "life-plan",
      aspect: "2",
      goal: "4",
    });
    expect(initiativeRowUpdateArgs("1", form)).toMatchObject({
      chapter_ref_id: to(undefined),
      goal_ref_id: to("4"),
    });
  });
});

it("says what is wrong before it is sent", () => {
  expect(initiativeNameProblem(" ")).toBe("An initiative needs a name");
  expect(initiativeNameProblem("Health")).toBeNull();
  expect(initiativeDatesProblem({ start: "2027-Q1", end: "2026-12" })).toBe(
    "It would end before it starts",
  );
  expect(
    initiativeDatesProblem({ start: "2026-Q4", end: "2026-12" }),
  ).toBeNull();
});
