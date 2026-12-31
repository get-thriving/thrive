import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanMilestoneStack } from "#/core/apps/big_plans/sub/milestones/component/stack";
import { aBigPlanMilestone } from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";

const MILESTONES = [
  aBigPlanMilestone("8", "Movers booked", "3", "2026-07-20"),
  aBigPlanMilestone("7", "Boxes packed", "3", "2026-07-10"),
];

describe("BigPlanMilestoneStack", () => {
  it("lists the milestones by date, linking to each", async () => {
    renderWithProviders(<BigPlanMilestoneStack milestones={MILESTONES} />);

    const links = await screen.findAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/apps/big-plans/3/milestones/7",
      "/app/workspace/apps/big-plans/3/milestones/8",
    ]);
    expect(links[0].textContent).toContain("Boxes packed");
  });

  it("can list them without links", async () => {
    renderWithProviders(
      <BigPlanMilestoneStack milestones={MILESTONES} linksEnabled={false} />,
    );

    expect(await screen.findByText("Movers booked")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});
