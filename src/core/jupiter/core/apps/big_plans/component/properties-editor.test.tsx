import type { ADate, AspectSummary, EntityId } from "@jupiter/webapi-client";
import { BigPlanStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { BigPlanPropertiesEditor } from "#/core/apps/big_plans/component/properties-editor";
import {
  aBigPlan,
  aBigPlanLoad,
  aBigPlanMilestone,
  aBigPlanSummary,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof BigPlanPropertiesEditor>;

const MOVE = aBigPlan("3", "Move house", {
  status: BigPlanStatus.IN_PROGRESS,
  due_date: "2026-08-01" as ADate,
  dependency_ref_ids: ["4" as EntityId],
});
const DUTCH = aBigPlan("4", "Learn Dutch");

function show(overrides: Partial<Props> = {}) {
  const bigPlan = overrides.bigPlan ?? MOVE;
  return renderWithProviders(
    <BigPlanPropertiesEditor
      title="Properties"
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={[anAspect("1", "Life", null)] as AspectSummary[]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allBigPlans={[MOVE, DUTCH].map(aBigPlanSummary)}
      inputsEnabled={true}
      bigPlan={bigPlan}
      bigPlanInfo={aBigPlanLoad(bigPlan, {
        stats: someBigPlanStats("3", 4, 2),
        milestones: [
          aBigPlanMilestone("7", "Movers booked", "3", "2026-07-10"),
        ],
      })}
      {...overrides}
    />,
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

function intents(): string[] {
  return screen
    .getAllByRole("button")
    .filter((button) => button.getAttribute("name") === "intent")
    .map((button) => button.getAttribute("value")!);
}

describe("BigPlanPropertiesEditor", () => {
  it("shows the big plan, how far along it is, and what it depends on", async () => {
    show();

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("refId")!.value).toBe("3");
    expect(input("name")!.value).toBe("Move house");
    expect(input("status")!.value).toBe(BigPlanStatus.IN_PROGRESS);
    expect(input("dependencyRefIds")!.value).toBe("4");
    expect(input("dueDate")!.value).toBe("2026-08-01");
    expect(screen.getByText(/Done 50%/u)).toBeTruthy();
  });

  it("does not offer itself as what it depends on", async () => {
    const { user } = show();

    await user.click(
      await screen.findByRole("combobox", { name: "Depends On" }),
    );

    expect(screen.queryByRole("option", { name: "Move house" })).toBeNull();
  });

  it.each([
    [
      BigPlanStatus.NOT_STARTED,
      ["mark-done", "mark-not-done", "start", "block"],
    ],
    [
      BigPlanStatus.IN_PROGRESS,
      ["mark-done", "mark-not-done", "block", "stop"],
    ],
    [BigPlanStatus.BLOCKED, ["mark-done", "mark-not-done", "restart", "stop"]],
    [BigPlanStatus.DONE, ["reactivate"]],
  ])("offers what a %s big plan can do next", async (status, next) => {
    show({ bigPlan: aBigPlan("3", "Move house", { status }) });

    await screen.findByText("Properties");
    expect(intents()).toEqual(expect.arrayContaining(["update", ...next]));
  });

  it("prefixes its fields, intents and errors when it is one of several", async () => {
    show({
      namePrefix: "bigPlan",
      intentPrefix: "big-plan",
      fieldsPrefix: "big_plan",
      showLinkToBigPlan: true,
      showRefreshStats: true,
      actionData: aFieldError("/big_plan_name", "Too long"),
    });

    await screen.findByText("Properties");
    expect(input("bigPlanRefId")!.value).toBe("3");
    expect(intents()).toEqual(
      expect.arrayContaining(["big-plan-update", "big-plan-refresh-stats"]),
    );
    expect(screen.getByText("Too long")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Big Plan" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/big-plans/3");
  });
});
