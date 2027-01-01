import {
  InitiativeTargetSide,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type {
  InitiativeSubjectFacts,
  RecurringFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import { measureEntryFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import type { InitiativeTargetDraft } from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetToDraft } from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  targetHint,
  timesDue,
} from "#/core/apps/initiatives/sub/measure/target-hints";
import {
  TODAY,
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

const YEAR = { start: "2026-01-01", end: "2026-12-31" };

it.each([
  [RecurringTaskPeriod.DAILY, 1, 365],
  [RecurringTaskPeriod.WEEKLY, 1, 52],
  [RecurringTaskPeriod.WEEKLY, 3, 156],
  [RecurringTaskPeriod.MONTHLY, 1, 12],
  [RecurringTaskPeriod.QUARTERLY, 1, 4],
  [RecurringTaskPeriod.YEARLY, 1, 1],
])(
  "comes up %s, %s at a time, %s times in a year",
  (period, repeats, times) => {
    expect(timesDue({ period, repeats }, YEAR.start, YEAR.end)).toBe(times);
  },
);

it("never comes up in the days that are gone", () => {
  const daily = { period: RecurringTaskPeriod.DAILY, repeats: 1 };
  expect(timesDue(daily, "2026-06-15", "2026-06-01")).toBe(0);
});

describe("targetHint", () => {
  const hint = (
    entry: ReturnType<typeof aWeightEntry>,
    draft: Partial<InitiativeTargetDraft> = {},
    facts: Partial<RecurringFacts> | { dueDate?: string } = {},
    range = YEAR,
  ) =>
    targetHint(
      { ...measureEntryFacts(entry)!, ...facts } as InitiativeSubjectFacts,
      { ...targetToDraft(entry.measure.target, range), ...draft },
      range,
      TODAY,
    );
  const say = (text: string, isWarning = false) => ({ text, isWarning });

  it("says what a metric starts from, and what ends its hold", () => {
    expect(hint(aWeightEntry())).toEqual(
      say(
        "It starts from 95. An entry above 85 during the hold starts it again.",
      ),
    );
    expect(
      hint(aWeightEntry(), { side: InitiativeTargetSide.AT_LEAST })?.text,
    ).toMatch("An entry below 85");
    expect(hint(aWeightEntry(), { holdForMonths: "" })).toEqual(
      say("It starts from 95."),
    );
    expect(
      hint(aWeightEntry({ progress: { start_value: null } }), {
        holdForMonths: "",
      }),
    ).toEqual(say("It has no entries yet. It starts from the first one."));
  });

  it("says that a list can grow", () => {
    expect(hint(aPlaysEntry())?.text).toMatch(
      /^4 of 10 items are done\. Items you add later count too/u,
    );
  });

  it("warns of a big plan that is due later than its target", () => {
    expect(hint(aCheckEntry(), {}, { dueDate: "2026-08-01" })).toEqual(
      say("The big plan itself is due on 1 Aug 2026, after this date.", true),
    );
    expect(hint(aCheckEntry(), {}, { dueDate: "2026-06-30" })).toBeNull();
    expect(hint(aCheckEntry())).toBeNull();
  });

  it("says what a share is of, and about getting better at it", () => {
    const one = hint(aGymEntry())?.text;
    const more = hint(aGymEntry(), {
      checkpoints: [
        { value: "50", date: "2026-03-01" },
        { value: "90", date: "2026-12-31" },
      ],
    })?.text;
    expect(one).toMatch("Of the times it is due, how many you do.");
    expect(more).toMatch("Each date looks only at the stretch since");
  });

  it("says how many times a chore comes up", () => {
    expect(hint(aMealsEntry())).toEqual(
      say(
        "It adds up from the start of the initiative. Weekly, it comes up about 52 times by then, and about 29 from now on.",
      ),
    );
    // None of an initiative that is to come is gone.
    expect(
      hint(
        aMealsEntry(),
        { checkpoints: [{ value: "20", date: "2026-12-31" }] },
        {},
        { start: "2026-07-01", end: "2026-12-31" },
      )?.text,
    ).toMatch(/about 26 times by then\.$/u);
  });

  it("warns of more times than it comes up", () => {
    expect(
      hint(aMealsEntry(), {
        checkpoints: [{ value: "60", date: "2026-12-31" }],
      }),
    ).toEqual(
      say("Weekly, it comes up only about 52 times by 31 Dec 2026.", true),
    );
    expect(
      hint(aMealsEntry(), { checkpoints: [{ value: "60", date: "" }] }),
    ).toBeNull();
  });
});
