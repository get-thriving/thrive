import type {
  ADate,
  AspectSummary,
  EntityId,
  TimePlan,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import type { BigPlanCreateFormData } from "#/core/apps/big_plans/component/create-form";
import { BigPlanCreateForm } from "#/core/apps/big_plans/component/create-form";
import {
  aBigPlan,
  aBigPlanSummary,
} from "#/core/apps/big_plans/testing/big-plan";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ROOT = anAspect("1", "Life", null) as AspectSummary;

function show(
  data: Partial<BigPlanCreateFormData> = {},
  closed: WorkspaceFeature[] = [],
  actionResult?: ComponentProps<typeof BigPlanCreateForm>["actionResult"],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <BigPlanCreateForm
      topLevelInfo={topLevelInfo}
      inputsEnabled={true}
      actionResult={actionResult}
      rootAspect={ROOT}
      lifePlan={aLifePlan()}
      allAspects={[ROOT]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allBigPlans={[aBigPlanSummary(aBigPlan("3", "Move house"))]}
      timePlan={null}
      {...data}
    />,
    { topLevelInfo },
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("BigPlanCreateForm", () => {
  it("starts a big plan under the root aspect, on no other, with no dates", async () => {
    show();

    expect(await screen.findByText("New Big Plan")).toBeTruthy();
    expect(input("aspect")!.value).toBe("1");
    expect(input("dependencyRefIds")!.value).toBe("");
    expect(input("actionableDate")!.value).toBe("");
    expect(input("dueDate")!.value).toBe("");
    expect(screen.queryByText("Time Plan Activity Kind")).toBeNull();
  });

  it("starts at the name, and keeps the rest under More fields", async () => {
    const { user } = show();

    expect(await screen.findByLabelText("Name")).toHaveFocus();
    const more = screen.getByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);
    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them", async () => {
    show({}, [], {
      theType: "some-error-no-data",
      globalError: null,
      fieldErrors: { "/due_date": "Nope" },
    });

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
  });

  it("makes it depend on other big plans", async () => {
    const { user } = show();

    await user.click(
      await screen.findByRole("button", { name: "More fields" }),
    );
    await user.click(
      await screen.findByRole("combobox", { name: "Depends On" }),
    );
    await user.click(await screen.findByRole("option", { name: "Move house" }));

    expect(input("dependencyRefIds")!.value).toBe("3");
  });

  it("runs over the time plan it is made in", async () => {
    show({
      timePlan: {
        ref_id: "5" as EntityId,
        start_date: "2026-06-15" as ADate,
        end_date: "2026-06-21" as ADate,
      } as TimePlan,
    });

    await screen.findByText("New Big Plan");
    expect(input("actionableDate")!.value).toBe("2026-06-15");
    expect(input("dueDate")!.value).toBe("2026-06-21");
    expect(input("timePlanActivityKind")).toBeTruthy();
  });

  it("asks for no aspect when the life plan is off", async () => {
    show({}, [WorkspaceFeature.LIFE_PLAN]);

    await screen.findByText("New Big Plan");
    expect(input("aspect")).toBeNull();
  });
});
