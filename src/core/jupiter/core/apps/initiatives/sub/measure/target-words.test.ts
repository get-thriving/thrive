import {
  InitiativeCheckpointState as State,
  InitiativeTargetSide,
  InitiativeTimesTarget,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  currentWords,
  numberName,
  targetValueName,
  targetWords,
} from "#/core/apps/initiatives/sub/measure/target-words";
import {
  aCheckEntry,
  aCheckpointProgress,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

const END = "2026-12-31";

it("says a value with no more digits than it needs", () => {
  expect(numberName(1 / 3)).toBe("0.33");
  expect(numberName(85)).toBe("85");
  expect(targetValueName("share" as never, 90)).toBe("90%");
  expect(targetValueName("times" as never, 30)).toBe("30");
});

describe("targetWords", () => {
  const metric = (target: object, state = State.NEXT) =>
    aWeightEntry({
      measure: { target: { ...aWeightEntry().measure.target, ...target } },
      progress: { checkpoints: [aCheckpointProgress(1, END, state)] },
    });

  it.each([
    [aWeightEntry(), "At most 85 by 1 Sep 2026, held 3 months"],
    [
      metric({ hold_for_months: 1 }),
      "At most, next 90 by 1 Mar 2026, held 1 month",
    ],
    // All of them are behind, so the last is what there is to say.
    [
      metric(
        { side: InitiativeTargetSide.AT_LEAST, hold_for_months: null },
        State.REACHED,
      ),
      "At least 85 by 1 Sep 2026",
    ],
    [{ ...aWeightEntry(), progress: null }, /^At most 85 by/u],
    [aPlaysEntry(), "Next 50% by 30 Jun 2026"],
    [aGymEntry(), "3x weekly, 90% by 31 Dec 2026"],
    [aMealsEntry(), "Weekly, 30 times by 31 Dec 2026"],
    [
      aMealsEntry({
        measure: {
          target: {
            kind: InitiativeTimesTarget.kind.TIMES,
            checkpoints: [{ value: 1, date: null }],
          },
        },
      }),
      "Weekly, 1 time by 31 Dec 2026",
    ],
    [{ ...aMealsEntry(), chore: null }, "30 times by 31 Dec 2026"],
    [aCheckEntry(), "Done by 30 Jun 2026"],
    [
      aCheckEntry({
        measure: {
          target: { ...aCheckEntry().measure.target, date: null } as never,
        },
      }),
      "Done by 31 Dec 2026",
    ],
  ])("says what is wanted", (entry, words) => {
    expect(targetWords(entry, END)).toMatch(words);
  });
});

describe("currentWords", () => {
  const steps = {
    ...aGymEntry().measure.target,
    checkpoints: [{ value: 50, date: "2026-03-01" }, { value: 90 }],
  } as never;
  const none = { done_cnt: 0, total_cnt: 0 };

  it.each([
    [aWeightEntry(), "88, from 95"],
    [aWeightEntry({ progress: { current: 95 } }), "95"],
    [aWeightEntry({ progress: { start_value: null } }), "88"],
    [aWeightEntry({ progress: { current: null } }), "No entries yet"],
    [
      aWeightEntry({ progress: { current: 84, holding_since: "2026-05-04" } }),
      "84 since 4 May",
    ],
    [aMealsEntry(), "12 of 30"],
    [aMealsEntry({ progress: { current: null } }), "0 of 30"],
    [aGymEntry(), "8 of 10, 80%"],
    [aGymEntry({ progress: { current: null } }), "Nothing due yet"],
    // What counts is what was due since the checkpoint before.
    [
      aGymEntry({
        measure: { target: steps },
        progress: { since: "2026-03-02" },
      }),
      "8 of 10, 80% since 2 Mar",
    ],
    [aCheckEntry(), "1 of 4 tasks"],
    [aCheckEntry({ progress: none }), "No tasks"],
    [aPlaysEntry(), "4 of 10 items"],
    [aPlaysEntry({ progress: none }), "No items yet"],
    [{ ...aPlaysEntry(), progress: null }, ""],
  ])("says where it is", (entry, words) => {
    expect(currentWords(entry)).toBe(words);
  });
});
