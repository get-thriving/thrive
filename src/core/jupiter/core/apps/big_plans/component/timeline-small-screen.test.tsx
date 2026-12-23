import type { ADate } from "@jupiter/webapi-client";
import { BigPlanStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it, vi } from "vitest";

import { BigPlanTimelineSmallScreen } from "#/core/apps/big_plans/component/timeline-small-screen";
import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";

const MOVE = aBigPlan("3", "Move house", {
  status: BigPlanStatus.IN_PROGRESS,
  actionable_date: "2026-01-01" as ADate,
  due_date: "2026-06-01" as ADate,
});

describe("BigPlanTimelineSmallScreen", () => {
  it("lays out a line a big plan, with how far along it is in its name", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <BigPlanTimelineSmallScreen
        today={"2026-06-15" as ADate}
        thisYear={DateTime.fromISO("2026-06-15")}
        bigPlans={[MOVE]}
        bigPlanMilestonesByRefId={new Map()}
        bigPlanStatsByRefId={new Map([["3", someBigPlanStats("3", 4, 1)]])}
        dateMarkers={[
          { date: "2026-06-15" as ADate, color: "red", label: "Today" },
        ]}
        allowSelect
        onClick={onClick}
      />,
    );

    const link = await screen.findByRole("link", { name: /Move house/u });
    expect(link.getAttribute("href")).toBe("/app/workspace/apps/big-plans/3");
    expect(link.textContent).toContain("[25%] Move house");
    expect(link.textContent).toContain("🚧");
    expect(link.textContent).toContain("⚠️");
    expect(screen.getByText("Today")).toBeTruthy();
    await user.click(link.parentElement!);
    expect(onClick).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "3" }),
    );
  });
});
