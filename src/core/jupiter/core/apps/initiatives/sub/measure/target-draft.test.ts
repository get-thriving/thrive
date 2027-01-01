import {
  InitiativeTargetSide as Side,
  MetricDirection,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  type CheckpointDraft,
  type InitiativeTargetDraft,
  draftToTarget,
  holdEnds,
  newTargetDraft,
  targetDraftProblem,
  targetToDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import type { InitiativeSubjectFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import { measureEntryFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

const YEAR = { start: "2026-01-01", end: "2026-12-31" };
const at = (value: string, date: string): CheckpointDraft => ({ value, date });
const weight = (
  checkpoints: CheckpointDraft[],
  overrides: Partial<InitiativeTargetDraft> = {},
): InitiativeTargetDraft => ({
  ...targetToDraft(aWeightEntry().measure.target, YEAR),
  holdForMonths: "",
  checkpoints,
  ...overrides,
});

describe("newTargetDraft", () => {
  it.each([
    [aWeightEntry(), "metric", ""],
    [aPlaysEntry(), "smart-list", "100"],
    [aCheckEntry(), "big-plan", ""],
    [aGymEntry(), "share", "90"],
    [aMealsEntry(), "share", "90"],
  ])("starts with one checkpoint, at the end", (entry, kind, value) => {
    const draft = newTargetDraft(measureEntryFacts(entry)!, YEAR);
    expect(draft.kind).toBe(kind);
    expect(draft.checkpoints).toEqual([at(value, YEAR.end)]);
  });

  it.each([
    [MetricDirection.DOWN_IS_GOOD, Side.AT_MOST],
    [MetricDirection.UP_IS_GOOD, Side.AT_LEAST],
    [MetricDirection.NONE, Side.AT_LEAST],
  ])("takes the side of a metric from %s", (direction, side) => {
    const facts = {
      ...measureEntryFacts(aWeightEntry())!,
      direction,
    } as InitiativeSubjectFacts;
    expect(newTargetDraft(facts, YEAR).side).toBe(side);
  });
});

describe("a target and its draft", () => {
  it.each([
    aWeightEntry(),
    aPlaysEntry(),
    aCheckEntry(),
    aGymEntry(),
    aMealsEntry(),
  ])("say the same", ({ measure: { target } }) => {
    expect(draftToTarget(targetToDraft(target, YEAR), YEAR)).toEqual(target);
  });

  it("have the end of the initiative for no date, so it moves with it", () => {
    const { target } = aGymEntry().measure;
    const draft = targetToDraft(target, YEAR);
    expect(draft.checkpoints).toEqual([at("90", "2026-12-31")]);
    expect(draftToTarget(draft, { ...YEAR, end: "2027-12-31" })).toMatchObject({
      checkpoints: [{ value: 90, date: "2026-12-31" }],
    });
    const check = targetToDraft(
      { ...aCheckEntry().measure.target, date: null } as never,
      YEAR,
    );
    expect(check.checkpoints).toEqual([at("", "2026-12-31")]);
  });

  it("have nothing typed for a metric that is not held", () => {
    const target = draftToTarget(weight([at("85", "2026-09-01")]), YEAR);
    expect(target).toMatchObject({ hold_for_months: null });
    expect(targetToDraft(target, YEAR).holdForMonths).toBe("");
  });
});

it("is held for months after the last checkpoint", () => {
  const draft = weight([at("85", "2026-09-01")], { holdForMonths: "3" });
  expect(holdEnds(draft)).toBe("2026-12-01");
  expect(holdEnds({ ...draft, holdForMonths: "" })).toBeNull();
  expect(holdEnds({ ...draft, holdForMonths: "1.5" })).toBeNull();
  expect(holdEnds(weight([at("85", "")], { holdForMonths: "3" }))).toBeNull();
});

describe("targetDraftProblem", () => {
  const share = (value: string) => ({
    ...targetToDraft(aGymEntry().measure.target, YEAR),
    checkpoints: [at(value, "2026-09-01")],
  });
  const check = (date: string) => ({
    ...targetToDraft(aCheckEntry().measure.target, YEAR),
    checkpoints: [at("", date)],
  });
  const times = {
    ...targetToDraft(aMealsEntry().measure.target, YEAR),
    checkpoints: [at("300", "2026-09-01")],
  };
  const held = (holdForMonths: string) =>
    weight([at("85", "2026-09-01")], { holdForMonths });

  it.each([
    [weight([at("-2.5", "2026-09-01")]), null],
    [weight([at("90", "2026-03-01"), at("85", "2026-09-01")]), null],
    [held("4"), "It would be held until 1 Jan 2027, after the initiative ends"],
    [held("3"), null],
    [held("0"), "It is held for a whole number of months"],
    [held("some"), "It is held for a whole number of months"],
    [times, null],
    [check("2026-06-30"), null],
    [share("90"), null],
    [share("101"), "It should be 100% at the most"],
    [share("0"), "It should be a whole number, 1 at the least"],
    [share("7.5"), "It should be a whole number, 1 at the least"],
    [share("half"), "A target needs a number"],
    [weight([at(" ", "2026-09-01")]), "A target needs a number"],
    [weight([at("85", "")]), "A target needs a date"],
    [
      check("2027-01-01"),
      "The dates should be in the initiative, from 1 Jan 2026 to 31 Dec 2026",
    ],
    [
      weight([at("90", "2026-09-01"), at("85", "2026-09-01")]),
      "The one by 1 Sep 2026 should be after the one by 1 Sep 2026",
    ],
    [
      weight([at("85", "2026-03-01"), at("90", "2026-09-01")]),
      "It should not go back, from 85 to 90",
    ],
    [
      weight([at("85", "2026-03-01"), at("80", "2026-09-01")], {
        side: Side.AT_LEAST,
      }),
      "It should not go back, from 85 to 80",
    ],
  ])("of %o is %s", (draft, problem) => {
    expect(targetDraftProblem(draft, YEAR)).toBe(problem);
  });
});
