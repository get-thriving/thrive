import type { AspectSummary, EntityId } from "@jupiter/webapi-client";
import {
  HabitRepeatsStrategy,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { HabitPropertiesEditor } from "#/core/apps/habits/component/properties-editor";
import { aHabitOf, aHabitStack } from "#/core/apps/habits/testing/habit";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof HabitPropertiesEditor>;

const { WEEKLY } = RecurringTaskPeriod;

const STACKS = [
  aHabitStack("4", "Mornings", WEEKLY),
  aHabitStack("6", "Evenings", WEEKLY),
  aHabitStack("5", "Every day"),
];

const HABIT = aHabitOf("3", "Run", WEEKLY, {
  stack_ref_id: "4" as EntityId,
  repeats_strategy: HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
  repeats_in_period_count: 3,
});

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <HabitPropertiesEditor
      title="Properties"
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={[anAspect("1", "Life", null)] as AspectSummary[]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      habit={HABIT}
      allStacks={STACKS}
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

describe("HabitPropertiesEditor", () => {
  it("shows the habit, and how it repeats", async () => {
    show();

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("refId")!.value).toBe("3");
    expect(input("name")!.value).toBe("Run");
    expect(input("stack")!.value).toBe("4");
    expect(input("period")!.value).toBe(WEEKLY);
    expect(input("repeatsStrategy")!.value).toBe(
      HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
    );
    expect(input("repeatsInPeriodCount")!.value).toBe("3");
    expect(input("suspended")!.checked).toBe(false);
    expect(intents()).toEqual(["update", "gen"]);
  });

  it("moves the habit to another stack of its period", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Stack" }));
    expect(
      (await screen.findAllByRole("option")).map((o) => o.textContent),
    ).toEqual([
      expect.stringContaining("Evenings"),
      expect.stringContaining("Mornings"),
    ]);
    await user.click(screen.getByRole("option", { name: /Evenings/u }));

    expect(input("stack")!.value).toBe("6");
  });

  it("takes the habit out of its stack", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Stack" }));
    await user.click(screen.getByRole("button", { name: "Clear" }));

    expect(input("stack")!.value).toBe("");
  });

  it("asks nothing of how a daily habit repeats", async () => {
    show({ habit: aHabitOf("3", "Stretch", RecurringTaskPeriod.DAILY) });

    await screen.findByText("Properties");
    expect(input("repeatsStrategy")).toBeNull();
  });

  it("prefixes its fields and intents, and can leave out generating", async () => {
    show({
      namePrefix: "habit",
      intentPrefix: "habit",
      showGen: false,
      showLinkToHabit: true,
    });

    await screen.findByText("Properties");
    expect(input("habitRefId")!.value).toBe("3");
    expect(input("habitRepeatsStrategy")).toBeTruthy();
    expect(intents()).toEqual(["habit-update"]);
    expect(
      screen.getByRole("link", { name: "Habit" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/3");
  });

  it("can't be changed with inputs off", async () => {
    show({ inputsEnabled: false });

    await screen.findByText("Properties");
    expect(input("suspended")!.disabled).toBe(true);
    expect(input("repeatsInPeriodCount")!.disabled).toBe(true);
  });
});
