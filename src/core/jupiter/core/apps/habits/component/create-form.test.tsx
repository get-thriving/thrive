import type { AspectSummary, EntityId, TimePlan } from "@jupiter/webapi-client";
import {
  HabitRepeatsStrategy,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import type { HabitCreateFormData } from "#/core/apps/habits/component/create-form";
import { HabitCreateForm } from "#/core/apps/habits/component/create-form";
import { strategyName } from "#/core/apps/habits/repeats-strategy";
import { aHabitStack } from "#/core/apps/habits/testing/habit";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ROOT = anAspect("1", "Life", null) as AspectSummary;
const STACKS = [
  aHabitStack("4", "Morning"),
  aHabitStack("5", "Weekend", RecurringTaskPeriod.WEEKLY),
];

function show(
  data: Partial<HabitCreateFormData> = {},
  props: Partial<ComponentProps<typeof HabitCreateForm>> = {},
  closed: WorkspaceFeature[] = [],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <HabitCreateForm
      topLevelInfo={topLevelInfo}
      inputsEnabled={true}
      actionResult={undefined}
      rootAspect={ROOT}
      lifePlan={aLifePlan()}
      allAspects={[ROOT]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allStacks={STACKS}
      timePlan={null}
      {...data}
      {...props}
    />,
    { topLevelInfo },
  );
}

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("HabitCreateForm", () => {
  it("starts a daily habit under the root aspect, in no stack, done once a day", async () => {
    show();

    expect(await screen.findByText("New Habit")).toBeTruthy();
    expect(input("aspect")!.value).toBe("1");
    expect(input("period")!.value).toBe(RecurringTaskPeriod.DAILY);
    expect(input("stack")!.value).toBe("");
    expect(input("repeatsStrategy")).toBeNull();
  });

  it("asks how a weekly habit repeats, and how often, once a strategy is picked", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Weekly" }));
    expect(input("repeatsStrategy")!.value).toBe("none");
    expect(input("repeatsInPeriodCount")).toBeNull();
    await user.click(
      screen.getByRole("button", {
        name: strategyName(HabitRepeatsStrategy.ALL_SAME),
      }),
    );

    expect(input("repeatsStrategy")!.value).toBe(HabitRepeatsStrategy.ALL_SAME);
    expect(input("repeatsInPeriodCount")).toBeTruthy();
  });

  it("offers the stacks of its period, and drops a stack the period leaves", async () => {
    const { user } = show();

    const stack = await screen.findByRole("combobox", { name: "Stack" });
    await user.click(stack);
    await user.click(await screen.findByRole("option", { name: /Morning/u }));
    expect(input("stack")!.value).toBe("4");

    await user.click(screen.getByRole("button", { name: "Weekly" }));

    expect(input("stack")!.value).toBe("");
    await user.click(stack);
    expect(
      (await screen.findAllByRole("option")).map((o) => o.textContent),
    ).toEqual([expect.stringContaining("Weekend")]);
  });

  it("asks what activity it is in the time plan it is made in", async () => {
    show({ timePlan: { ref_id: "5" as EntityId } as TimePlan });

    expect(await screen.findByText("Activity Kind")).toBeTruthy();
  });

  it("asks for no aspect when the life plan is off", async () => {
    show({}, {}, [WorkspaceFeature.LIFE_PLAN]);

    await screen.findByText("New Habit");
    expect(input("aspect")).toBeNull();
  });
});
