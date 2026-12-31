import type { ADate, Aspect, Chapter, Goal } from "@jupiter/webapi-client";
import { BigPlanStatus, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";

import { BigPlanCard } from "#/core/apps/big_plans/component/card";
import {
  aBigPlan,
  aBigPlanMilestone,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof BigPlanCard>;

const ALL = {
  showDonePct: true,
  showMilestonesLeft: true,
  showStatus: true,
  showLifePlan: true,
  showEisen: true,
  showDifficulty: true,
  showActionableDate: true,
  showDueDate: true,
};

function show(overrides: Partial<Props> = {}, closed: WorkspaceFeature[] = []) {
  // Today is 2026-06-15, in makeTopLevelInfo.
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <BigPlanCard
      topLevelInfo={topLevelInfo}
      showOptions={ALL}
      bigPlan={aBigPlan("3", "Move house", {
        status: BigPlanStatus.IN_PROGRESS,
        due_date: "2026-08-01" as ADate,
      })}
      bigPlanStats={someBigPlanStats("3", 4, 1)}
      bigPlanMilestones={[
        aBigPlanMilestone("7", "Boxes packed", "3", "2026-06-10"),
        aBigPlanMilestone("8", "Movers booked", "3", "2026-07-10"),
      ]}
      {...overrides}
    />,
    { topLevelInfo },
  );
}

describe("BigPlanCard", () => {
  it("shows the big plan, how far along it is, and links to it", async () => {
    show({
      parent: {
        aspect: { ref_id: "2", name: "Home" } as Aspect,
        chapter: { ref_id: "4", name: "Settling in" } as Chapter,
        goal: { ref_id: "5", name: "A garden" } as Goal,
      },
    });

    const link = await screen.findByRole("link", { name: /Move house/u });
    expect(link.getAttribute("href")).toBe("/app/workspace/apps/big-plans/3");
    expect(screen.getByText("[25%]")).toBeTruthy();
    expect(screen.getByText("1 milestone left")).toBeTruthy();
    expect(screen.getByText("In Progress")).toBeTruthy();
    expect(screen.getByText("⭐ Home")).toBeTruthy();
    expect(screen.getByText(/Settling in/u)).toBeTruthy();
    expect(screen.getByText(/A garden/u)).toBeTruthy();
  });

  it("shows no life plan when the workspace has it off", async () => {
    show({ parent: { aspect: { ref_id: "2", name: "Home" } as Aspect } }, [
      WorkspaceFeature.LIFE_PLAN,
    ]);

    await screen.findByRole("link", { name: /Move house/u });
    expect(screen.queryByText("⭐ Home")).toBeNull();
  });

  it("shows the rest when what it hangs off was loaded without its aspect", async () => {
    show({ parent: {} });

    expect(
      await screen.findByRole("link", { name: /Move house/u }),
    ).toBeTruthy();
  });

  it("warns when it is overdue", async () => {
    show({
      bigPlan: aBigPlan("3", "Move house", {
        status: BigPlanStatus.IN_PROGRESS,
        due_date: "2026-06-01" as ADate,
      }),
    });

    expect(await screen.findByText("Overdue")).toBeTruthy();
  });

  it("can be marked done or not done", async () => {
    const onMarkDone = vi.fn();
    const { user } = show({
      showOptions: { ...ALL, showHandleMarkDone: true },
      onMarkDone,
    });

    await user.click(await screen.findByRole("button", { name: "Mark done" }));

    expect(onMarkDone).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "3" }),
    );
  });

  it("shows no link when links are off", async () => {
    show({ linksEnabled: false });

    expect(await screen.findByText("Move house")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});
