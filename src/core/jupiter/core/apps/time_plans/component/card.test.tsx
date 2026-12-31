import type { AspectSummary, Tag } from "@jupiter/webapi-client";
import { TimePlanSource } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { TimePlanCard } from "#/core/apps/time_plans/component/card";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("TimePlanCard", () => {
  it("links to the plan, with what it is tagged with", () => {
    renderWithProviders(
      <TimePlanCard
        topLevelInfo={makeTopLevelInfo()}
        timePlan={aTimePlan("9", { source: TimePlanSource.GENERATED })}
        tags={[{ ref_id: "1", name: "focus" } as Tag]}
        aspects={[{ ref_id: "2", name: "Work" } as AspectSummary]}
        goals={[]}
        chapters={[]}
        showOptions={{ showSource: true, showPeriod: true }}
      />,
    );

    const link = screen.getByRole("link", {
      name: /Weekly plan for 2026 W25/u,
    });
    expect(link.getAttribute("href")).toBe("/app/workspace/apps/time-plans/9");
    expect(link.textContent).toContain("Recurring");
    expect(link.textContent).toContain("Weekly");
    expect(link.textContent).toContain("focus");
    expect(link.textContent).toContain("Work");
  });

  it("links to adding it to another plan, under another label", () => {
    renderWithProviders(
      <TimePlanCard
        topLevelInfo={makeTopLevelInfo()}
        label="Last week"
        timePlan={aTimePlan("8")}
        relativeToTimePlan={aTimePlan("9")}
        aspects={[]}
        goals={[]}
        chapters={[]}
        showOptions={{}}
      />,
    );

    expect(
      screen.getByRole("link", { name: "Last week" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/9/add-from-current-time-plans/8");
  });

  it("is picked by a click when it can be", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <TimePlanCard
        topLevelInfo={makeTopLevelInfo()}
        timePlan={aTimePlan("9")}
        aspects={[]}
        goals={[]}
        chapters={[]}
        showOptions={{}}
        allowSelect
        onClick={onClick}
      />,
    );

    await user.click(screen.getByText("Weekly plan for 2026 W25"));

    expect(onClick).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "9" }),
    );
    expect(screen.queryByRole("link")).toBeNull();
  });
});
