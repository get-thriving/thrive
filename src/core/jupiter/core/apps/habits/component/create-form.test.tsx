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
import { aFieldError } from "#/core/infra/action-result";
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
    await user.click(screen.getByRole("button", { name: "More fields" }));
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

  it("keeps the period in view, and the rest under More fields", async () => {
    const { user } = show({ timePlan: { ref_id: "9" } as TimePlan });

    expect(await screen.findByRole("group", { name: "Period" })).toBeVisible();
    const more = screen.getByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    expect(
      screen.getByText(/⌘↵ creates and opens · In the time plan/u),
    ).toBeTruthy();
    // Closed, what they hold is still posted.
    expect(input("eisen")!.value).toBe("regular");

    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them, not one in view", async () => {
    const { unmount } = show(
      {},
      { actionResult: aFieldError("/period", "Nope") },
    );
    expect(
      await screen.findByRole("button", { name: "More fields" }),
    ).toBeTruthy();
    unmount();

    show({}, { actionResult: aFieldError("/skip_rule", "Nope") });

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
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
