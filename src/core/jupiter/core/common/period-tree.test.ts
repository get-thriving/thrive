import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import type { ADate } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { periodLabel } from "#/core/common/period-label";
import {
  buildPeriodTree,
  periodHolds,
  periodRange,
  pickLatest,
  type PeriodTreeNode,
} from "#/core/common/period-tree";

function d(date: string): ADate {
  return date as ADate;
}

function item(name: string, period: RecurringTaskPeriod, rightNow: string) {
  return { entity: name, period, rightNow: d(rightNow) };
}

// The tree as indented lines, the way it is read.
function outline(nodes: Array<PeriodTreeNode<string>>, depth = 0): string[] {
  return nodes.flatMap((node) => [
    `${"  ".repeat(depth)}${node.key} [${node.entities.join(",")}]`,
    ...outline(node.children, depth + 1),
  ]);
}

describe("periodRange", () => {
  it("starts weeks on Monday", () => {
    expect(periodRange(RecurringTaskPeriod.WEEKLY, d("2026-11-18"))).toEqual({
      start: "2026-11-16",
      end: "2026-11-22",
    });
  });

  it("knows the quarters", () => {
    expect(periodRange(RecurringTaskPeriod.QUARTERLY, d("2026-11-18"))).toEqual(
      { start: "2026-10-01", end: "2026-12-31" },
    );
  });

  it("says whether a period holds a date", () => {
    expect(
      periodHolds(
        RecurringTaskPeriod.MONTHLY,
        d("2026-11-03"),
        d("2026-11-30"),
      ),
    ).toBe(true);
    expect(
      periodHolds(
        RecurringTaskPeriod.MONTHLY,
        d("2026-11-03"),
        d("2026-12-01"),
      ),
    ).toBe(false);
  });
});

describe("buildPeriodTree", () => {
  it("nests the periods, newest first", () => {
    const tree = buildPeriodTree([
      item("w46", RecurringTaskPeriod.WEEKLY, "2026-11-10"),
      item("year", RecurringTaskPeriod.YEARLY, "2026-01-05"),
      item("w47", RecurringTaskPeriod.WEEKLY, "2026-11-18"),
      item("q4", RecurringTaskPeriod.QUARTERLY, "2026-10-02"),
      item("nov", RecurringTaskPeriod.MONTHLY, "2026-11-01"),
      item("oct", RecurringTaskPeriod.MONTHLY, "2026-10-01"),
    ]);

    expect(outline(tree)).toEqual([
      "yearly:2026-01-01 [year]",
      "  quarterly:2026-10-01 [q4]",
      "    monthly:2026-11-01 [nov]",
      "      weekly:2026-11-16 [w47]",
      "      weekly:2026-11-09 [w46]",
      "    monthly:2026-10-01 [oct]",
    ]);
  });

  it("fills in the periods in between, only at the levels in use", () => {
    const tree = buildPeriodTree([
      item("d1", RecurringTaskPeriod.DAILY, "2026-11-18"),
      item("d2", RecurringTaskPeriod.DAILY, "2026-12-02"),
      item("dec", RecurringTaskPeriod.MONTHLY, "2026-12-01"),
    ]);

    expect(outline(tree)).toEqual([
      "monthly:2026-12-01 [dec]",
      "  daily:2026-12-02 [d2]",
      "monthly:2026-11-01 []",
      "  daily:2026-11-18 [d1]",
    ]);
  });

  it("puts a week in the month it starts in", () => {
    const tree = buildPeriodTree([
      item("w", RecurringTaskPeriod.WEEKLY, "2026-12-03"),
      item("nov", RecurringTaskPeriod.MONTHLY, "2026-11-01"),
    ]);

    expect(outline(tree)).toEqual([
      "monthly:2026-11-01 [nov]",
      "  weekly:2026-11-30 [w]",
    ]);
  });

  it("keeps the things about the same period together", () => {
    const tree = buildPeriodTree([
      item("mine", RecurringTaskPeriod.WEEKLY, "2026-11-16"),
      item("theirs", RecurringTaskPeriod.WEEKLY, "2026-11-19"),
    ]);

    expect(outline(tree)).toEqual(["weekly:2026-11-16 [mine,theirs]"]);
  });

  it("groups by the periods asked for, where there is something under them", () => {
    const tree = buildPeriodTree(
      [
        item("w", RecurringTaskPeriod.WEEKLY, "2026-11-18"),
        item("y", RecurringTaskPeriod.YEARLY, "2025-03-01"),
      ],
      [],
      [RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.MONTHLY],
    );

    expect(outline(tree)).toEqual([
      "yearly:2026-01-01 []",
      "  monthly:2026-11-01 []",
      "    weekly:2026-11-16 [w]",
      "yearly:2025-01-01 [y]",
    ]);
  });

  it("adds the places asked for", () => {
    const tree = buildPeriodTree(
      [item("nov", RecurringTaskPeriod.MONTHLY, "2026-11-01")],
      [{ period: RecurringTaskPeriod.WEEKLY, date: d("2026-11-18") }],
    );

    expect(outline(tree)).toEqual([
      "monthly:2026-11-01 [nov]",
      "  weekly:2026-11-16 []",
    ]);
  });
});

describe("pickLatest", () => {
  it("picks the newest that has started, the shortest of a day", () => {
    const items = [
      item("week", RecurringTaskPeriod.WEEKLY, "2026-12-13"),
      item("day", RecurringTaskPeriod.DAILY, "2026-12-13"),
      item("old", RecurringTaskPeriod.DAILY, "2026-12-12"),
      item("next", RecurringTaskPeriod.WEEKLY, "2026-12-14"),
    ];

    expect(pickLatest(items, d("2026-12-13"))).toBe("day");
  });

  it("prefers the preferred ones", () => {
    const items = [
      item("mine", RecurringTaskPeriod.WEEKLY, "2026-12-01"),
      item("theirs", RecurringTaskPeriod.WEEKLY, "2026-12-10"),
    ];

    expect(pickLatest(items, d("2026-12-13"), (e) => e === "mine")).toBe(
      "mine",
    );
  });

  it("falls back to the future, and to nothing", () => {
    expect(
      pickLatest(
        [item("next", RecurringTaskPeriod.WEEKLY, "2026-12-14")],
        d("2026-12-13"),
      ),
    ).toBe("next");
    expect(pickLatest([], d("2026-12-13"))).toBeUndefined();
  });
});

describe("periodLabel", () => {
  it("names each kind of period", () => {
    expect(
      periodLabel(RecurringTaskPeriod.YEARLY, d("2026-01-01"), d("2026-12-31")),
    ).toBe("2026");
    expect(
      periodLabel(
        RecurringTaskPeriod.QUARTERLY,
        d("2026-10-01"),
        d("2026-12-31"),
      ),
    ).toBe("Q4 · Oct–Dec");
    expect(
      periodLabel(
        RecurringTaskPeriod.MONTHLY,
        d("2026-11-01"),
        d("2026-11-30"),
      ),
    ).toBe("November");
    expect(
      periodLabel(RecurringTaskPeriod.WEEKLY, d("2026-11-16"), d("2026-11-22")),
    ).toBe("W47 · Nov 16–22");
    expect(
      periodLabel(RecurringTaskPeriod.WEEKLY, d("2026-11-30"), d("2026-12-06")),
    ).toBe("W49 · Nov 30–Dec 6");
    expect(
      periodLabel(RecurringTaskPeriod.DAILY, d("2026-11-18"), d("2026-11-18")),
    ).toBe("Wed · Nov 18");
  });

  it("says the year when asked", () => {
    expect(
      periodLabel(
        RecurringTaskPeriod.MONTHLY,
        d("2026-11-01"),
        d("2026-11-30"),
        true,
      ),
    ).toBe("November 2026");
    expect(
      periodLabel(
        RecurringTaskPeriod.WEEKLY,
        d("2026-11-16"),
        d("2026-11-22"),
        true,
      ),
    ).toBe("W47 · Nov 16–22, 2026");
  });
});
