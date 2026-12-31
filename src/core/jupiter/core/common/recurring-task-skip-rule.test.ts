import type { RecurringTaskSkipRule } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { DateTime, Settings } from "luxon";
import { afterEach, describe, expect, it } from "vitest";

import {
  assembleSkipRule,
  isCompatibleWithPeriod,
  parseSkipRule,
  type SkipRule,
  skipRuleProblem,
  skipRuleShouldKeep,
  SkipRuleType,
  skipRuleTypeName,
} from "#/core/common/recurring-task-skip-rule";

function rule(text: string): RecurringTaskSkipRule {
  return text as RecurringTaskSkipRule;
}

function on(iso: string): DateTime {
  return DateTime.fromISO(iso);
}

const RULES: SkipRule[] = [
  { type: SkipRuleType.EVEN },
  { type: SkipRuleType.ODD },
  { type: SkipRuleType.EVERY, n: 3, k: 1 },
  { type: SkipRuleType.CUSTOM_DAILY_REL_WEEKLY, daysRelWeek: [1, 3] },
  { type: SkipRuleType.CUSTOM_DAILY_REL_MONTHLY, daysRelMonth: [1, 15, 31] },
  { type: SkipRuleType.CUSTOM_WEEKLY_REL_YEARLY, weeks: [2, 40] },
  { type: SkipRuleType.CUSTOM_MONTHLY_REL_YEARLY, months: [6] },
  { type: SkipRuleType.CUSTOM_QUARTERLY_REL_YEARLY, quarters: [1, 4] },
];

describe("skip rules", () => {
  afterEach(() => {
    Settings.defaultZone = "system";
  });

  it("writes a rule and reads it back the same", () => {
    for (const skipRule of RULES) {
      expect(parseSkipRule(assembleSkipRule(skipRule))).toEqual(skipRule);
    }
    expect(assembleSkipRule({ type: SkipRuleType.NONE })).toBe("");
    expect(assembleSkipRule({ type: SkipRuleType.EVERY, n: 3, k: 1 })).toBe(
      "every 3 1",
    );
  });

  it("reads no rule as none, and refuses one it does not know", () => {
    expect(parseSkipRule(undefined)).toEqual({ type: SkipRuleType.NONE });
    expect(parseSkipRule(null)).toEqual({ type: SkipRuleType.NONE });
    expect(parseSkipRule(rule(""))).toEqual({ type: SkipRuleType.NONE });
    expect(() => parseSkipRule(rule("sometimes"))).toThrow(
      "Unknown skip rule type: sometimes",
    );
  });

  it("names each kind of rule, shorter on a small screen", () => {
    expect(skipRuleTypeName(SkipRuleType.NONE)).toBe("None");
    expect(skipRuleTypeName(SkipRuleType.NONE, false)).toBe("🚫");
    expect(skipRuleTypeName(SkipRuleType.EVEN)).toBe("Even");
    expect(skipRuleTypeName(SkipRuleType.ODD)).toBe("Odd");
    expect(skipRuleTypeName(SkipRuleType.EVERY)).toBe("Every");
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_DAILY_REL_WEEKLY)).toBe(
      "In Week",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_DAILY_REL_WEEKLY, false)).toBe(
      "Wk",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_DAILY_REL_MONTHLY)).toBe(
      "In Month",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_DAILY_REL_MONTHLY, false)).toBe(
      "Mnth",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_WEEKLY_REL_YEARLY)).toBe(
      "In Year",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_WEEKLY_REL_YEARLY, false)).toBe(
      "Yr",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_MONTHLY_REL_YEARLY)).toBe(
      "Custom",
    );
    expect(skipRuleTypeName(SkipRuleType.CUSTOM_QUARTERLY_REL_YEARLY)).toBe(
      "Custom",
    );
  });

  it("offers each period only the custom rules that fit it", () => {
    const custom = (period: RecurringTaskPeriod) =>
      Object.values(SkipRuleType).filter(
        (type) =>
          type.startsWith("custom") && isCompatibleWithPeriod(type, period),
      );

    expect(custom(RecurringTaskPeriod.DAILY)).toEqual([
      SkipRuleType.CUSTOM_DAILY_REL_WEEKLY,
      SkipRuleType.CUSTOM_DAILY_REL_MONTHLY,
    ]);
    expect(custom(RecurringTaskPeriod.WEEKLY)).toEqual([
      SkipRuleType.CUSTOM_WEEKLY_REL_YEARLY,
    ]);
    expect(custom(RecurringTaskPeriod.MONTHLY)).toEqual([
      SkipRuleType.CUSTOM_MONTHLY_REL_YEARLY,
    ]);
    expect(custom(RecurringTaskPeriod.QUARTERLY)).toEqual([
      SkipRuleType.CUSTOM_QUARTERLY_REL_YEARLY,
    ]);
    expect(custom(RecurringTaskPeriod.YEARLY)).toEqual([]);
    for (const period of Object.values(RecurringTaskPeriod)) {
      for (const type of [
        SkipRuleType.NONE,
        SkipRuleType.EVEN,
        SkipRuleType.ODD,
        SkipRuleType.EVERY,
      ]) {
        expect(isCompatibleWithPeriod(type, period)).toBe(true);
      }
    }
  });

  it("keeps everything with no rule", () => {
    expect(
      skipRuleShouldKeep(
        undefined,
        RecurringTaskPeriod.DAILY,
        on("2026-06-15"),
      ),
    ).toBe(true);
  });

  it("counts days from the first of January 1970, as the server does", () => {
    // 2026-06-15 is day 20619 since then.
    const daily = RecurringTaskPeriod.DAILY;
    const day = on("2026-06-15");

    expect(skipRuleShouldKeep(rule("odd"), daily, day)).toBe(true);
    expect(skipRuleShouldKeep(rule("even"), daily, day)).toBe(false);
    expect(skipRuleShouldKeep(rule("every 3 0"), daily, day)).toBe(true);
    expect(skipRuleShouldKeep(rule("every 3 1"), daily, day)).toBe(false);
  });

  it("counts the same days east and west of Greenwich", () => {
    for (const zone of ["Europe/Bucharest", "Asia/Tokyo", "America/Denver"]) {
      Settings.defaultZone = zone;
      expect(
        skipRuleShouldKeep(
          rule("odd"),
          RecurringTaskPeriod.DAILY,
          on("2026-06-15"),
        ),
      ).toBe(true);
    }
  });

  it("picks days of the week and of the month", () => {
    const daily = RecurringTaskPeriod.DAILY;
    // A Monday.
    expect(
      skipRuleShouldKeep(
        rule("custom_daily_rel_weekly 1 3"),
        daily,
        on("2026-06-15"),
      ),
    ).toBe(true);
    expect(
      skipRuleShouldKeep(
        rule("custom_daily_rel_weekly 1 3"),
        daily,
        on("2026-06-16"),
      ),
    ).toBe(false);
    expect(
      skipRuleShouldKeep(
        rule("custom_daily_rel_monthly 15"),
        daily,
        on("2026-06-15"),
      ),
    ).toBe(true);
    expect(
      skipRuleShouldKeep(
        rule("custom_daily_rel_monthly 15"),
        daily,
        on("2026-06-14"),
      ),
    ).toBe(false);
  });

  it("picks weeks, months, quarters and years", () => {
    // In week 25, the sixth month, the second quarter, of an even year.
    const day = on("2026-06-15");
    const cases: [RecurringTaskPeriod, string, boolean][] = [
      [RecurringTaskPeriod.WEEKLY, "odd", true],
      [RecurringTaskPeriod.WEEKLY, "even", false],
      [RecurringTaskPeriod.WEEKLY, "every 5 0", true],
      [RecurringTaskPeriod.WEEKLY, "custom_weekly_rel_yearly 24 25", true],
      [RecurringTaskPeriod.WEEKLY, "custom_weekly_rel_yearly 1", false],
      [RecurringTaskPeriod.MONTHLY, "even", true],
      [RecurringTaskPeriod.MONTHLY, "odd", false],
      [RecurringTaskPeriod.MONTHLY, "every 4 2", true],
      [RecurringTaskPeriod.MONTHLY, "custom_monthly_rel_yearly 6", true],
      [RecurringTaskPeriod.MONTHLY, "custom_monthly_rel_yearly 7", false],
      [RecurringTaskPeriod.QUARTERLY, "even", true],
      [RecurringTaskPeriod.QUARTERLY, "odd", false],
      [RecurringTaskPeriod.QUARTERLY, "every 2 1", false],
      [RecurringTaskPeriod.QUARTERLY, "custom_quarterly_rel_yearly 2", true],
      [RecurringTaskPeriod.QUARTERLY, "custom_quarterly_rel_yearly 3", false],
      [RecurringTaskPeriod.YEARLY, "even", true],
      [RecurringTaskPeriod.YEARLY, "odd", false],
      [RecurringTaskPeriod.YEARLY, "every 2 0", true],
    ];
    for (const [period, text, kept] of cases) {
      expect([
        period,
        text,
        skipRuleShouldKeep(rule(text), period, day),
      ]).toEqual([period, text, kept]);
    }
  });

  it("drops every period for a custom rule meant for another period", () => {
    const day = on("2026-06-15");
    expect(
      skipRuleShouldKeep(
        rule("custom_monthly_rel_yearly 6"),
        RecurringTaskPeriod.DAILY,
        day,
      ),
    ).toBe(false);
    expect(
      skipRuleShouldKeep(
        rule("custom_monthly_rel_yearly 6"),
        RecurringTaskPeriod.WEEKLY,
        day,
      ),
    ).toBe(false);
    expect(
      skipRuleShouldKeep(
        rule("custom_weekly_rel_yearly 25"),
        RecurringTaskPeriod.MONTHLY,
        day,
      ),
    ).toBe(false);
    expect(
      skipRuleShouldKeep(
        rule("custom_weekly_rel_yearly 25"),
        RecurringTaskPeriod.QUARTERLY,
        day,
      ),
    ).toBe(false);
    expect(
      skipRuleShouldKeep(
        rule("custom_weekly_rel_yearly 25"),
        RecurringTaskPeriod.YEARLY,
        day,
      ),
    ).toBe(false);
  });
});

describe("skipRuleProblem", () => {
  it.each([
    ["", null],
    ["even", null],
    ["every 3 1", null],
    ["every -1 -1", "Every needs a number of periods above 0"],
    ["every 3 3", "The offset must be from 0 to one less than the periods"],
  ])("for the skip rule %j is %j", (rule, problem) => {
    expect(skipRuleProblem(rule)).toBe(problem);
  });
});
