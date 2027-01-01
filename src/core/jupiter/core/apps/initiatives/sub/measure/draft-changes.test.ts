import {
  InitiativeShareTarget,
  InitiativeTargetSide,
  InitiativeTimesTarget,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  withAnotherCheckpoint,
  withCheckpoint,
  withRecurringKind,
  withoutCheckpoint,
} from "#/core/apps/initiatives/sub/measure/draft-changes";
import {
  type RecurringFacts,
  measureEntryFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  type CheckpointDraft,
  targetDraftProblem,
  targetToDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  TODAY,
  aGymEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

const YEAR = { start: "2026-01-01", end: "2026-12-31" };
const at = (value: string, date: string): CheckpointDraft => ({ value, date });
const WEIGHT = {
  ...targetToDraft(aWeightEntry().measure.target, YEAR),
  holdForMonths: "",
};

describe("one checkpoint", () => {
  it("is changed or taken out on its own", () => {
    expect(withCheckpoint(WEIGHT, 1, { value: "84" }).checkpoints).toEqual([
      at("90", "2026-03-01"),
      at("84", "2026-09-01"),
    ]);
    expect(withoutCheckpoint(WEIGHT, 0).checkpoints).toEqual([
      at("85", "2026-09-01"),
    ]);
  });
});

describe("withAnotherCheckpoint", () => {
  const facts = measureEntryFacts(aWeightEntry())!;
  const add = (
    checkpoints: CheckpointDraft[],
    { of = facts, range = YEAR, today = TODAY } = {},
  ) =>
    withAnotherCheckpoint({ ...WEIGHT, checkpoints }, of, range, today)
      ?.checkpoints;

  it("goes at the end when there is time after the last one", () => {
    expect(add([at("85", "2026-09-01")])).toEqual([
      at("85", "2026-09-01"),
      at("85", "2026-12-31"),
    ]);
  });

  it("goes half way, at the end of a month, when there is not", () => {
    // From the 95 it starts with, and from today.
    expect(add([at("85", "2026-12-31")])).toEqual([
      at("90", "2026-09-30"),
      at("85", "2026-12-31"),
    ]);
    expect(add([at("90", "2026-03-01"), at("85", "2026-12-31")])).toEqual([
      at("90", "2026-03-01"),
      at("87.5", "2026-07-31"),
      at("85", "2026-12-31"),
    ]);
  });

  it("counts from the start of an initiative that is still to come", () => {
    expect(add([at("85", "2026-12-31")], { today: "2025-06-15" })?.[0]).toEqual(
      at("90", "2026-06-30"),
    );
  });

  it("makes no number up of none", () => {
    expect(add([at("", "2026-12-31")])?.[0].value).toBe("");
    const unknown = { ...facts, startValue: null } as typeof facts;
    expect(add([at("85", "2026-12-31")], { of: unknown })?.[0].value).toBe(
      "85",
    );
  });

  it("goes half way in whole numbers for anything else than a metric", () => {
    const plays = aPlaysEntry();
    const draft = targetToDraft(plays.measure.target, YEAR);
    expect(
      withAnotherCheckpoint(
        { ...draft, checkpoints: [at("75", YEAR.end)] },
        measureEntryFacts(plays)!,
        YEAR,
        TODAY,
      )?.checkpoints,
    ).toEqual([at("38", "2026-09-30"), at("75", "2026-12-31")]);
  });

  it("is on a day within the month when a month has no end in between", () => {
    const june = { start: "2026-06-01", end: "2026-06-30" };
    expect(
      add([at("85", "2026-06-30")], { range: june })?.map(({ date }) => date),
    ).toEqual(["2026-06-23", "2026-06-30"]);
  });

  it("is not there without a day left for it, or a date to go by", () => {
    const june = { start: "2026-06-01", end: "2026-06-15" };
    expect(add([at("85", "2026-06-15")], { range: june })).toBeUndefined();
    expect(add([at("85", "")])).toBeUndefined();
    expect(add([at("90", ""), at("85", "2026-12-31")])).toBeUndefined();
  });
});

describe("withRecurringKind", () => {
  const facts = measureEntryFacts(aGymEntry()) as RecurringFacts;
  const draft = {
    ...WEIGHT,
    side: InitiativeTargetSide.AT_LEAST,
    kind: InitiativeShareTarget.kind.SHARE,
    checkpoints: [at("50", "2026-03-31"), at("90", "2026-12-31")],
  };

  it("makes of a share how many times it is", () => {
    const times = withRecurringKind(
      draft,
      InitiativeTimesTarget.kind.TIMES,
      facts,
      YEAR,
    );
    // Three times in each of about 13 and 52 weeks.
    expect(times).toMatchObject({
      kind: "times",
      checkpoints: [at("20", "2026-03-31"), at("140", "2026-12-31")],
    });
    expect(targetDraftProblem(times, YEAR)).toBeNull();
  });

  it("goes back to the usual share, and keeps what has no date", () => {
    const times = {
      ...draft,
      kind: InitiativeTimesTarget.kind.TIMES,
      checkpoints: [at("20", "2026-03-31"), at("", "")],
    };
    expect(
      withRecurringKind(times, InitiativeShareTarget.kind.SHARE, facts, YEAR)
        .checkpoints,
    ).toEqual([at("90", "2026-03-31"), at("90", "")]);
    expect(
      withRecurringKind(times, InitiativeTimesTarget.kind.TIMES, facts, YEAR)
        .checkpoints[1],
    ).toEqual(at("90", ""));
  });
});
