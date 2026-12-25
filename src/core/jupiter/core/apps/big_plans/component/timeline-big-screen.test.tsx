import type { ADate } from "@jupiter/webapi-client";
import { BigPlanStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it, vi } from "vitest";

import { BigPlanTimelineBigScreen } from "#/core/apps/big_plans/component/timeline-big-screen";
import {
  aBigPlan,
  aBigPlanMilestone,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";

const MOVE = aBigPlan("3", "Move house", {
  status: BigPlanStatus.IN_PROGRESS,
  actionable_date: "2026-01-01" as ADate,
  due_date: "2026-06-01" as ADate,
});
const DUTCH = aBigPlan("4", "Learn Dutch", {
  actionable_date: "2025-09-01" as ADate,
  due_date: "2027-03-01" as ADate,
});

function show(onClick?: (bigPlan: unknown) => void) {
  return renderWithProviders(
    <BigPlanTimelineBigScreen
      today={"2026-06-15" as ADate}
      thisYear={DateTime.fromISO("2026-06-15")}
      bigPlans={[MOVE, DUTCH]}
      bigPlanMilestonesByRefId={
        new Map([
          ["3", [aBigPlanMilestone("7", "Boxes packed", "3", "2026-03-01")]],
        ])
      }
      bigPlanStatsByRefId={
        new Map([
          ["3", someBigPlanStats("3", 4, 2)],
          ["4", someBigPlanStats("4", 0, 0)],
        ])
      }
      allowSelect={onClick !== undefined}
      onClick={onClick}
    />,
  );
}

function blobOf(refId: string): CSSStyleDeclaration {
  const row = document.getElementById(`big-plan-${refId}`)!;
  const cells = row.querySelectorAll("td");
  return getComputedStyle(cells[2].firstElementChild as HTMLElement);
}

describe("BigPlanTimelineBigScreen", () => {
  it("lays out a row a big plan, over the months of the year, linking to each", async () => {
    show();

    expect(await screen.findByText("Jan")).toBeTruthy();
    expect(screen.getByText("Dec")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Move house/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/big-plans/3");
    expect(screen.getByText("[50%]")).toBeTruthy();
    expect(screen.getByText("In Progress")).toBeTruthy();
  });

  it("starts and ends a blob at its dates, clipped to the year", async () => {
    show();

    await screen.findByText("Jan");
    // From the first day of the year, to the 152nd, of 365.
    expect(parseFloat(blobOf("3").marginLeft)).toBeCloseTo((1 / 365) * 100, 3);
    expect(parseFloat(blobOf("3").width)).toBeCloseTo((151 / 365) * 100, 3);
    // From before the year to after it: all of it.
    expect(blobOf("4").marginLeft).toBe("0%");
    expect(blobOf("4").width).toBe("100%");
  });

  it("marks an overdue big plan, and picks a row when clicked", async () => {
    const onClick = vi.fn();
    const { user } = show(onClick);

    expect(await screen.findByText("⚠️")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
    await user.click(screen.getByText("Learn Dutch"));

    expect(onClick).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "4" }),
    );
  });
});
