import { type ADate, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PeriodTreeView } from "#/core/common/component/period-tree-view";
import type { PeriodTreeNode } from "#/core/common/period-tree";
import { renderWithProviders } from "#/core/testing/render";

interface Plan {
  refId: string;
  note: string;
}

function node(
  period: RecurringTaskPeriod,
  start: string,
  end: string,
  entities: Plan[],
  children: Array<PeriodTreeNode<Plan>> = [],
): PeriodTreeNode<Plan> {
  return {
    key: `${period}-${start}`,
    period,
    start: start as ADate,
    end: end as ADate,
    entities,
    children,
  };
}

// A year with a plan; June with none to make; May with one to make; and a
// week of June with a plan of its own.
const TREE = [
  node(
    RecurringTaskPeriod.YEARLY,
    "2026-01-01",
    "2026-12-31",
    [{ refId: "1", note: "big year" }],
    [
      node(
        RecurringTaskPeriod.MONTHLY,
        "2026-06-01",
        "2026-06-30",
        [],
        [
          node(RecurringTaskPeriod.WEEKLY, "2026-06-15", "2026-06-21", [
            { refId: "2", note: "busy" },
          ]),
        ],
      ),
      node(RecurringTaskPeriod.MONTHLY, "2026-05-01", "2026-05-31", []),
    ],
  ),
];

function show(path: string) {
  return renderWithProviders(
    <PeriodTreeView
      id="plans"
      nodes={TREE}
      today={"2026-06-16" as ADate}
      entityId={(plan) => `plan-${plan.refId}`}
      entityLink={(plan) => `/plans/${plan.refId}`}
      entityExtra={(plan) => <span>{plan.note}</span>}
      createLink={(missing) =>
        missing.period === RecurringTaskPeriod.MONTHLY &&
        missing.start === "2026-05-01"
          ? "/plans/new?period=monthly"
          : undefined
      }
    />,
    { path },
  );
}

describe("PeriodTreeView", () => {
  it("lists each period, with what it holds, under the one it is in", async () => {
    show("/somewhere");

    const year = await screen.findByRole("link", { name: /2026/u });
    expect(year.getAttribute("href")).toBe("/plans/1");
    expect(screen.getByText("big year")).toBeTruthy();
    const week = screen.getByRole("link", { name: /W25 · Jun 15/u });
    expect(week.getAttribute("href")).toBe("/plans/2");
    expect(screen.getByText("busy")).toBeTruthy();
    // A period with nothing of its own and nothing to make is only a label.
    expect(screen.queryByRole("link", { name: /June/u })).toBeNull();
    expect(screen.getByText("June").getAttribute("data-period")).toBe(
      RecurringTaskPeriod.MONTHLY,
    );
    // One that can be made leads to making it.
    const may = screen.getByRole("link", { name: /May/u });
    expect(may.getAttribute("href")).toBe("/plans/new?period=monthly");
    expect(may.textContent).toContain("+ Create");
    expect(document.getElementById("plans-create-monthly")).not.toBeNull();
  });

  it("marks the row of the plan open, and its pages under it", async () => {
    show("/plans/2/activities");

    await screen.findByRole("link", { name: /W25/u });
    expect(document.getElementById("plan-2")!.getAttribute("data-state")).toBe(
      "open",
    );
    expect(document.getElementById("plan-1")!.getAttribute("data-state")).toBe(
      "normal",
    );
    expect(
      document
        .getElementById("plans-create-monthly")!
        .getAttribute("data-state"),
    ).toBe("missing");
  });
});
